from __future__ import annotations

from discord import Option
from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.context import SlashContext
from app.service.account_link import AccountLinkService


class AccountLinkCog(BaseCog):
    service_cls = AccountLinkService

    async def cog_before_invoke(self, ctx: SlashContext[AccountLinkService]):
        await super().cog_before_invoke(ctx)
        await ctx.defer_answer()

    @commands.slash_command(name='link', description='Связать аккаунты Telegram и Discord')
    async def link(
        self,
        ctx: SlashContext[AccountLinkService],
        request_id=Option(str, description='ID существующей заявки на привязку', default=None),
        telegram_id=Option(str, description='ID аккаунта Telegram для новой заявки', default=None),
    ):
        answer = await ctx.service.link(request_id, telegram_id)
        await ctx.interaction.edit_original_response(
            content=answer.content, embed=answer.embed, view=answer.view,
            delete_after=answer.delete_after,
        )
