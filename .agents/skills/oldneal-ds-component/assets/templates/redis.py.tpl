from app.redis.base import BaseStore
from app.redis.keys import RedisKeys


class FeatureStore(BaseStore):
    async def get_value(self, field: int) -> int | None:
        value = await self.client.hget(RedisKeys.FEATURE_VALUES, field)
        return int(value) if value is not None else None
