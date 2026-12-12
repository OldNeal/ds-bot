from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class PromoCodeLogic(BaseLogic):
    async def activate(self, code: str):
        result = await self.client.promocode_activate(self.schemas.QueryPromoCodeActivate(code=code))
        return result
