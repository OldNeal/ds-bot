from __future__ import annotations

from discord import Option, SlashCommandGroup, User
from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.context import PrefixContext, SlashContext
from app.exception.base import BotError, PythonError
from app.service.beyonder import BeyonderService


def player_option():
    return Option(User, name='пользователь', description='Игрок Discord', default=None)


def discord_id_option():
    return Option(str, name='discord_id', description='Discord ID игрока', default=None)


def oldneal_id_option():
    return Option(int, name='oldneal_id', description='Внутренний ID OldNeal', default=None, min_value=1)


def path_option(*, required=False):
    return Option(str, name='путь', description='Название пути', required=required, max_length=100)


def admin_option():
    return Option(bool, name='админ', description='Включить режим администратора OldNeal', default=False)


def seq_option():
    return Option(int, name='последовательность', description='Целевая последовательность (режим администратора)', default=None, min_value=-1, max_value=9)


class BeyonderCog(BaseCog):
    service_cls = BeyonderService
    time = SlashCommandGroup('time', 'Время продвижения потустороннего')

    async def cog_before_invoke(self, ctx: SlashContext[BeyonderService] | PrefixContext[BeyonderService]):
        await super().cog_before_invoke(ctx)
        if isinstance(ctx, SlashContext):
            await ctx.defer_answer()

    async def cog_command_error(self, ctx: SlashContext[BeyonderService] | PrefixContext[BeyonderService], error):
        if isinstance(ctx, PrefixContext):
            await super().cog_command_error(ctx, error)
            return
        error = getattr(error, 'original', error)
        message = error.to_msg if isinstance(error, BotError) else PythonError.msg
        if ctx.interaction.response.is_done():
            await ctx.interaction.edit_original_response(content=message)
        else:
            await ctx.respond(message, ephemeral=True)
        if not isinstance(error, BotError):
            raise error

    async def show(self, ctx: SlashContext[BeyonderService], action, user, discord_id, oldneal_id, *args):
        user_id = await ctx.service.target(user, discord_id, oldneal_id)
        answer = await action(user_id, *args)
        await ctx.interaction.edit_original_response(
            content=answer.content,
            embed=answer.embed,
            view=answer.view,
            delete_after=answer.delete_after,
        )

    @commands.slash_command(description='Карточка потустороннего')
    async def beyonder(self, ctx: SlashContext[BeyonderService], user=player_option(), discord_id=discord_id_option(), oldneal_id=oldneal_id_option()):
        await self.show(ctx, ctx.service.info, user, discord_id, oldneal_id)

    @commands.slash_command(description='Выпить зелье')
    async def drink(
        self, ctx: SlashContext[BeyonderService], path=path_option(required=True), user=player_option(), discord_id=discord_id_option(),
        oldneal_id=oldneal_id_option(), admin=admin_option(), seq=seq_option(),
    ):
        await self.show(ctx, ctx.service.drink, user, discord_id, oldneal_id, path, admin, seq)

    @commands.slash_command(description='Поднять последовательность')
    async def upseq(
        self, ctx: SlashContext[BeyonderService], path=path_option(), user=player_option(), discord_id=discord_id_option(),
        oldneal_id=oldneal_id_option(), admin=admin_option(), seq=seq_option(),
    ):
        await self.show(ctx, ctx.service.prepare_upseq, user, discord_id, oldneal_id, path, admin, seq)

    @commands.command(name='upseq', help='Подготовить своё продвижение', ignore_extra=False)
    async def prefix_upseq(self, ctx: PrefixContext[BeyonderService]):
        user_id = await ctx.service.target(None, None, None)
        answer = await ctx.service.prepare_upseq(user_id, None, False)
        await ctx.send(
            content=answer.content, embed=answer.embed, view=answer.view,
            delete_after=answer.delete_after,
        )

    @commands.slash_command(description='Понизить последовательность')
    async def downseq(
        self, ctx: SlashContext[BeyonderService], path=path_option(), user=player_option(), discord_id=discord_id_option(),
        oldneal_id=oldneal_id_option(), admin=admin_option(), seq=seq_option(),
    ):
        await self.show(ctx, ctx.service.downseq, user, discord_id, oldneal_id, path, admin, seq)

    @commands.slash_command(description='Потерять контроль')
    async def kill(
        self, ctx: SlashContext[BeyonderService], user=player_option(), discord_id=discord_id_option(), oldneal_id=oldneal_id_option(),
        admin=admin_option(),
    ):
        await self.show(ctx, ctx.service.prepare_kill, user, discord_id, oldneal_id, admin)

    @time.command(name='info', description='Показать время продвижения')
    async def time_info(self, ctx: SlashContext[BeyonderService], user=player_option(), discord_id=discord_id_option(), oldneal_id=oldneal_id_option()):
        await self.show(ctx, ctx.service.time_info, user, discord_id, oldneal_id)

    @time.command(name='redact', description='Изменить время продвижения')
    async def time_redact(
        self, ctx: SlashContext[BeyonderService], value=Option(str, name='длительность', description='Например +2d5h или -30m', max_length=50),
        user=player_option(), discord_id=discord_id_option(), oldneal_id=oldneal_id_option(), admin=admin_option(),
    ):
        await self.show(ctx, ctx.service.time_redact, user, discord_id, oldneal_id, value, admin)

    @time.command(name='replace', description='Заменить дату продвижения')
    async def time_replace(
        self, ctx: SlashContext[BeyonderService], value=Option(str, name='дата', description='ДД.ММ.ГГГГ ЧЧ:ММ по Москве', max_length=16),
        user=player_option(), discord_id=discord_id_option(), oldneal_id=oldneal_id_option(), admin=admin_option(),
    ):
        await self.show(ctx, ctx.service.time_replace, user, discord_id, oldneal_id, value, admin)
