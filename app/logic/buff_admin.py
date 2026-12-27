from app.logic.base import BaseLogic
from app.logic.utils import class_decor
from app.core.schemas import BaseExceptionResponse, HTTPValidationError
from app.exception.base import CoreError


@class_decor
class BuffAdminLogic(BaseLogic):
    async def catalog(self):
        result = await self.client.admin_buff_catalog(headers={'is_admin': 'true'})
        if isinstance(result, BaseExceptionResponse):
            raise CoreError(result.message, status_code=result.status_code)
        if isinstance(result, HTTPValidationError):
            raise CoreError('Core отклонил запрос каталога эффектов.')
        return result.root

    async def grants(self, page):
        return await self.client.admin_buff_list(page=page, per_page=5, headers={'is_admin': 'true'})

    async def player(self, user_id, page):
        return await self.client.buff_list(history=False, page=page, per_page=5, headers={'user_id': str(user_id)})

    async def grant(self, data):
        return await self.client.admin_buff_grant(data, headers={'is_admin': 'true'})

    async def revoke(self, grant_id):
        return await self.client.admin_buff_revoke(grant_id, headers={'is_admin': 'true'})
