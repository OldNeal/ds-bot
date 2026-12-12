from discord import Interaction
from discord.ui import InputText

from app.ds.modal.base import BaseModal
from app.service.promocode import PromoCodeService


class PromoCodeModal(BaseModal[PromoCodeService]):
    ephemeral = True

    def __init__(self, ds_id: int):
        super().__init__(title='Активация промокода', service_cls=PromoCodeService, ds_id=ds_id)
        self.code = InputText(label='Промокод', max_length=100)
        self.add_item(self.code)

    async def submit(self, interaction: Interaction, service: PromoCodeService):
        await self.answer(interaction, await service.activate(self.code.value))
