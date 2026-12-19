import asyncio
from time import perf_counter

from httpx2 import RequestError

from app.core.schemas import AnswerMain
from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class PingLogic(BaseLogic):
    async def core_ping(self) -> int | None:
        start = perf_counter()
        try:
            response = await asyncio.wait_for(self.client.main_endpoint(), timeout=5)
        except (RequestError, TimeoutError, OSError):
            return None
        if isinstance(response, AnswerMain):
            return round((perf_counter() - start) * 1000)
        return None
