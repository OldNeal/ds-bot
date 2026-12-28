from app.logic.base import BaseLogic
from app.logic.utils import class_decor
from app.validate.stats import LeaderboardKind

@class_decor
class StatsLogic(BaseLogic):
    async def all(self):
        result = await self.client.stats_all()
        return result

    async def leaderboard(self, kind: LeaderboardKind):
        return await self.client.stats_leaderboard(kind)

    async def search_path(self, value: str, page: int | None = None):
        result = await self.client.search_path(value, page=page)
        return result

    async def sequence_beyonders(self, sequence: int, page: int = 0):
        return await self.client.stats_sequence_beyonders(sequence, page=page, per_page=5)
