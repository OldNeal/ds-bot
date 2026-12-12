from __future__ import annotations

from discord import Option
from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.context import SlashContext
from app.service.promocode import PromoCodeService


class PromoCodeCog(BaseCog):
    service_cls = PromoCodeService

    @commands.slash_command(name='promo', description='Активировать промокод')
    async def promo(self, ctx: SlashContext[PromoCodeService], code: str = Option(description='Промокод')):
        answer = await ctx.service.activate(code)
        await ctx.respond(
            content=answer.content,
            embed=answer.embed,
            view=answer.view,
            delete_after=answer.delete_after,
            ephemeral=answer.ephemeral,
        )
