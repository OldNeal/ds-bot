from __future__ import annotations

from typing import TYPE_CHECKING

from discord import Interaction
from discord.ui import InputText

from app.ds.modal.base import BaseModal

if TYPE_CHECKING:
    from app.ds.view.account_link import AccountLinkView
    from app.service.account_link import AccountLinkService


class AccountLinkCodeModal(BaseModal['AccountLinkService']):
    update_message = True

    def __init__(self, link_view: AccountLinkView):
        super().__init__(
            title='Подтвердить привязку',
            service_cls=link_view.service_cls,
            ds_id=link_view.ds_id,
        )
        self.link_view = link_view
        self.code = InputText(label='Одноразовый код из Telegram', min_length=8, max_length=8)
        self.add_item(self.code)

    async def submit(self, interaction: Interaction, service: AccountLinkService):
        await self.link_view.answer(interaction, service.review(self.link_view.request_id, self.code.value))
        self.link_view.stop()


class NewLinkModal(BaseModal['AccountLinkService']):
    def __init__(self, service_cls: type[AccountLinkService], ds_id: int):
        super().__init__(title='Привязать Telegram', service_cls=service_cls, ds_id=ds_id)
        self.telegram_id = InputText(label='ID пользователя Telegram', max_length=19)
        self.add_item(self.telegram_id)

    async def submit(self, interaction: Interaction, service: AccountLinkService):
        answer = await service.link(None, self.telegram_id.value)
        await self.answer(interaction, answer)
