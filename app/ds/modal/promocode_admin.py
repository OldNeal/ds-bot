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
