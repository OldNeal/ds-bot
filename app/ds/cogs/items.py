from __future__ import annotations

from discord import AllowedMentions, Option, SlashCommandGroup, User
from discord.ext import commands

from app.ds.cogs.base import BaseCog
from app.ds.context import SlashContext
from app.exception.base import BotError
from app.service.items import ItemService
from app.validate.item_quantity import MAX_ITEM_VALUE


class ItemCog(BaseCog):
    service_cls = ItemService
    item = SlashCommandGroup('item', 'Управление предметами игрока')

    async def cog_before_invoke(self, ctx):
        await super().cog_before_invoke(ctx)
        await ctx.defer_answer()

    async def respond(self, ctx, action):
        try:
            answer = await action()
        except BotError as error:
            await ctx.interaction.edit_original_response(content=error.to_msg)
            return
        await ctx.interaction.edit_original_response(
            content=answer.content, embed=answer.embed, view=answer.view,
            allowed_mentions=AllowedMentions.none(),
        )

    @commands.slash_command(description='Посмотреть свой инвентарь')
    async def inventory(self, ctx: SlashContext[ItemService]):
        await self.respond(ctx, lambda: ctx.service.show_list('inventory'))

    @commands.slash_command(description='Посмотреть каталог предметов')
    async def items(self, ctx: SlashContext[ItemService]):
        await self.respond(ctx, lambda: ctx.service.show_list('items'))

    @commands.slash_command(description='Передать предмет другому игроку')
    async def transfer(self, ctx: SlashContext[ItemService]):
        await self.respond(ctx, lambda: ctx.service.show_list('inventory', transfer=True))

    @commands.slash_command(description='Действия, способности и использование предметов')
    async def use(self, ctx: SlashContext[ItemService]):
        await self.respond(ctx, lambda: ctx.service.action_catalog())

    async def manage(self, ctx, action, item_id, quantity, user, discord_id, oldneal_id):
        async def prepare():
            service = ctx.service
            await service.check_action(action)
            recipient = await service.recipient_id(user, discord_id, oldneal_id)
            return await service.start_action(action, item_id, 'items',
                                      quantity=quantity, recipient=recipient or service.actor_id())

        await self.respond(ctx, prepare)

    @item.command(description='Выдать предмет игроку')
    async def give(
        self, ctx: SlashContext[ItemService],
        item_id=Option(int, 'ID предмета', min_value=1, max_value=MAX_ITEM_VALUE),
        quantity=Option(int, 'Количество', min_value=1, max_value=MAX_ITEM_VALUE, required=False, default=1),
        user=Option(User, 'Пользователь Discord', required=False),
        discord_id=Option(str, 'ID пользователя Discord', required=False),
        oldneal_id=Option(str, 'ID аккаунта OldNeal', required=False),
    ):
        await self.manage(ctx, 'give', item_id, quantity, user, discord_id, oldneal_id)

    @item.command(description='Изъять предмет у игрока')
    async def take(
        self, ctx: SlashContext[ItemService],
        item_id=Option(int, 'ID предмета', min_value=1, max_value=MAX_ITEM_VALUE),
        quantity=Option(int, 'Количество', min_value=1, max_value=MAX_ITEM_VALUE, required=False, default=1),
        user=Option(User, 'Пользователь Discord', required=False),
        discord_id=Option(str, 'ID пользователя Discord', required=False),
        oldneal_id=Option(str, 'ID аккаунта OldNeal', required=False),
    ):
        await self.manage(ctx, 'take', item_id, quantity, user, discord_id, oldneal_id)
