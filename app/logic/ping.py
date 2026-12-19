import asyncio
from time import perf_counter

from discord import Bot, HTTPException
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

    async def discord_ping(self, bot: Bot) -> int | None:
        if bot.user is None:
            return None
        start = perf_counter()
        try:
            await asyncio.wait_for(bot.fetch_user(bot.user.id), timeout=5)
        except (HTTPException, TimeoutError, OSError):
            return None
        return round((perf_counter() - start) * 1000)
