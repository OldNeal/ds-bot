from asyncio import Lock

from discord import ButtonStyle, Interaction
from discord.ui import Button

from app.ds.view.base import BaseView
from app.validate.ds import Answer


class AdminConfirmView(BaseView):
    def __init__(self, *args, **kwargs):
        self.lock = Lock()
        super().__init__(*args, **kwargs)
        self.timeout = 300

    def add_items(self, action, data, actor_id):
        self.action, self.data, self.actor_id = action, data, actor_id
        for label, style, callback in (('Подтвердить', ButtonStyle.success, self.confirm), ('Отмена', ButtonStyle.secondary, self.cancel)):
            button = Button(label=label, style=style)
            button.callback = callback
            self.add_item(button)

    async def confirm(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        async with self.lock:
            if self.is_finished():
                return
            self.stop()
            await self.answer(interaction, self.servise.execute(self.action, self.data, self.actor_id))

    async def cancel(self, interaction: Interaction):
        async with self.lock:
            if self.is_finished():
                await interaction.response.defer()
                return
            self.stop()
            await self.answer(interaction, Answer(content='Отменено.'))
