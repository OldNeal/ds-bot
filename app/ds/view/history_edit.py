from asyncio import Lock

from discord import Interaction

from app.ds.view.base import BaseView
from app.ds.text.history_edit import HistoryEditText
from app.validate.ds import Answer


class HistoryEditConfirmView(BaseView):
    def __init__(self, *args, **kwargs):
        self.lock = Lock()
        super().__init__(*args, **kwargs)
        self.timeout = 300

    def add_items(self, user_id, body, actor_id):
        self.user_id, self.body, self.actor_id = user_id, body, actor_id
        self.add_confirmation('history_edit', self.confirm, self.cancel)

    async def confirm(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        async with self.lock:
            if self.is_finished():
                return
            self.stop()
            await self.answer(interaction, self.servise.create(self.user_id, self.body, self.actor_id))

    async def cancel(self, interaction: Interaction):
        async with self.lock:
            if self.is_finished():
                await interaction.response.defer()
                return
            self.stop()
            await self.answer(interaction, Answer(content=HistoryEditText.cancelled))
