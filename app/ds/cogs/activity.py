from discord import Cog, Message, MessageType, Option, User
from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.service.activity import ActivityService
from config import settings


MIN_GUILD_MEMBERS = 50


class ActivityCog(BaseCog):
    service_cls = ActivityService

    @commands.slash_command(name='activity_limits', description='Показать дневной лимит активности')
    async def limits(self, ctx):
        answer = await ctx.service.limits()
        await ctx.respond(embed=answer.embed, ephemeral=answer.ephemeral)

    @commands.slash_command(name='activity_reset', description='Сбросить лимит активности игрока')
    async def reset_limit(self, ctx, member=Option(User, description='Игрок', default=None)):
        answer = await ctx.service.reset(member)
        await ctx.respond(answer.content, ephemeral=answer.ephemeral)

    @commands.slash_command(name='activity_reset_global', description='Сбросить лимиты активности всех игроков')
    async def reset_global(self, ctx, confirm=Option(bool, description='Подтвердить сброс для всех игроков')):
        answer = await ctx.service.reset(everyone=True, confirm=confirm)
        await ctx.respond(answer.content, ephemeral=answer.ephemeral)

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
