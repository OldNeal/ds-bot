import json

from app.redis.base import BaseStore
from app.redis.keys import RedisKeys


class TelegramBridgeStore(BaseStore):
    async def read(self, stream, start='0-0', block=1000):
        batches = await self.client.xread({stream: start}, count=30, block=block)
        return [
            (entry_id, json.loads(fields['post']))
            for _, entries in batches
            for entry_id, fields in entries
        ]

    def stream(self, source_id):
        return RedisKeys.TELEGRAM_BRIDGE_STREAM.format(source_id=source_id)

    def post_key(self, source_id, target_id, post_id):
        return RedisKeys.TELEGRAM_BRIDGE_POST.format(
            source_id=source_id, target_id=target_id, post_id=post_id,
        )

    async def load(self, key):
        fields = await self.client.hgetall(key)
        return json.loads(fields.get('posts', '{}')), json.loads(fields.get('messages', '[]'))

    async def save_messages(self, key, messages):
        await self.client.hset(key, 'messages', json.dumps(messages))

    async def complete(self, stream, key, posts, entry_ids):
        async with self.client.pipeline(transaction=True) as pipe:
            pipe.hset(key, 'posts', json.dumps(posts, ensure_ascii=False))
            pipe.xdel(stream, *entry_ids)
            await pipe.execute()
