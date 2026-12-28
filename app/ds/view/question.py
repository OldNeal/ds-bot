import asyncio
from datetime import datetime, timedelta, timezone
from functools import partial
from time import monotonic

from discord import ButtonStyle, HTTPException, SelectOption
from discord.ui import Select
from apscheduler.jobstores.base import JobLookupError

from app.ds.text.question import QuestionText

from app.ds.view.base import BaseView
from app.exception.base import BotError
from config import scheduler


class QuestionView(BaseView):
    active = {}

    def add_items(self, screen, question=None, answers=None, questions=None, page=0, pages=1):
        self.lock = asyncio.Lock()
        if screen == 'quiz':
            self.question = question
            self.answers = answers
            self.quiz_buttons()
            return
        if screen in ('menu', 'result'):
            label = 'Следующий вопрос' if screen == 'result' else 'Случайный вопрос'
            self.button(label, 'start', 0, emoji='🎲', style=ButtonStyle.primary)
        if screen == 'menu':
            self.button('Моя статистика', 'statistics', 1, emoji='📊')
            self.button('Лимиты ответов', 'limits', 1, emoji='⚡')
            self.button('Мои вопросы', 'mine', 2, 0, emoji='📝')
            self.button('В главное меню', 'home', 3, emoji='↩️')
        elif screen == 'detail':
            self.button('К моим вопросам', 'mine', 1, page, emoji='↩️')
        else:
            if screen == 'mine':
                self.questions = {str(item.question_id): item for item in questions}
                if self.questions:
                    select = Select(
                        placeholder='📝 Выберите вопрос', custom_id='quiz:select_question', row=0,
                        options=[SelectOption(
                            label=(' '.join(item.body.split()) or 'Вопрос без текста')[:100],
                            value=str(item.question_id), emoji='📝',
                        ) for item in questions],
                    )
                    select.callback = self.select_question
                    self.add_item(select)
                self.add_button_page(self.navigate, page, pages, row=1)
            self.button('К викторине', 'menu', 2, emoji='↩️')

    def button(self, label, action, row, *args, emoji=None, key=None, style=ButtonStyle.secondary):
        custom_id = f'quiz:{action}' if key is None else f'quiz:{action}:{key}'
        self.add_control(custom_id, label, partial(self.open, action, args), emoji=emoji, row=row, style=style)

    def quiz_buttons(self):
        self.clear_items()
        for i, answer in enumerate(self.answers):
            self.button(str(i + 1), 'answer', i // 5, answer.answer_id, key=answer.answer_id)
        self.button('Отказаться от ответа', 'leave', 4, emoji='🚪')

    async def navigate(self, interaction):
        await self.answer(interaction, self.servise.mine(self.parse_page(interaction.custom_id)))

    async def select_question(self, interaction):
        question = self.questions[interaction.data['values'][0]]
        await self.answer(interaction, self.servise.detail(question, self.page))

    async def open(self, action, args, interaction):
        await interaction.response.defer(invisible=True)
        if action == 'home':
            from app.service.menu import MenuService
            return await self.answer(interaction, MenuService(interaction.user, interaction.guild).menu())
        if action == 'start':
            if self.ds_id in self.active:
                return await interaction.followup.send(QuestionText.already_active, ephemeral=True)
            self.active[self.ds_id] = self
            try:
                result = await self.servise.start()
                await self.answer(interaction, result)
                view = result.view
                self.active[self.ds_id] = view
                view.deadline = monotonic() + 60
                view.timer_id = f'discord_quiz:{view.ds_id}'
                scheduler.add_job(
                    view.expire, trigger='date',
                    run_date=datetime.now(timezone.utc) + timedelta(seconds=60),
                    args=[interaction, self.servise], id=view.timer_id, replace_existing=True,
                    misfire_grace_time=None,
                )
            except BaseException:
                self.active.pop(self.ds_id, None)
                raise
            return
        if action in ('leave', 'resume', 'answer'):
            async with self.lock:
                if self.active.get(self.ds_id) is not self or monotonic() >= self.deadline:
                    return await interaction.followup.send(QuestionText.closed, ephemeral=True)
                if action == 'answer':
                    reason = None if args else QuestionText.declined
                    result = await self.servise.finish(self.question.question_id, *args, reason=reason)
                    try:
                        scheduler.remove_job(self.timer_id)
                    except JobLookupError:
                        pass
                    self.active.pop(self.ds_id, None)
                    self.stop()
                    return await self.answer(interaction, result)
                if action == 'leave':
                    self.clear_items()
                    self.add_confirmation('quiz:leave', partial(self.open, 'answer', ()),
                                          partial(self.open, 'resume', ()), danger=True)
                else:
                    self.quiz_buttons()
                return await interaction.edit_original_response(
                    content=QuestionText.leave_prompt if action == 'leave' else None,
                    view=self)
        await self.answer(interaction, getattr(self.servise, action)(*args))

    async def expire(self, interaction, service):
        async with self.lock:
            if self.active.get(self.ds_id) is not self:
                return
            try:
                result = await service.finish(self.question.question_id, reason=QuestionText.timeout)
                await self.answer(interaction, result)
            except BotError as error:
                await interaction.edit_original_response(content=error.to_msg, embed=None, view=None)
            except HTTPException:
                pass  # The player may have deleted the message.
            finally:
                self.active.pop(self.ds_id, None)
                self.stop()
