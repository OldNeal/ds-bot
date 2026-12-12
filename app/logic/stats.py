from app.logic.base import BaseLogic
from app.logic.utils import class_decor

@class_decor
class StatsLogic(BaseLogic):
    async def all(self):
        result = await self.client.stats_all()
        return result

    async def search_path(self, value: str, page: int | None = None):
        result = await self.client.search_path(value, page=page)
        return result
