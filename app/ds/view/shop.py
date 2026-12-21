from discord import Interaction, SelectOption
from discord.ui import Button, InputText, Select

from app.core.schemas import ItemInfo
from app.ds.view.base import BaseView
from app.ds.modal.base import BaseModal
from app.exception.base import CoreError
from app.validate.shop import has_free_price, offer_token, price_token, purchase_limit


class ShopView(BaseView):
    def __init__(self, service_cls, ds_id, **kwargs):
        super().__init__(service_cls, ds_id, **kwargs)
        self.timeout = 300

    def back_button(self):
        button = Button(label='К товарам', emoji='↩️', custom_id='shop:back', row=2)
        button.callback = self.back
        self.add_item(button)

    async def back(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.show(self.page))


class ShopCatalogView(ShopView):
    def add_items(self, offers, page, pages):
        self.page = page
        if offers:
            options = []
            for offer in offers:
                marker = ('⛔ ' if offer.availability.blocked_by else '') + ('🎁 ' if has_free_price(offer) else '')
                options.append(SelectOption(label=(marker + offer.item.name)[:100] or 'Товар',
                                            emoji=offer.item.emodzi or '📦', value=offer_token(offer.code)))
            select = Select(placeholder='🛍️ Выберите товар', custom_id='shop:offer', options=options, row=0)
            select.callback = self.select
            self.add_item(select)
        self.add_button_page(self.to_page, page, pages)
        button = Button(label='В меню', emoji='↩️', custom_id='shop:menu', row=2)
        button.callback = self.menu
        self.add_item(button)

    async def select(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.offer(interaction.data['values'][0], self.page))

    async def to_page(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.show(self.parse_page(interaction.custom_id)))

    async def menu(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.menu())


class ShopOfferView(ShopView):
    def add_items(self, offer, page, price_page):
        self.page = page
        self.token = offer_token(offer.code)
        self.closed = False
        self.maximum = purchase_limit(offer)
        options = []
        if not offer.availability.blocked_by and self.maximum > 0:
            for price, items in offer.prices.items():
                parts = [ItemInfo.model_validate(item) for item in items]
                label = ', '.join(f'{item.emodzi or "📦"} {item.name} × {item.quantity or 1}' for item in parts)
                options.append(SelectOption(label=(label or '🎁 Получить бесплатно')[:100],
                                            value=price_token(offer, price, items)))
        pages = max(1, (len(options) + 24) // 25)
        self.price_page = max(0, min(price_page, pages - 1))
        if options:
            select = Select(placeholder='💰 Выберите цену', custom_id='shop:buy',
                            options=options[self.price_page * 25:(self.price_page + 1) * 25], row=0)
            select.callback = self.buy
            self.add_item(select)
        self.add_button_page(self.to_price_page, self.price_page, pages, row=1)
        self.page = page
        self.back_button()

    async def to_price_page(self, interaction: Interaction):
        if self.closed:
            raise CoreError('Покупка уже обрабатывается.')
        self.closed = True
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.offer(
            self.token, self.page, self.parse_page(interaction.custom_id),
        ))

    async def back(self, interaction: Interaction):
        if self.closed:
            raise CoreError('Покупка уже обрабатывается.')
        self.closed = True
        await super().back(interaction)

    async def buy(self, interaction: Interaction):
        if self.closed:
            await interaction.response.send_message('Покупка уже обрабатывается.', ephemeral=True)
            return
        if self.maximum == 1:
            self.closed = True
            await interaction.response.defer(invisible=True)
            try:
                await self.answer(interaction, self.servise.buy(interaction.data['values'][0], self.page))
            except CoreError as error:
                if isinstance(error.code, int) and 400 <= error.code < 500:
                    self.closed = False
                raise
            return
        await interaction.response.send_modal(ShopQuantityModal(self, interaction.data['values'][0]))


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


class ShopResultView(ShopView):
    def add_items(self, page):
        self.page = page
        self.back_button()
