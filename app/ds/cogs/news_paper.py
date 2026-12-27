from __future__ import annotations

from discord.ext import commands
from discord import Option, User
from app.ds.news_paper_notify import notification_chunks
from app.exception.beyonder import BeyonderDiscordUserNotFoundError
from app.ds.chat_ttl import public_answer_ttl
from app.ds.cogs.base import BaseCog
from app.ds.context import SlashContext
from app.service.news_paper import NewsPaperService


class NewsPaperCog(BaseCog):
    service_cls = NewsPaperService

    @commands.slash_command(name='newspaper', description='Открыть меню газет')
    async def newspaper(self, ctx: SlashContext[NewsPaperService]):
        answer = await ctx.service.menu()
        await ctx.respond(content=answer.content, embed=answer.embed, view=answer.view, ephemeral=answer.ephemeral)

    @commands.slash_command(name='newspaper_search', description='Найти газету')
    async def newspaper_search(self, ctx: SlashContext[NewsPaperService], name: str = Option(description='Название газеты', max_length=100)):
        await ctx.defer_answer()
        answer = await ctx.service.search(name)
        await ctx.interaction.edit_original_response(content=answer.content, embed=answer.embed, view=answer.view)

    async def send_answer(self, ctx, answer):
        await ctx.interaction.edit_original_response(content=answer.content, embed=answer.embed, view=answer.view)

    @commands.slash_command(name='sub', description='Подписаться на газету')
    async def sub(self, ctx: SlashContext[NewsPaperService], paper_id: int = Option(int, description='ID газеты', min_value=1)):
        await ctx.defer_answer()
        await self.send_answer(ctx, await ctx.service.subscribe(paper_id))

    @commands.slash_command(name='unsub', description='Отписаться от газеты')
    async def unsub(self, ctx: SlashContext[NewsPaperService], paper_id: int = Option(int, description='ID газеты', min_value=1)):
        await ctx.defer_answer()
        await self.send_answer(ctx, await ctx.service.unsubscribe(paper_id))

    async def target_id(self, ctx, user):
        if user.id == ctx.author.id and ctx.service.logic.user_id is not None:
            return ctx.service.logic.user_id
        target = await ctx.service.logic.store.user.get_user_id_by_ds_id(user.id)
        if target is None: raise BeyonderDiscordUserNotFoundError()
        return target

    @commands.slash_command(name='make', description='Назначить редактора газеты')
    async def make(self, ctx: SlashContext[NewsPaperService], paper_id: int = Option(int, description='ID газеты', min_value=1), user=Option(User, description='Редактор')):
        await ctx.defer_answer()
        target = await self.target_id(ctx, user)
        await self.send_answer(ctx, await ctx.service.make_editor(paper_id, target))

    @commands.slash_command(name='fire', description='Снять редактора газеты')
    async def fire(self, ctx: SlashContext[NewsPaperService], paper_id: int = Option(int, description='ID газеты', min_value=1), user=Option(User, description='Редактор')):
        await ctx.defer_answer()
        target = await self.target_id(ctx, user)
        await self.send_answer(ctx, await ctx.service.fire_editor(paper_id, target))

    @commands.slash_command(name='notify', description='Выпустить новость для читателей газеты')
    async def notify(self, ctx: SlashContext[NewsPaperService], paper_id: int = Option(int, description='ID газеты', min_value=1), message: str = Option(description='Текст новости', max_length=1000)):
        await ctx.defer(ephemeral=False)
        mentions = await ctx.service.notify(paper_id)
        chunks = notification_chunks(message, mentions)
        ttl = await public_answer_ttl(ctx.guild.id if ctx.guild else None)
        text, allowed = chunks[0]
        await ctx.interaction.edit_original_response(content=text, allowed_mentions=allowed, delete_after=ttl)
        for text, allowed in chunks[1:]:
            await ctx.interaction.followup.send(text, allowed_mentions=allowed, delete_after=ttl)
