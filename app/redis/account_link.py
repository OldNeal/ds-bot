import json
from uuid import UUID

from redis.asyncio.client import Pipeline

from app.redis.base import BaseStore
from app.redis.keys import RedisKeys


class AccountLinkStore(BaseStore):
    def lock(self, event_id: str):
        request_key = RedisKeys.ACCOUNT_LINK_REQUEST.format(request_id=UUID(event_id))
        return self.client.lock(f'{request_key}:lock', timeout=60, blocking_timeout=2)

    async def awaiting_delivery(self, event_id: str) -> bool:
        request_key = RedisKeys.ACCOUNT_LINK_REQUEST.format(request_id=UUID(event_id))
        data = await self.client.get(request_key)
        return bool(data and json.loads(data)['status'] in {'delivering', 'pending'})

    async def mark_delivered(self, delivery_key: str, event_id: str, *, failed: bool = False) -> None:
        request_key = RedisKeys.ACCOUNT_LINK_REQUEST.format(request_id=UUID(event_id))

        async def acknowledge(pipe: Pipeline) -> None:
            data = await pipe.get(request_key)
            request = json.loads(data) if data else None
            pipe.multi()
            if request and (request['status'] == 'delivering' or (failed and request['status'] == 'pending')):
                request['status'] = 'delivery_failed' if failed else 'pending'
                if failed:
                    request['code_digest'] = ''
                pipe.set(request_key, json.dumps(request), xx=True, keepttl=True)
            pipe.delete(delivery_key)

        await self.client.transaction(acknowledge, request_key)
