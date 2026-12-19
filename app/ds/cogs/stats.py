from __future__ import annotations

from discord import Option
from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.context import SlashContext
from app.service.stats import StatsService


class StatsCog(BaseCog):
    service_cls = StatsService

    @commands.slash_command(name='stats', description='Показать статистику, рейтинги или найти путь')
    async def stats(self, ctx: SlashContext[StatsService],
                    value=Option(str, name='поиск', description='Название пути', default=None, max_length=100)):
        await ctx.defer_answer()
        answer = await ctx.service.all(value)
        await ctx.interaction.edit_original_response(content=answer.content, embed=answer.embed, view=answer.view)
