from discord.ui import InputText

from app.ds.modal.base import BaseModal
from app.exception.base import CoreError


class ActionPointsModal(BaseModal):
    update_message = True

    def __init__(self, view):
        super().__init__(title='Количество очков', service_cls=view.service_cls, ds_id=view.ds_id)
        self.view = view
        self.value = InputText(label='Количество очков', max_length=10)
        self.add_item(self.value)

    async def submit(self, interaction, service):
        raw = (self.value.value or '').strip()
        if not raw.isascii() or not raw.isdecimal():
            raise CoreError('Введите целое неотрицательное число.')
        points = int(raw)
        if points < self.view.action.min_points or points > 2**31 - 1:
            raise CoreError(f'Введите число от {self.view.action.min_points} до {2**31 - 1}.')
        self.view.claim()
        await self.answer(interaction, await service.confirm_catalog_action(
            self.view.action, self.view.catalog_page, self.view.actor_id, points, self.view.request_id))
