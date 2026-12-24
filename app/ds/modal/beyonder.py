from __future__ import annotations

from typing import TYPE_CHECKING

from discord import Interaction
from discord.ui import InputText

from app.ds.modal.base import BaseModal

if TYPE_CHECKING:
    from app.service.beyonder import BeyonderService


class BeyonderModal(BaseModal['BeyonderService']):
    def __init__(
        self, title: str, field_label: str, service_cls: type[BeyonderService],
        ds_id: int, action: str, args: tuple,
    ):
        super().__init__(title=title, service_cls=service_cls, ds_id=ds_id)
        self.input = InputText(label=field_label, max_length=100)
        self.add_item(self.input)
        self.action = action
        if action == 'prepare_meditation':
            self.ephemeral = True
        self.args = args

    async def submit(self, interaction: Interaction, service: BeyonderService):
        answer = await getattr(service, self.action)(*self.args, self.input.value)
        await self.answer(interaction, answer)
