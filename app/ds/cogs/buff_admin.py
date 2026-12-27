from discord import Option, OptionChoice, SlashCommandGroup

from app.ds.cogs.base import BaseCog
from app.service.buff_admin import BuffAdminService


class BuffAdminCog(BaseCog):
    service_cls = BuffAdminService
    buff = SlashCommandGroup('buff', 'Управление эффектами')

    async def send(self, ctx, result):
        answer = await result
        await ctx.respond(content=answer.content, embed=answer.embed, view=answer.view, ephemeral=True)

    @buff.command(name='catalog', description='Каталог эффектов')
    async def catalog(self, ctx):
        await self.send(ctx, ctx.service.catalog())

    @buff.command(name='list', description='Список выдач эффектов')
    async def listing(self, ctx, page=Option(int, description='Страница', default=1, min_value=1)):
        await self.send(ctx, ctx.service.grants(page - 1))

    @buff.command(name='player', description='Эффекты игрока')
    async def player(self, ctx, user_id=Option(int, description='OldNeal ID', min_value=1), page=Option(int, description='Страница', default=1, min_value=1)):
        await self.send(ctx, ctx.service.player(user_id, page - 1))

    @buff.command(name='grant', description='Выдать эффект')
    async def grant(self, ctx, definition=Option(str, description='Код эффекта', max_length=100),
                    scope=Option(str, description='Область', choices=[
                        OptionChoice('Личный', 'personal'),
                        OptionChoice('Организация', 'organization'),
                        OptionChoice('Чат', 'chat'),
                        OptionChoice('Сервер', 'server'),
                        OptionChoice('Все игроки', 'global'),
                    ]),
                    target_id=Option(int, description='Внутренний ID получателя', default=None, min_value=1),
                    magnitude=Option(float, description='Величина', default=None),
                    duration=Option(int, description='Срок в секундах', default=None, min_value=1),
                    uses=Option(int, description='Число применений', default=None, min_value=1)):
        await self.send(ctx, ctx.service.prepare_grant(definition, scope, target_id, magnitude, duration, uses))

    @buff.command(name='revoke', description='Снять эффект')
    async def revoke(self, ctx, grant_id=Option(int, description='ID выдачи', min_value=1)):
        await self.send(ctx, ctx.service.prepare_revoke(grant_id))
