import asyncio

from discord import Bot, Guild, Member, User

from app.ds.text.ping import PingText
from app.logic.ping import PingLogic
from app.service.main import BotService
from app.validate.ds import Answer


class PingService(BotService):
    logic_class: type[PingLogic] = PingLogic
    logic: PingLogic
    text: type[PingText] = PingText

    @classmethod
    async def from_discord(cls, user: Member | User, guild: Guild | None):
        # A diagnostic command must also work when Core is offline.
        return cls(user, guild)

    async def show(self, bot: Bot) -> Answer:
        core, discord = await asyncio.gather(self.logic.core_ping(), self.logic.discord_ping(bot))
        return Answer(content=self.text.render(core, discord), ephemeral=True)
