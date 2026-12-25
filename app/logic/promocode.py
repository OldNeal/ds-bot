from app.logic.base import BaseLogic
from app.logic.utils import class_decor
from app.exception.base import CoreError


@class_decor
class PromoCodeLogic(BaseLogic):
    async def activate(self, code: str):
        result = await self.client.promocode_activate(self.schemas.QueryPromoCodeActivate(code=code))
        if (isinstance(result, self.schemas.BaseExceptionResponse) and result.status_code == 409
                and result.message == 'Эффект из этого источника уже действует'):
            raise CoreError('Этот промокод нельзя активировать, пока действует полученный от него эффект.',
                            status_code=409)
        return result
