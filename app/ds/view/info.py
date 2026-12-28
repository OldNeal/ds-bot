import asyncio

from app.ds.view.base import BaseView
from app.validate.ds import Answer


class InfoInvitationView(BaseView):
    def add_items(self, *, user_id, platform=None, list_context=None, beyonder_list_context=None):
        self.user_id = user_id
        self.platform = platform
        self.list_context = list_context
        self.beyonder_list_context = beyonder_list_context
        self.lock = asyncio.Lock()
        self.sent = False
        self.add_confirmation('info:invite', self.invite, self.back)

    async def invite(self, interaction):
        async with self.lock:
            if self.sent:
                return
            await self.servise.logic.invite(self.user_id)
            self.sent = True
            self.clear_items()
            self.add_control('info:invite:back', 'К карточке', self.back, emoji='↩️')
            await self.answer(interaction, Answer(
                content='✅ Приглашение отправлено.', view=self, ephemeral=True,
            ))

    async def back(self, interaction):
        await self.answer(interaction, self.profile())

    async def profile(self):
        return await self.servise.info_by_user_id(
            self.user_id, self.platform, self.list_context,
            beyonder_list_context=self.beyonder_list_context,
        )
