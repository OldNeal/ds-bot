from __future__ import annotations

from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.context import SlashContext
from app.service.chat import ChatService


class ChatCog(BaseCog):
    service_cls = ChatService

    @commands.slash_command(name='chat', description='Информация о сервере и настройки ответов бота')
    async def chat(self, ctx: SlashContext[ChatService]):
        answer = await ctx.service.menu()
        await ctx.respond(content=answer.content, embed=answer.embed, view=answer.view, ephemeral=True)

    @commands.slash_command(name='chat_id', description='Показать ID сервера и текущего канала')
    async def ids(self, ctx: SlashContext[ChatService]):
        lines = [f'Канал · `{ctx.channel.id}`']
        if ctx.guild:
            lines.insert(0, f'Сервер · `{ctx.guild.id}`')
        await ctx.respond('\n'.join(lines), ephemeral=True)
