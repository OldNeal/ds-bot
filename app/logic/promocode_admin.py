from app.logic.base import BaseLogic
from app.logic.utils import class_decor
from app.core.schemas import BaseExceptionResponse, HTTPValidationError
from app.exception.base import CoreError


@class_decor
class PromoCodeAdminLogic(BaseLogic):
    async def listing(self, page):
        return await self.client.promocode_list(page=page, per_page=5)

    async def inventory(self, page):
        return await self.client.item_inventory(page=page, per_page=10)

    async def item(self, item_id):
        return await self.client.item_inventory_info(id=item_id)

    async def catalog(self):
        result = await self.client.admin_buff_catalog(headers={'is_admin': 'true'})
        if isinstance(result, BaseExceptionResponse):
            raise CoreError(result.message, status_code=result.status_code)
        if isinstance(result, HTTPValidationError):
            raise CoreError('Core отклонил запрос каталога эффектов.')
        return result.root

    async def exists(self, code):
        result = await self.client.promocode_exists(self.schemas.QueryPromoCodeExists(code=code))
        if isinstance(result, BaseExceptionResponse):
            raise CoreError(result.message, status_code=result.status_code)
        if isinstance(result, HTTPValidationError):
            raise CoreError('Core отклонил проверку промокода.')
        return result.exists

    async def create(self, data):
        return await self.client.promocode_create(data, headers={'is_admin': 'true'})
