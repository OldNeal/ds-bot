from __future__ import annotations

from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.context import SlashContext
from app.service.achievement import AchievementService


class AchievementCog(BaseCog):
    service_cls = AchievementService

    async def cog_before_invoke(self, ctx: SlashContext[AchievementService]):
        await super().cog_before_invoke(ctx)
        await ctx.defer_answer()

    @commands.slash_command(name='achievements', description='Посмотреть свои достижения')
    async def achievements(self, ctx: SlashContext[AchievementService]):
        answer = await ctx.service.collection()
        await ctx.interaction.edit_original_response(
            content=answer.content, embed=answer.embed, view=answer.view, delete_after=answer.delete_after,
        )
