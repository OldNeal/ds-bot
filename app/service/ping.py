import asyncio
from time import perf_counter

from discord import Bot, HTTPException

from app.ds.text.ping import PingText
from app.logic.ping import PingLogic
from app.service.base import BaseService
from app.validate.ds import Answer


class PingService(BaseService):
    logic_class = PingLogic
    logic: PingLogic
    text = PingText

    @classmethod
    async def from_discord(cls, user, guild):
        return cls(user, guild)

    async def show(self, bot: Bot) -> Answer:
        core, discord = await asyncio.gather(self.logic.core_ping(), self.discord_ping(bot))
        return Answer(content=self.text.render(core, discord), ephemeral=True)

    @staticmethod
    async def discord_ping(bot: Bot) -> int | None:
        if bot.user is None:
            return None
        start = perf_counter()
        try:
            await asyncio.wait_for(bot.fetch_user(bot.user.id), timeout=5)
        except (HTTPException, TimeoutError, OSError):
            return None
        return round((perf_counter() - start) * 1000)
