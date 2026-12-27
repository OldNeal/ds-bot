from discord import Option
from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.modal.promocode_admin import PromoCreateModal
from app.service.promocode_admin import PromoCodeAdminService


class PromoCodeAdminCog(BaseCog):
    service_cls = PromoCodeAdminService

    @commands.slash_command(name='promo_list', description='Список промокодов')
    async def promo_list(self, ctx, page=Option(int, description='Страница', default=1, min_value=1)):
        answer = await ctx.service.listing(page - 1)
        await ctx.respond(content=answer.content, embed=answer.embed, view=answer.view, ephemeral=True)

    @commands.slash_command(name='promo_create', description='Создать промокод')
    async def promo_create(self, ctx):
        ctx.service.guard(admin=True)
        await ctx.interaction.response.send_modal(PromoCreateModal(ctx.author.id))
