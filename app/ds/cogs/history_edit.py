from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.modal.history_edit import HistoryEditModal
from app.service.history_edit import HistoryEditService


class HistoryEditCog(BaseCog):
    service_cls = HistoryEditService

    @commands.slash_command(name='history_add', description='Добавить запись истории продвижения')
    async def history_add(self, ctx):
        ctx.service.guard()
        await ctx.interaction.response.send_modal(HistoryEditModal(ctx.author.id))
