from __future__ import annotations

from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.context import PrefixContext, SlashContext
from app.service.ping import PingService


class PingCog(BaseCog):
    service_cls = PingService

    @commands.slash_command(name='ping', description='Проверить задержку Discord и Core')
    async def ping(self, ctx: SlashContext[PingService]):
        await ctx.defer(ephemeral=True)
        answer = await ctx.service.show(self.bot)
        await ctx.respond(content=answer.content)

    @commands.command(name='ping', help='Проверить задержку Discord и Core', ignore_extra=False)
    async def prefix_ping(self, ctx: PrefixContext[PingService]):
        answer = await ctx.service.show(self.bot)
        await ctx.send(answer.content)
