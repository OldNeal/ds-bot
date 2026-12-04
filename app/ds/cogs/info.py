from __future__ import annotations

from discord import Option, User
from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.context import PrefixContext, SlashContext
from app.service.info import InfoService


class InfoCog(BaseCog):
    service_cls = InfoService

    @commands.command(name='info', help='Показать свою карточку', ignore_extra=False)
    async def prefix_info(self, ctx: PrefixContext[InfoService]):
        answer = await ctx.service.info()
        await ctx.send(
            content=answer.content, embed=answer.embed, view=answer.view,
            delete_after=answer.delete_after,
        )

    @commands.slash_command(name='info', description='Получить карточку игрока')
    async def info(
        self,
        ctx: SlashContext[InfoService],
        user=Option(User, name='пользователь', description='Чью карточку показать', default=None),
    ):
        answer = await ctx.service.info(user.id if user else None)
        await ctx.respond(
            content=answer.content,
            embed=answer.embed,
            view=answer.view,
            ephemeral=answer.ephemeral,
        )
