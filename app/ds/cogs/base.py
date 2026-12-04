from __future__ import annotations

from discord import Bot, Cog, InteractionResponseType
from discord.ext import commands

from app.ds.context import PrefixContext, SlashContext
from app.service.base import BaseService
from app.exception.base import BotError, PythonError

class BaseCog(Cog):
    service_cls = BaseService

    def __init__(self, bot: Bot):
        self.bot = bot

    def new_message(self, ctx: SlashContext[BaseService] | PrefixContext[BaseService]):
        botlog = ctx.service.botlog
        if ctx.command:
            botlog.message(f'/{f'{ctx.command.full_parent_name} ' if len(ctx.command.full_parent_name) > 0 else ''}{ctx.command.name}', args=getattr(ctx, 'options', None))
        elif ctx.message:
            botlog.message(ctx.message.content)

    async def cog_before_invoke(self, ctx: SlashContext[BaseService] | PrefixContext[BaseService]):
        ctx.service = await self.service_cls.from_discord(ctx.author, ctx.guild)
        ctx.user_id = ctx.service.logic.user_id
        self.new_message(ctx)

    async def cog_command_error(self, ctx, error):
        error = getattr(error, "original", error)
        if isinstance(ctx, PrefixContext) and isinstance(error, commands.TooManyArguments):
            await ctx.send(f'❌ Используйте `{ctx.prefix}{ctx.command.qualified_name}` без аргументов')
            return
        message = error.to_msg if isinstance(error, BotError) else PythonError.msg
        if isinstance(ctx, PrefixContext):
            await ctx.send(message)
        elif ctx.interaction.response.type == InteractionResponseType.deferred_channel_message:
            await ctx.interaction.edit_original_response(content=message)
        else:
            await ctx.respond(message, ephemeral=True)
        if not isinstance(error, BotError):
            raise error

class MainCog(BaseCog):
    @commands.command()
    async def hello(self, ctx: PrefixContext[BaseService]):
        await ctx.send("Привет!")
        
    @commands.slash_command(description='Получить ваш айди и айди сервера')
    async def ids(self, ctx: SlashContext[BaseService]):
        await ctx.respond('\n'.join([
            f'Ваш айди: {ctx.service.ds_id}',
            f'Айди сервера: {ctx.service.guild_id}',
            ]))
