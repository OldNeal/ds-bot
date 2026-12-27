from app.redis.base import BaseStore
from app.redis.keys import RedisKeys


class ChatStore(BaseStore):
    defaults = {'redact_setting': 'admin', 'auto_delete_messages': False, 'message_ttl_minutes': 60}

    def key(self, guild_id):
        return RedisKeys.DISCORD_CHAT_SETTINGS.format(guild_id=guild_id)

    async def get(self, guild_id):
        values = await self.client.hgetall(self.key(guild_id))
        result = dict(self.defaults)
        if values.get('redact_setting') in ('member', 'admin', 'owner'):
            result['redact_setting'] = values['redact_setting']
        result['auto_delete_messages'] = values.get('auto_delete_messages', 'false') == 'true'
        try:
            result['message_ttl_minutes'] = max(1, int(values.get('message_ttl_minutes', 60)))
        except (ValueError, TypeError):
            pass
        return result

    async def set(self, guild_id, changes):
        await self.client.hset(self.key(guild_id), mapping={
            k: str(v).lower() if isinstance(v, bool) else str(v) for k, v in changes.items()
        })

    async def delete(self, guild_id):
        await self.client.delete(self.key(guild_id))
