from discord import InputTextStyle, Interaction
from discord.ui import InputText

from app.ds.modal.base import BaseModal
from app.service.history_edit import HistoryEditService


class HistoryEditModal(BaseModal[HistoryEditService]):
    ephemeral = True

    def __init__(self, ds_id):
        super().__init__(title='Добавить запись истории', service_cls=HistoryEditService, ds_id=ds_id)
        self.user_id = InputText(label='OldNeal ID игрока', max_length=10)
        self.date = InputText(label='Дата с часовым поясом', placeholder='2024-01-31T12:00:00+03:00', max_length=40)
        self.old = InputText(label='Было: путь:последовательность или -', max_length=20)
        self.new = InputText(label='Стало: путь:последовательность или -', max_length=20)
        self.note = InputText(label='Примечание или -', style=InputTextStyle.long, max_length=1000)
        for field in (self.user_id, self.date, self.old, self.new, self.note):
            self.add_item(field)

    async def submit(self, interaction: Interaction, service: HistoryEditService):
        answer = await service.prepare(*(field.value or '' for field in
            (self.user_id, self.date, self.old, self.new, self.note)))
        await self.answer(interaction, answer)
