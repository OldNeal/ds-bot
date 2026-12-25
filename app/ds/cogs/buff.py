from __future__ import annotations

from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.context import SlashContext
from app.service.buff import BuffService


class BuffCog(BaseCog):
    service_cls = BuffService

    async def cog_before_invoke(self, ctx: SlashContext[BuffService]):
        await super().cog_before_invoke(ctx)
        await ctx.defer_answer()

    @commands.slash_command(name='buffs', description='Посмотреть свои эффекты')
    async def buffs(self, ctx: SlashContext[BuffService]):
        answer = await ctx.service.collection()
        await ctx.interaction.edit_original_response(
            content=answer.content, embed=answer.embed, view=answer.view, delete_after=answer.delete_after,
        )
