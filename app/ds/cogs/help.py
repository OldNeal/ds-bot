from __future__ import annotations

from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.context import SlashContext
from app.service.help import HelpService


class HelpCog(BaseCog):
    service_cls = HelpService

    async def cog_before_invoke(self, ctx: SlashContext[HelpService]):
        await super().cog_before_invoke(ctx)
        await ctx.defer_answer()

    @commands.slash_command(name='help', description='Открыть меню справки')
    async def slash_help(self, ctx: SlashContext[HelpService]):
        answer = ctx.service.main()
        await ctx.interaction.edit_original_response(content=answer.content, view=answer.view)
