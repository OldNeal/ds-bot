import asyncio
import unittest
from time import monotonic
from types import SimpleNamespace as N
from unittest.mock import AsyncMock, Mock, patch

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.core.schemas import AnswerQuestionLimit, Question, QuestionAnswer, SettingGroupValidate, SettingParametrValidate
from app.ds.modal.settings import ScopeGroupModal, ScopeJsonModal
from app.ds.text.duration import duration_info
from app.ds.view.question import QuestionView
from app.exception.base import PermissionError
from app.exception.user import UserSettingsEditorExpiredError
from app.service.activity import ActivityService
from app.service.llm_chat import LLMChatService
from app.service.menu import MenuService
from app.service.question import QuestionService
from app.service.settings import SettingsService
from app.validate.ds import Answer


class DiscordParityTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.user = N(id=42)
        self.service = QuestionService(self.user, user_id=7)
        self.question = Question(question_id=13, body='Тест', answers=[
            QuestionAnswer(answer_id=n, body=str(n), is_correct=n == 2) for n in range(4)])
        self.service.logic.random = AsyncMock(return_value=N(question=self.question))
        self.service.logic.statistics = AsyncMock(return_value=N(rating=None))
        self.interaction = N(response=N(defer=AsyncMock(), is_done=lambda: True),
                             edit_original_response=AsyncMock(), followup=N(send=AsyncMock()))

    def tearDown(self):
        QuestionView.active.clear()

    async def test_menus_use_discord_icons_and_stable_actions(self):
        from app.service.help import HelpService
        from app.service.news_paper import NewsPaperService
        from app.service.organ import OrganService

        services = [MenuService, OrganService, NewsPaperService, QuestionService, LLMChatService, HelpService]
        for cls in services:
            service = cls(self.user, user_id=7)
            method = service.main if cls is HelpService else service.menu
            with self.subTest(section=cls.__name__):
                def render():
                    return method()

                first, second = render(), render()
                if asyncio.iscoroutine(first):
                    first, second = await first, await second
                self.assertRegex(first.content, r'^\*\*.+\*\*\n')
                self.assertEqual(first.view.to_components(), second.view.to_components())
                self.assertLessEqual(len(first.view.to_components()), 5)
                ids = set()
                for button in first.view.children:
                    self.assertIsNotNone(button.emoji)
                    self.assertNotIn(str(button.emoji), button.label)
                    if button.url:
                        continue
                    self.assertTrue(button.custom_id)
                    self.assertNotIn(button.custom_id, ids)
                    ids.add(button.custom_id)

    async def test_ai_menu_has_ticket_actions(self):
        service = LLMChatService(self.user, user_id=7)
        view = service.menu().view
        controls = {item.custom_id: item.label for item in view.children}
        self.assertEqual(controls['ai:shop'], 'Купить билет')
        self.assertEqual(controls['ai:inventory'], 'Использовать билет')
        self.assertEqual(controls['ai:limit'], 'Мой лимит')

    async def test_answer_removes_quiz_timer(self):
        scheduler = AsyncIOScheduler()
        with patch('app.ds.view.question.scheduler', scheduler):
            menu = self.service.menu().view
            menu.servise = self.service
            menu.answer = AsyncMock()
            await menu.open('start', (), self.interaction)
            quiz = QuestionView.active[self.user.id]
            timer = scheduler.get_job(quiz.timer_id)
            self.assertIsNotNone(timer)
            quiz.servise = self.service
            quiz.answer = AsyncMock()
            self.service.finish = AsyncMock()
            await quiz.open('answer', (2,), self.interaction)
            self.assertIsNone(scheduler.get_job(quiz.timer_id))
            await timer.func(*timer.args)
            self.service.finish.assert_awaited_once()

    async def test_my_questions_select_opens_question_and_keeps_page(self):
        questions = [N(question_id=17, body='Первый вопрос'), N(question_id=23, body='Второй вопрос')]
        view = QuestionView(QuestionService, 42, screen='mine', questions=questions, page=2, pages=4)
        view.servise = N(detail=Mock(return_value='answer'))
        view.answer = AsyncMock()
        select = next(item for item in view.children if item.custom_id == 'quiz:select_question')
        self.assertEqual([option.label for option in select.options], ['Первый вопрос', 'Второй вопрос'])
        await select.callback(N(data={'values': ['23']}))
        view.servise.detail.assert_called_once_with(questions[1], 2)
        empty = QuestionView(QuestionService, 42, screen='mine', questions=[], page=0, pages=1)
        self.assertNotIn('quiz:select_question', [item.custom_id for item in empty.children])

    async def test_newspaper_button_opens_search_form(self):
        from app.service.news_paper import NewsPaperService
        service = NewsPaperService(self.user, user_id=7)
        view = (await service.menu()).view
        view.servise = service
        button = next(item for item in view.children if item.custom_id == 'news_paper:search_form')
        interaction = N(response=N(send_modal=AsyncMock()))
        await button.callback(interaction)
        modal = interaction.response.send_modal.await_args.args[0]
        self.assertEqual(modal.title, 'Поиск газеты')
        self.assertEqual(modal.ds_id, self.user.id)

    async def test_cards_share_color_and_escape_custom_text(self):
        from app.ds.text.base import BaseText
        self.service.logic.limits = AsyncMock(return_value=AnswerQuestionLimit(used=2, remaining=3, limit=5))
        self.question.body = '**скрыто**'
        quiz = await self.service.start()
        self.assertIn(r'\*\*скрыто\*\*', quiz.embed.description)
        ai = LLMChatService(self.user, user_id=7).page(['Ответ'], 0, False)
        for answer in (quiz, ai, await self.service.limits()):
            self.assertEqual(answer.embed.color.value, BaseText.old_neal_color())
            self.assertTrue(answer.ephemeral)
            self.assertLessEqual(len(answer.embed.description), 4096)

    async def test_registered_slash_parameters(self):
        from app.ds.context import DiscordBot
        bot = DiscordBot(command_prefix='!')
        bot.setup_cogs()
        commands = {cmd.name: cmd.to_dict() for cmd in bot.pending_application_commands}
        self.assertTrue({'quiz', 'ai', 'organ', 'newspaper', 'chat', 'history_add', 'buff', 'promo_create'}
                        <= commands.keys())
        for name in ('make', 'fire'):
            options = {o['name']: o['type'] for o in commands[name]['options']}
            self.assertEqual(options, {'paper_id': 4, 'user': 6})
        for cmd in commands.values():
            self.assertLessEqual(len(cmd.get('options', [])), 25)
            self.assertNotIn('ctx', {o['name'] for o in cmd.get('options', [])})

    async def test_sections_and_server_visibility(self):
        for guild in (None, N(id=99)):
            menu = MenuService(self.user, guild, user_id=7).menu()
            ids = {button.custom_id for button in menu.view.children if not button.disabled}
            self.assertTrue({'menu:question', 'menu:organ', 'menu:newspaper', 'menu:ai'} <= ids)
            self.assertEqual('menu:chat' in ids, guild is not None)
            self.assertLessEqual(len(menu.view.to_components()), 5)

    async def test_double_click_submits_once(self):
        menu = self.service.menu().view
        menu.servise = self.service
        await menu.open('start', (), self.interaction)
        view = QuestionView.active[self.user.id]
        view.servise = self.service
        self.service.finish = AsyncMock(return_value=Answer(content='Готово'))
        await asyncio.gather(*(view.open('answer', (2,), self.interaction) for _ in range(2)))
        self.service.finish.assert_awaited_once_with(13, 2, reason=None)
        self.assertNotIn(self.user.id, QuestionView.active)
        self.interaction.followup.send.assert_awaited_once()

    async def test_refusal_confirmation_and_deadline(self):
        view = (await self.service.start()).view
        view.servise = self.service
        view.deadline = monotonic() + 40
        QuestionView.active[self.user.id] = view
        self.service.finish = AsyncMock(return_value=Answer(content='Время вышло'))
        await view.open('leave', (), self.interaction)
        self.assertEqual(len(view.children), 2)
        await view.open('resume', (), self.interaction)
        self.assertEqual(len(view.children), 5)
        self.service.finish.assert_not_awaited()
        view.deadline = monotonic()
        await view.expire(self.interaction, self.service)
        self.service.finish.assert_awaited_once_with(13, reason='⏳ Время вышло')
        self.assertFalse(QuestionView.active)

    async def test_no_authoring_or_moderation(self):
        labels = [item.label for item in self.service.menu().view.children]
        self.assertIn('Мои вопросы', labels)
        self.assertFalse(any('создать' in x.lower() or 'модерац' in x.lower() for x in labels))

    async def test_scoped_settings_modal_and_stale_permissions(self):
        parameter = SettingParametrValidate(tag='name', name='Название', group='main', type='str',
                                           is_hidden=False, is_redact=True, resettable=True,
                                           value='Тест', default_value='', is_default_value=False, text_value='Тест')
        group = SettingGroupValidate(tag='main', name='Основные', parametrs=[parameter])
        service = SettingsService(self.user, user_id=7)
        service.logic.load = AsyncMock(return_value=N(settings=N(groups=[group])))
        service.logic.save = AsyncMock()
        view = (await service.show('news_paper', 5)).view
        snapshot = await service.load_settings('news_paper', 5)
        modal = ScopeGroupModal(view, group, snapshot)
        modal.submitted = {'name': {'value': 'Новое'}}
        self.assertEqual(modal.changes(), {'name': 'Новое'})
        self.assertIn('Тест', ScopeJsonModal(view, snapshot).fields[0]['component']['value'])
        await service.save('news_paper', 5, modal.changes())
        service.logic.save.assert_awaited_once_with('news_paper', 5, {'name': 'Новое'})
        parameter.is_redact = False
        with self.assertRaises(UserSettingsEditorExpiredError):
            await service.save('news_paper', 5, modal.changes())

    async def test_admin_only_activity_reset(self):
        service = ActivityService(self.user, user_id=7)
        service.settings = N(admins=[])
        service.logic.reset = AsyncMock()
        with self.assertRaises(PermissionError):
            await service.reset(everyone=True)
        service.logic.reset.assert_not_called()

    async def test_ai_pagination_and_input(self):
        service = LLMChatService(self.user, user_id=7)
        service.logic.ask = AsyncMock()
        self.assertIn('2000', (await service.ask(Mock(), ' ')).content)
        service.logic.ask.assert_not_called()
        answer = service.page(['Первая', 'Вторая'], 1, True)
        self.assertEqual(answer.embed.description, 'Вторая')
        self.assertTrue(answer.view.help_only)
        self.assertEqual(len(answer.view.to_components()), 4)

    def test_duration(self):
        self.assertIn('183607 секунд', duration_info('2d3h7s'))
        self.assertIn('больше нуля', duration_info('0s'))

    def test_ai_address_and_replies(self):
        from app.ds.cogs.llm_chat import addressed_question
        self.assertEqual(addressed_question('Старый Нил, как играть?', 45), 'как играть?')
        self.assertEqual(addressed_question('<@!45> привет', 45), 'привет')
        self.assertFalse(addressed_question('<@45>?!', 45))
        self.assertFalse(addressed_question('привет', 45))
        self.assertEqual(addressed_question('привет', 45, replying=True), 'привет')
        self.assertFalse(addressed_question('/help', 45, replying=True))

    async def test_no_second_telegram_copy_when_already_queued(self):
        from app.service.message import MessageSender
        sender = N(client=N(delete=AsyncMock(), pipeline=Mock()))
        await MessageSender.fallback(sender, 'event', {'telegram_queued': '1'}, 'forbidden')
        sender.client.delete.assert_awaited_once_with('event')
        sender.client.pipeline.assert_not_called()
