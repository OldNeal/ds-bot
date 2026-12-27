from functools import partial

from discord import Interaction, NotFound
from discord.ui import Button

from app.ds.view.base import BaseView
from app.ds.modal.promocode import PromoCodeModal
from app.service.achievement import AchievementService
from app.service.chat import ChatService
from app.service.help import HelpService
from app.service.items import ItemService
from app.service.llm_chat import LLMChatService
from app.service.news_paper import NewsPaperService
from app.service.organ import OrganService
from app.service.question import QuestionService
from app.service.shop import ShopService
from app.service.stats import StatsService
from app.service.user import UserService
from app.service.wiki import WikiService


class MenuView(BaseView):
    def add_items(self, *, delete_on_open: bool, show_chat=False):
        self.delete_on_open = delete_on_open
        sections = (
            ('profile', 'Аккаунт', '👤', 0, UserService, UserService.show_profile, ()),
            ('achievements', 'Достижения', '🏆', 0, AchievementService, AchievementService.collection, (0, True)),
            ('users', 'Пользователи', '👥', 0, UserService, UserService.show_users, ()),
            ('items', 'Предметы', '📦', 1, ItemService, ItemService.show_list, ('items',)),
            ('shop', 'Магазин', '🛒', 1, ShopService, ShopService.show, ()),
            ('stats', 'Статистика', '📊', 2, StatsService, StatsService.all, ()),
            ('help', 'Справка', '❔', 2, HelpService, HelpService.main, ()),
            ('organ', 'Организации', '🏛️', 3, OrganService, OrganService.menu, ()),
            ('newspaper', 'Газеты', '📰', 3, NewsPaperService, NewsPaperService.menu, ()),
            ('question', 'Викторина', '📯', 3, QuestionService, QuestionService.menu, ()),
            ('ai', 'Спросить ИИ', '🤖', 4, LLMChatService, LLMChatService.menu, ()),
        )
        if show_chat:
            sections += (('chat', 'Сервер', '💬', 4, ChatService, ChatService.menu, ()),)
        for action, label, emoji, row, service_cls, method, args in sections:
            button = Button(label=label, emoji=emoji, row=row, custom_id=f'menu:{action}')
            button.callback = partial(self.open_section, service_cls, method, args)
            self.add_item(button)

        promo = Button(label='Промокод', emoji='🎟️', row=1, custom_id='menu:promo')
        promo.callback = self.open_promo
        self.add_item(promo)

        wiki = Button(label='Вики', emoji='📚', row=2, custom_id='menu:wiki')
        wiki.callback = self.open_wiki
        self.add_item(wiki)

    async def open_promo(self, interaction: Interaction):
        await interaction.response.send_modal(PromoCodeModal(self.ds_id))

    async def open_wiki(self, interaction: Interaction):
        await self.open_section(self.service_cls, self.service_cls.wiki, (), interaction)

    async def open_section(self, service_cls, method, args, interaction: Interaction):
        if self.delete_on_open:
            await interaction.response.defer(
                ephemeral=self.servise.response_ephemeral(), invisible=False,
            )
        else:
            await interaction.response.defer(invisible=True)
        service = service_cls(
            interaction.user,
            interaction.guild,
            user_id=self.servise.logic.user_id,
            request_id=self.servise.request_id,
        )
        await self.answer(interaction, method(service, *args))
        if self.delete_on_open:
            try:
                await interaction.message.delete()
            except NotFound:
                pass


class WikiMenuView(MenuView):
    def add_items(self):
        self.delete_on_open = False
        for action, label, emoji, method in (
            ('paths', 'Пути', '📚', WikiService.all_paths),
            ('gas', 'Великие Древние', '📖', WikiService.all_gas),
        ):
            button = Button(label=label, emoji=emoji, row=0, custom_id=f'menu:wiki:{action}')
            button.callback = partial(self.open_section, WikiService, method, ())
            self.add_item(button)
        back = Button(label='В главное меню', emoji='↩️', row=1, custom_id='menu:wiki:back')
        back.callback = self.back
        self.add_item(back)

    async def back(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.menu())
