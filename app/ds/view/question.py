import asyncio
from functools import partial
from time import monotonic

from discord import HTTPException
from discord.ui import Button

from app.ds.view.base import BaseView
from app.exception.base import BotError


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
            self.button('🎲 Ответить на случайный вопрос', 'start', 0)
        if screen == 'menu':
            self.button('📊 Моя статистика', 'statistics', 1)
            self.button('⚡ Лимиты ответов', 'limits', 1)
            self.button('📝 Мои вопросы', 'mine', 2, 0)
            self.button('↩️ В главное меню', 'home', 3)
        elif screen == 'detail':
            self.button('↩️ Мои вопросы', 'mine', 1, page)
        else:
            if screen == 'mine':
                for i, item in enumerate(questions, 1):
                    self.button(str(i), 'detail', 0, item, page)
                self.add_button_page(self.navigate, page, pages, row=1)
            self.button('↩️ К викторине', 'menu', 2)

    def button(self, label, action, row, *args):
        button = Button(label=label, row=row, custom_id=f'quiz:{action}:{len(self.children)}')
        button.callback = partial(self.open, action, args)
        self.add_item(button)

    def quiz_buttons(self):
        self.clear_items()
        for i, answer in enumerate(self.answers):
            self.button(str(i + 1), 'answer', i // 5, answer.answer_id)
        self.button('↩️ Отказаться отвечать', 'leave', 4)

    async def navigate(self, interaction):
        await self.answer(interaction, self.servise.mine(self.parse_page(interaction.custom_id)))

    async def open(self, action, args, interaction):
        await interaction.response.defer(invisible=True)
        if action == 'home':
            from app.service.menu import MenuService
            return await self.answer(interaction, MenuService(interaction.user, interaction.guild).menu())
        if action == 'start':
            if self.ds_id in self.active:
                return await interaction.followup.send('Сначала завершите текущий вопрос.', ephemeral=True)
            self.active[self.ds_id] = self
            try:
                result = await self.servise.start()
                await self.answer(interaction, result)
                view = result.view
                self.active[self.ds_id] = view
                view.deadline = monotonic() + 60
                view.timer = asyncio.create_task(view.expire(interaction, self.servise))
            except BaseException:
                self.active.pop(self.ds_id, None)
                raise
            return
        if action in ('leave', 'resume', 'answer'):
            async with self.lock:
                if self.active.get(self.ds_id) is not self or monotonic() >= self.deadline:
                    return await interaction.followup.send('Вопрос уже закрыт.', ephemeral=True)
                if action == 'answer':
                    reason = None if args else 'Отказ засчитан как неправильный ответ.'
                    result = await self.servise.finish(self.question.question_id, *args, reason=reason)
                    self.timer.cancel()
                    self.active.pop(self.ds_id, None)
                    self.stop()
                    return await self.answer(interaction, result)
                if action == 'leave':
                    self.clear_items()
                    self.button('Отказаться', 'answer', 0)
                    self.button('Продолжить', 'resume', 0)
                else:
                    self.quiz_buttons()
                return await interaction.edit_original_response(
                    content='Отказ засчитывается как неправильный ответ.' if action == 'leave' else None,
                    view=self)
        await self.answer(interaction, getattr(self.servise, action)(*args))

    async def expire(self, interaction, service):
        await asyncio.sleep(max(0, self.deadline - monotonic()))
        async with self.lock:
            if self.active.get(self.ds_id) is not self:
                return
            try:
                result = await service.finish(self.question.question_id, reason='⏳ Время вышло')
                await self.answer(interaction, result)
            except BotError as error:
                await interaction.edit_original_response(content=error.to_msg, embed=None, view=None)
            except HTTPException:
                pass  # The player may have deleted the message.
            finally:
                self.active.pop(self.ds_id, None)
                self.stop()
