from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class ShopLogic(BaseLogic):
    async def offers_page(self, page: int):
        result = await self.client.shop_pages(page=page, per_page=8)
        return result

    async def offers(self):
        result = await self.client.shop_list()
        return result

    async def buy(self, code: str, price: str, quantity: int = 1):
        result = await self.client.shop_buy(self.schemas.ShopBuy(price=price, quantity=quantity), code=code)
        return result
