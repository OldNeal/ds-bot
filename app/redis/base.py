from config import settings
from redis.asyncio import Redis
from datetime import datetime
from app.logging.base import botlog
from app.exception.base import RedisError

redis_client = Redis(
    host=settings.redis_host,
    port=settings.redis_port,
    password=settings.redis_password,
    decode_responses=True
)

async def redis_ping(logged: bool = False):
            try:
                start = datetime.now()
                response = await redis_client.ping()
                if response:
                    end = datetime.now()
                    result = f'{int((end - start).total_seconds()*1000)}'
                    if logged:
                        botlog.logger.info('Redis работает', ping=result)
                    return result
            except Exception as e:
                raise RedisError(error=str(e))


class BaseStore:
    def __init__(self, client: Redis, **kwargs):
        self.client = client
        self.kwargs = kwargs
