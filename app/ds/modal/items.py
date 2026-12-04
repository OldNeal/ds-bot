from __future__ import annotations

from typing import TYPE_CHECKING

from discord import Interaction
from discord.ui import InputText, Label

from app.ds.modal.base import BaseDesignerModal

if TYPE_CHECKING:
    from app.service.items import ItemService


class OptionalRecipientLabel(Label):
    def to_component_dict(self):
        payload = super().to_component_dict()
        # Pycord 2.7.2 rebuilds the nested input as required during serialization.
        payload['component']['required'] = False
        return payload


class ItemTransferModal(BaseDesignerModal['ItemService']):
    update_message = True

    def __init__(self, service_cls: type[ItemService], ds_id: int, item_id: int, item_name: str):
        title = f'Передать: {item_name}'
        if len(title) > 45:
            title = f'{title[:44]}…'
        super().__init__(title=title, service_cls=service_cls, ds_id=ds_id)
        self.item_id = item_id
        self.quantity = InputText(max_length=10)
        self.discord_id = InputText(max_length=20, required=False)
        self.oldneal_id = InputText(max_length=10, required=False)
        self.add_item(Label('Количество', self.quantity))
        self.add_item(OptionalRecipientLabel(
            'Discord ID получателя', self.discord_id, description='Заполните один из двух ID.',
        ))
        self.add_item(OptionalRecipientLabel('OldNeal ID получателя', self.oldneal_id))

    async def submit(self, interaction: Interaction, service: ItemService):
        answer = await service.prepare_transfer(
            self.item_id,
            (self.quantity.value or '').strip(),
            (self.discord_id.value or '').strip(),
            (self.oldneal_id.value or '').strip(),
        )
        await self.answer(interaction, answer)
