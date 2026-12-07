from discord import Cog, Message, MessageType

from app.ds.cogs.base import BaseCog
from app.service.activity import ActivityService
from config import settings


MIN_GUILD_MEMBERS = 50


class ActivityCog(BaseCog):
    service_cls = ActivityService

    @Cog.listener()
    async def on_message(self, message: Message) -> None:
        guild = message.guild
        if guild is None:
            return
        if guild.id != settings.test_server_id and (guild.member_count or 0) < MIN_GUILD_MEMBERS:
            return
        if message.author.bot or message.webhook_id is not None or message.snapshots:
            return
        if message.type not in {MessageType.default, MessageType.reply}:
            return
        if not message.content or message.content.startswith('/'):
            return
        ctx = await self.bot.get_context(message)
        if ctx.prefix is not None:
            return

        service = self.service_cls(message.author, guild, request_id=str(message.id))
        await service.record_message(message.content)
