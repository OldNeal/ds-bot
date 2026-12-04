from __future__ import annotations

from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.context import SlashContext
from app.service.feature import FeatureService


class FeatureCog(BaseCog):
    service_cls = FeatureService

    @commands.slash_command(name='feature', description='Показать данные')
    async def show(self, ctx: SlashContext[FeatureService]):
        answer = await ctx.service.show()
        await ctx.respond(
            content=answer.content,
            embed=answer.embed,
            view=answer.view,
            delete_after=answer.delete_after,
            ephemeral=answer.ephemeral,
        )
