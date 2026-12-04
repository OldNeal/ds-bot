from app.core import schemas
from app.exception.base import CoreError
from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class ItemLogic(BaseLogic):
    async def account(self, user_id: int):
        result = await self.client.user_search(purpose_user_id=user_id)
        if isinstance(result, schemas.BaseExceptionResponse):
            return result
        if not isinstance(result, schemas.AnswerUsersBody):
            raise CoreError('Core не смог найти аккаунт')
        return next((user for user in result.users if user.user_id == user_id), None)

    async def items(self, source: str, page: int | None, user_id: int | None = None):
        result = (
            await self.client.item_inventory(purpose_user_id=user_id, page=page, per_page=10)
            if source == 'inventory'
            else await self.client.item_list(page=page, per_page=10)
        )
        if isinstance(result, schemas.HTTPValidationError):
            raise CoreError('Core отклонил запрос списка предметов')
        return result

    async def item(self, item_id: int, source: str):
        result = (
            await self.client.item_inventory_info(id=item_id)
            if source == 'inventory'
            else await self.client.item_info(item_id)
        )
        if isinstance(result, schemas.HTTPValidationError):
            raise CoreError('Недопустимый ID предмета')
        return result

    async def change(self, action: str, item_id: int, quantity: int, recipient_id: int):
        data = dict(purpose_user_id=recipient_id, item_id=item_id, quantity=quantity)
        if action == 'transfer':
            result = await self.client.item_transfer(schemas.QueryItemTransfer(**data))
        else:
            method = self.client.item_give if action == 'give' else self.client.item_take
            result = await method(schemas.QueryItemChange(**data), headers={'is_admin': 'true', 'notify_recipient': 'false'})
        if isinstance(result, schemas.HTTPValidationError):
            raise CoreError('Core отклонил параметры операции')
        return result
