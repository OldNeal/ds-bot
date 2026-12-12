from __future__ import annotations

from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.context import SlashContext
from app.service.shop import ShopService


class ShopCog(BaseCog):
    service_cls = ShopService

    @commands.slash_command(name='shop', description='Открыть магазин')
    async def shop(self, ctx: SlashContext[ShopService]):
        await ctx.defer_answer()
        answer = await ctx.service.show()
        await ctx.interaction.edit_original_response(content=answer.content, embed=answer.embed, view=answer.view)
