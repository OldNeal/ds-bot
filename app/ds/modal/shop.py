from discord import Interaction
from discord.ui import InputText

from app.ds.modal.base import BaseModal
from app.exception.base import CoreError


class ShopQuantityModal(BaseModal):
    update_message = True

    def __init__(self, view, token):
        super().__init__(title='Купить товар', service_cls=view.service_cls, ds_id=view.ds_id)
        self.view, self.token = view, token
        self.quantity = InputText(label=f'Количество (от 1 до {view.maximum})', max_length=10, value='1')
        self.add_item(self.quantity)

    async def submit(self, interaction: Interaction, service):
        if self.view.closed:
            raise CoreError('Покупка уже обрабатывается.')
        self.view.closed = True
        try:
            answer = await service.buy(self.token, self.view.page, self.quantity.value or '')
        except CoreError as error:
            if isinstance(error.code, int) and 400 <= error.code < 500:
                self.view.closed = False
            raise
        await self.answer(interaction, answer)
