from app.ds.buttons.shop import ShopIKB
from app.ds.text.shop import ShopText
from app.logic.shop import ShopLogic
from app.service.main import BotService
from app.validate.ds import Answer
from app.validate.shop import offer_token, price_token, purchase_limit
from app.validate.item_quantity import parse_number

PAGE_SIZE = 8


class ShopService(BotService):
    logic_class: type[ShopLogic] = ShopLogic
    logic: ShopLogic
    text: type[ShopText] = ShopText
    ikb_cls = ShopIKB
    IKB: ShopIKB

    async def available_page(self, page: int):
        data = await self.logic.offers_page(0)
        offers = list(data.offers)
        for index in range(1, data.pages):
            offers.extend((await self.logic.offers_page(index)).offers)
        offers = [offer for offer in offers
                  if not offer.availability.blocked_by and purchase_limit(offer) > 0]
        count = len(offers)
        pages = max(1, (count + PAGE_SIZE - 1) // PAGE_SIZE)
        page = max(0, min(page, pages - 1))
        return page, pages, count, offers[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]

    async def show(self, page: int = 0, notice: str | None = None) -> Answer:
        page, pages, count, visible = await self.available_page(page)
        return Answer(content=notice, embed=self.text.catalog(count, page, pages),
                      view=self.IKB.catalog(offers=visible, page=page, pages=pages), ephemeral=True)

    async def offer(self, token: str, page: int, price_page: int = 0) -> Answer:
        _, _, _, offers = await self.available_page(page)
        matches = [offer for offer in offers if offer_token(offer.code) == token]
        if len(matches) != 1:
            return await self.show(page, self.text.offer_unavailable)
        offer = matches[0]
        return Answer(embed=self.text.offer(offer), view=self.IKB.offer(offer=offer, page=page, price_page=price_page), ephemeral=True)

    async def buy(self, token: str, page: int, raw_quantity: str = '1') -> Answer:
        _, _, _, offers = await self.available_page(page)
        matches = [(offer, price) for offer in offers for price, items in offer.prices.items()
                   if price_token(offer, price, items) == token]
        if len(matches) != 1 or matches[0][0].availability.blocked_by:
            return await self.show(page, self.text.price_changed)
        offer, price = matches[0]
        maximum = purchase_limit(offer)
        if maximum < 1:
            return await self.show(page, self.text.price_changed)
        quantity = parse_number(raw_quantity, maximum)
        result = await self.logic.buy(offer.code, price, quantity)
        return Answer(content=self.text.purchased(result), view=self.IKB.result(page=page), ephemeral=True)

    def menu(self) -> Answer:
        from app.service.menu import MenuService

        return MenuService(
            self.user, self.guild, user_id=self.logic.user_id, request_id=self.request_id,
        ).menu()
