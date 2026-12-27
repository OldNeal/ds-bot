from __future__ import annotations

from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.context import PrefixContext, SlashContext
from app.service.menu import MenuService


class MenuCog(BaseCog):
    service_cls = MenuService

    @commands.slash_command(name='wiki', description='Открыть вики по путям и Великим Древним')
    async def wiki(self, ctx: SlashContext[MenuService]):
        answer = ctx.service.wiki()
        await ctx.respond(content=answer.content, view=answer.view, ephemeral=True)

    @commands.slash_command(name='menu', description='Открыть главное меню')
    async def slash_menu(self, ctx: SlashContext[MenuService]):
        answer = ctx.service.menu()
        await ctx.respond(
            content=answer.content,
            view=answer.view,
            ephemeral=answer.ephemeral,
        )

    @commands.command(name='menu', help='Открыть главное меню')
    async def prefix_menu(self, ctx: PrefixContext[MenuService]):
        answer = ctx.service.menu(delete_on_open=True)
        await ctx.send(content=answer.content, view=answer.view)
