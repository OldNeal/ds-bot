from __future__ import annotations

from discord import Attachment, Option, User, option
from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.context import SlashContext
from app.exception.base import BotError, PythonError
from app.service.user import UserService


class UserCog(BaseCog):
    service_cls = UserService

    async def cog_before_invoke(self, ctx):
        await super().cog_before_invoke(ctx)
        await ctx.defer_answer()

    async def cog_command_error(self, ctx, error):
        error = getattr(error, 'original', error)
        if not ctx.interaction.response.is_done():
            await super().cog_command_error(ctx, error)
            return
        await ctx.interaction.edit_original_response(
            content=error.to_msg if isinstance(error, BotError) else PythonError.msg,
        )
        if not isinstance(error, BotError):
            raise error

    @commands.slash_command(name='update', description='Обновить данные Discord в аккаунте OldNeal')
    async def update(self, ctx: SlashContext[UserService]):
        await ctx.service.refresh_account()
        await ctx.interaction.edit_original_response(content='✅ Данные аккаунта обновлены.')

    @commands.slash_command(name='deleteuser', description='Открыть подтверждение удаления своего аккаунта')
    async def delete_user(self, ctx: SlashContext[UserService]):
        account = await ctx.service.profile()
        answer = await ctx.service.confirm_delete(account.user_id, 'discord', None)
        await ctx.interaction.edit_original_response(content=answer.content, embed=answer.embed, view=answer.view)

    @commands.slash_command(description='Показать аккаунт OldNeal')
    async def user(
        self,
        ctx: SlashContext[UserService],
        user=Option(User, name='пользователь', description='Чей аккаунт показать', default=None),
        discord_id=Option(str, description='ID пользователя Discord', default=None),
    ):
        answer = await ctx.service.show_profile(user, discord_id)
        await ctx.interaction.edit_original_response(embed=answer.embed, view=answer.view)

    @commands.slash_command(description='Список и поиск пользователей OldNeal')
    async def users(self, ctx: SlashContext[UserService]):
        answer = await ctx.service.show_users()
        await ctx.interaction.edit_original_response(embed=answer.embed, view=answer.view)

    @commands.slash_command(description='Настройки аккаунта OldNeal')
    @option('файл', Attachment, parameter_name='attachment', description='Импорт настроек из JSON')
    async def settings(self, ctx: SlashContext[UserService], attachment: Attachment | None = None):
        answer = await ctx.service.settings_menu(attachment)
        answer.view.menu_interaction = ctx.interaction
        await ctx.interaction.edit_original_response(content=answer.content, embed=answer.embed, view=answer.view)
