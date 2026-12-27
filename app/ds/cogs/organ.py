from __future__ import annotations

from discord import Option, SlashCommandGroup, User

from app.ds.cogs.base import BaseCog
from app.ds.context import SlashContext
from app.exception.base import CoreError
from app.service.organ import OrganService


def player():
    return Option(User, name='пользователь', description='Пользователь Discord', default=None)


def oldneal_id():
    return Option(int, name='oldneal_id', description='ID пользователя OldNeal', min_value=1, default=None)


def organ_id(*, required=False):
    return Option(int, name='организация', description='ID организации', min_value=1, required=required)


def rank_option():
    return Option(int, name='ранг', description='Новый ранг', min_value=0, default=None)


class OrganCog(BaseCog):
    service_cls = OrganService
    organ = SlashCommandGroup('organ', 'Организации')

    async def cog_before_invoke(self, ctx: SlashContext[OrganService]):
        await super().cog_before_invoke(ctx)
        await ctx.defer_answer()

    async def answer(self, ctx: SlashContext[OrganService], result):
        answer = await result
        await ctx.interaction.edit_original_response(content=answer.content, embed=answer.embed,
                                                     view=answer.view, delete_after=answer.delete_after)

    async def target(self, ctx: SlashContext[OrganService], user, user_id, *, required=False):
        if required and user is None and user_id is None:
            raise CoreError('Укажите пользователя Discord или OldNeal ID')
        if user is not None and user_id is not None:
            raise CoreError('Укажите пользователя Discord или OldNeal ID, но не оба')
        return await ctx.service.logic.resolve_target(user.id if user else None, user_id)

    async def own_id(self, ctx: SlashContext[OrganService]):
        return (await ctx.service.logic.info()).organ.id

    @organ.command(name='menu', description='Меню организаций')
    async def menu(self, ctx: SlashContext[OrganService]):
        await self.answer(ctx, ctx.service.menu())

    @organ.command(name='my', description='Моя организация')
    async def my(self, ctx: SlashContext[OrganService]):
        await self.answer(ctx, ctx.service.my_organ())

    @organ.command(name='info', description='Карточка организации')
    async def info(self, ctx: SlashContext[OrganService], id=organ_id()):
        await self.answer(ctx, ctx.service.info(id))

    @organ.command(name='member', description='Карточка участника')
    async def member(self, ctx: SlashContext[OrganService], user=player(), user_id=oldneal_id()):
        target = await self.target(ctx, user, user_id)
        await self.answer(ctx, ctx.service.member(target))

    @organ.command(name='list', description='Список организаций')
    async def list(self, ctx: SlashContext[OrganService]):
        await self.answer(ctx, ctx.service.list())

    @organ.command(name='search', description='Поиск организаций')
    async def search(self, ctx: SlashContext[OrganService], value=Option(str, name='запрос', description='Название организации', max_length=100)):
        await self.answer(ctx, ctx.service.search(value))

    @organ.command(name='top', description='Топ по количеству участников')
    async def top(self, ctx: SlashContext[OrganService]):
        await self.answer(ctx, ctx.service.top())

    @organ.command(name='top_days', description='Топ по возрасту организации')
    async def top_days(self, ctx: SlashContext[OrganService]):
        await self.answer(ctx, ctx.service.top_days())

    @organ.command(name='members', description='Участники организации')
    async def members(self, ctx: SlashContext[OrganService], id=organ_id()):
        await self.answer(ctx, ctx.service.info_members(id))

    @organ.command(name='description', description='Описание организации')
    async def description(self, ctx: SlashContext[OrganService], id=organ_id()):
        await self.answer(ctx, ctx.service.info_description(id))

    @organ.command(name='create', description='Создать организацию')
    async def create(self, ctx: SlashContext[OrganService], name=Option(str, name='название', description='Название организации', max_length=100)):
        await self.answer(ctx, ctx.service.create(name))

    @organ.command(name='login', description='Вступить в организацию')
    async def login(self, ctx: SlashContext[OrganService], id=organ_id(required=True)):
        await self.answer(ctx, ctx.service.login(id))

    @organ.command(name='exit', description='Выйти из организации')
    async def exit(self, ctx: SlashContext[OrganService]):
        await self.answer(ctx, ctx.service.confirm('exit', await self.own_id(ctx)))

    @organ.command(name='delete', description='Удалить организацию')
    async def delete(self, ctx: SlashContext[OrganService], id=organ_id(required=True)):
        await self.answer(ctx, ctx.service.confirm('delete', id))

    @organ.command(name='capture', description='Захватить власть в организации')
    async def capture(self, ctx: SlashContext[OrganService]):
        await self.answer(ctx, ctx.service.perform('capture', await self.own_id(ctx)))

    @organ.command(name='uprank', description='Повысить участника')
    async def uprank(self, ctx: SlashContext[OrganService], user=player(), user_id=oldneal_id(), rank=rank_option()):
        target = await self.target(ctx, user, user_id, required=True)
        await self.answer(ctx, ctx.service.perform('uprank', await self.own_id(ctx), target, rank))

    @organ.command(name='downrank', description='Понизить участника')
    async def downrank(self, ctx: SlashContext[OrganService], user=player(), user_id=oldneal_id(), rank=rank_option()):
        target = await self.target(ctx, user, user_id, required=True)
        await self.answer(ctx, ctx.service.perform('downrank', await self.own_id(ctx), target, rank))

    @organ.command(name='kick', description='Исключить участника')
    async def kick(self, ctx: SlashContext[OrganService], user=player(), user_id=oldneal_id()):
        target = await self.target(ctx, user, user_id, required=True)
        await self.answer(ctx, ctx.service.confirm('kick', await self.own_id(ctx), target))

    @organ.command(name='title', description='Изменить титул участника')
    async def title(self, ctx: SlashContext[OrganService], value=Option(str, name='титул', description='Новый титул', max_length=100), user=player(), user_id=oldneal_id()):
        target = await self.target(ctx, user, user_id)
        await self.answer(ctx, ctx.service.titul_redact(target, await self.own_id(ctx), value))

    @organ.command(name='title_delete', description='Удалить титул участника')
    async def title_delete(self, ctx: SlashContext[OrganService], user=player(), user_id=oldneal_id()):
        target = await self.target(ctx, user, user_id)
        await self.answer(ctx, ctx.service.perform('titul_delete', await self.own_id(ctx), target))

    @organ.command(name='give', description='Передать организацию')
    async def give(self, ctx: SlashContext[OrganService], user=player(), user_id=oldneal_id()):
        target = await self.target(ctx, user, user_id, required=True)
        await self.answer(ctx, ctx.service.confirm('give', await self.own_id(ctx), target))

    @organ.command(name='settings', description='Настройки организации')
    async def settings(self, ctx: SlashContext[OrganService]):
        from app.service.settings import SettingsService
        service = SettingsService(ctx.author, ctx.guild, user_id=ctx.service.logic.user_id,
                                  request_id=ctx.service.request_id)
        await self.answer(ctx, service.show('organ', await self.own_id(ctx)))

    @organ.command(name='chronicle', description='Летопись организации')
    async def chronicle(self, ctx: SlashContext[OrganService]):
        await self.answer(ctx, ctx.service.chronicle(await self.own_id(ctx)))
