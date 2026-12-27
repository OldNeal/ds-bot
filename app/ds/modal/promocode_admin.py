from discord import Interaction
from discord.ui import InputText

from app.ds.modal.base import BaseModal
from app.service.promocode_admin import PromoCodeAdminService


class PromoCreateModal(BaseModal[PromoCodeAdminService]):
    ephemeral = True

    def __init__(self, ds_id):
        super().__init__(title='Создать промокод', service_cls=PromoCodeAdminService, ds_id=ds_id)
        self.code = InputText(label='Код', max_length=100)
        self.total = InputText(label='Общий лимит активаций', value='1', max_length=10)
        self.user = InputText(label='Лимит на игрока', value='1', max_length=10)
        self.cooldown = InputText(label='Пауза в секундах', value='0', max_length=10)
        for field in (self.code, self.total, self.user, self.cooldown):
            self.add_item(field)

    async def submit(self, interaction: Interaction, service: PromoCodeAdminService):
        answer = await service.start(*(field.value or '' for field in
            (self.code, self.total, self.user, self.cooldown)))
        await self.answer(interaction, answer)


class PromoRewardModal(BaseModal[PromoCodeAdminService]):
    update_message = True

    def __init__(self, view, selected):
        super().__init__(title='Параметры награды', service_cls=view.service_cls, ds_id=view.ds_id)
        self.view = view
        self.selected = selected
        if view.mode == 'items':
            self.quantity = InputText(label='Количество', value='1', max_length=10)
            self.add_item(self.quantity)
        else:
            self.magnitude = InputText(label='Величина', value='1', max_length=7)
            self.duration = InputText(label='Срок в секундах или -', value='-', max_length=10)
            self.uses = InputText(label='Применения или -', value='-', max_length=10)
            for field in (self.magnitude, self.duration, self.uses):
                self.add_item(field)

    async def submit(self, interaction: Interaction, service: PromoCodeAdminService):
        view = self.view
        async with view.lock:
            if view.is_finished():
                return
            if view.mode == 'items':
                answer = await service.add_item(
                    view.draft, view.actor_id, int(self.selected), self.quantity.value,
                )
            else:
                answer = await service.add_buff(
                    view.draft, view.actor_id, self.selected,
                    self.magnitude.value, self.duration.value, self.uses.value,
                )
            view.stop()
            await self.answer(interaction, answer)
