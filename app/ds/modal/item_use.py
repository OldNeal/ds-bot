from discord import InputTextStyle, Interaction
from discord.ui import InputText

from app.ds.modal.base import BaseModal
from app.exception.base import CoreError


class ItemUseInputModal(BaseModal):
    update_message = True

    def __init__(self, view):
        key, parameter = view.draft.next_argument
        super().__init__(title=(parameter.name or key)[:45], service_cls=view.service_cls, ds_id=view.ds_id)
        self.view = view
        options = parameter.options() if not parameter.is_user else []
        labels = ', '.join(str(value) for _, value in options)
        self.value = InputText(label=(parameter.name or key)[:45],
                               placeholder=(labels[:100] or None), max_length=4000,
                               style=InputTextStyle.long if parameter.type_ in ('str', 'text', 'json', 'dict', 'list') else InputTextStyle.short)
        self.add_item(self.value)

    async def submit(self, interaction: Interaction, service):
        self.view.claim()
        try:
            answer = await service.use_value(self.view.item_id, self.view.page, self.view.draft,
                                             self.view.actor_id, raw=(self.value.value or '').strip())
        except CoreError:
            self.view.closed = False
            raise
        await self.answer(interaction, answer)


class ItemUseQuantityModal(BaseModal):
    update_message = True

    def __init__(self, view):
        super().__init__(title='Количество предметов', service_cls=view.service_cls, ds_id=view.ds_id)
        self.view = view
        self.value = InputText(label='Количество', max_length=10, value='1')
        self.add_item(self.value)

    async def submit(self, interaction: Interaction, service):
        self.view.claim()
        try:
            answer = await service.use_quantity(self.view.item_id, self.view.page, self.view.draft,
                                                self.view.actor_id, self.value.value or '')
        except CoreError:
            self.view.closed = False
            raise
        await self.answer(interaction, answer)
