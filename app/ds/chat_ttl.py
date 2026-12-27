from redis.exceptions import RedisError


async def public_answer_ttl(guild_id):
    if guild_id is None:
        return None
    from app.redis.store import store
    try:
        settings = await store.chat.get(guild_id)
    except RedisError:
        return None
    return settings['message_ttl_minutes'] * 60 if settings['auto_delete_messages'] else None
