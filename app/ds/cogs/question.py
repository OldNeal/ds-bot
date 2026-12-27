from __future__ import annotations

from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.context import SlashContext
from app.service.question import QuestionService


class QuestionCog(BaseCog):
    service_cls = QuestionService

    @commands.slash_command(name='question', description='Открыть меню вопросов викторины')
    async def question(self, ctx: SlashContext[QuestionService]):
        await self.show_menu(ctx)

    @commands.slash_command(name='quiz', description='Викторина, статистика и лимиты ответов')
    async def quiz(self, ctx: SlashContext[QuestionService]):
        await self.show_menu(ctx)

    async def show_menu(self, ctx):
        answer = ctx.service.menu()
        await ctx.respond(content=answer.content, view=answer.view, ephemeral=True)
