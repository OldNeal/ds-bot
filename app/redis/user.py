from app.redis.base import BaseStore
from app.redis.keys import RedisKeys


class UserStore(BaseStore):
    async def get_user_id_by_ds_id(self, ds_id: int) -> int | None:
        value = await self.client.hget(RedisKeys.DISCORD_USERS, ds_id)
        return int(value) if value is not None else None

    async def get_ds_id(self, user_id: int) -> int | None:
        field = RedisKeys.DISCORD_USER_FIELD.format(user_id=user_id)
        value = await self.client.hget(RedisKeys.GENERAL_USERS, field)
        return int(value) if value is not None else None

    async def get_server_id_by_ds_id(self, ds_id: int) -> int | None:
        value = await self.client.hget(RedisKeys.DISCORD_SERVERS, ds_id)
        return int(value) if value is not None else None
