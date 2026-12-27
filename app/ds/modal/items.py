from __future__ import annotations

from typing import TYPE_CHECKING

from discord import Interaction
from discord.ui import InputText, Label

from app.ds.modal.base import BaseDesignerModal, BaseModal
from app.ds.text.items import ACTIONS
from app.validate.item_quantity import MAX_ITEM_VALUE, parse_number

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


class ItemSearchModal(BaseModal):
    update_message = True

    def __init__(self, view):
        super().__init__(title='Поиск предметов', service_cls=view.service_cls, ds_id=view.ds_id)
        self.view = view
        self.query = InputText(label='Название, тег или ID', max_length=100)
        self.add_item(self.query)

    async def submit(self, interaction: Interaction, service):
        options = self.view.options() | {'query': self.query.value.strip()}
        await self.answer(interaction, await service.show_list(self.view.source, **options))


class ItemActionModal(BaseModal):
    update_message = True

    def __init__(self, view):
        super().__init__(title=ACTIONS[view.action], service_cls=view.service_cls, ds_id=view.ds_id)
        self.view = view
        self.quantity = InputText(label='Количество', max_length=10, value=str(view.quantity or 1))
        self.discord_id = InputText(label='ID Discord', max_length=20, required=False)
        self.oldneal_id = InputText(label='ID OldNeal', max_length=10, required=False)
        for field in (self.quantity, self.discord_id, self.oldneal_id):
            self.add_item(field)

    async def submit(self, interaction: Interaction, service):
        view = self.view
        quantity = parse_number(self.quantity.value, MAX_ITEM_VALUE)
        recipient = view.recipient or await service.recipient_id(
            discord_id=self.discord_id.value, oldneal_id=self.oldneal_id.value,
        )
        if recipient is None:
            recipient = service.actor_id()
        await self.answer(interaction, await service.start_action(
            view.action, view.item_id, view.source, quantity=quantity, recipient=recipient,
        ))
