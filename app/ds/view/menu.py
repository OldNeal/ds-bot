from functools import partial

from discord import Interaction, NotFound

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
            ('items', 'Предметы', '📦', 0, ItemService, ItemService.show_list, ('items',)),
            ('shop', 'Магазин', '🛒', 1, ShopService, ShopService.show, ()),
            ('organ', 'Организации', '🏛️', 1, OrganService, OrganService.menu, ()),
            ('newspaper', 'Газеты', '📰', 2, NewsPaperService, NewsPaperService.menu, ()),
            ('question', 'Викторина', '📯', 2, QuestionService, QuestionService.menu, ()),
            ('users', 'Пользователи', '👥', 3, UserService, UserService.show_users, ()),
            ('stats', 'Статистика', '📊', 3, StatsService, StatsService.all, ()),
            ('ai', 'Спросить ИИ', '🤖', 4, LLMChatService, LLMChatService.menu, ()),
            ('help', 'Справка', '❔', 4, HelpService, HelpService.main, ()),
        )
        if show_chat:
            sections += (('chat', 'Сервер', '💬', 4, ChatService, ChatService.menu, ()),)
        for action, label, emoji, row, service_cls, method, args in sections:
            callback = partial(self.open_section, service_cls, method, args)
            self.add_control(f'menu:{action}', label, callback, emoji=emoji, row=row)
        self.add_control('menu:promo', 'Промокод', self.open_promo, emoji='🎟️', row=1)
        self.add_control('menu:wiki', 'Вики', self.open_wiki, emoji='📚', row=2)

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
            callback = partial(self.open_section, WikiService, method, ())
            self.add_control(f'menu:wiki:{action}', label, callback, emoji=emoji)
        self.add_control('menu:wiki:back', 'В главное меню', self.back, emoji='↩️', row=1)

    async def back(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.menu())
