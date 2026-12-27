from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class HistoryEditLogic(BaseLogic):
    async def create(self, user_id, body):
        return await self.client.advancement_create(body, user_id, headers={'is_admin': 'true'})
