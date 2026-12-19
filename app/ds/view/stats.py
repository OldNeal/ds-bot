from discord import Interaction, SelectOption
from discord.ui import Button, InputText, Select

from app.ds.modal.base import BaseModal
from app.ds.text.stats import LEADERBOARD_TITLES
from app.ds.view.base import BaseView


class StatsSearchModal(BaseModal):
    update_message = True

    def __init__(self, view):
        super().__init__(title='Поиск пути', service_cls=view.service_cls, ds_id=view.ds_id)
        self.query = InputText(label='Название пути', max_length=100)
        self.add_item(self.query)

    async def submit(self, interaction, service):
        value = (self.query.value or '').strip()
        if not value:
            await self.answer(interaction, await service.all())
            return
        await self.answer(interaction, await service.paths(value, 0))


class StatsView(BaseView):
    def add_items(self, *, screen, value=None, paths=None, page=0, max_page=0):
        self.value = value
        self.search_page = page
        if screen in ('leaderboards', 'leaderboard'):
            if screen == 'leaderboards':
                select = Select(placeholder='🏆 Выберите рейтинг', custom_id='stats:leaderboard', row=0,
                                options=[SelectOption(label=title, value=kind)
                                         for kind, title in LEADERBOARD_TITLES.items()])
                select.callback = self.open_leaderboard
                self.add_item(select)
            back = Button(label='К статистике' if screen == 'leaderboards' else 'К рейтингам',
                          emoji='↩️', custom_id='stats:leaderboard_back', row=1)
            back.callback = self.all if screen == 'leaderboards' else self.leaderboards
            self.add_item(back)
            return
        if screen == 'paths' and paths:
            select = Select(placeholder='⚗️ Выберите путь', custom_id='stats:path', row=0,
                            options=[SelectOption(label=path.name[:100], emoji='⚗️', value=str(path.path_id))
                                     for path in sorted(paths, key=lambda p: p.path_id)][:25])
            select.callback = self.open_path
            self.add_item(select)
        if screen == 'paths':
            self.add_button_page(self.change_page, page, max_page, row=1)
        search = Button(label='Поиск пути' if screen == 'all' else 'Поискать ещё раз',
                        emoji='🔍', custom_id='stats:search', row=2)
        search.callback = self.search
        self.add_item(search)
        if screen == 'all':
            rankings = Button(label='Рейтинги', emoji='🏆', custom_id='stats:leaderboards', row=2)
            rankings.callback = self.leaderboards
            self.add_item(rankings)
        back = Button(label='В главное меню' if screen == 'all' else 'Назад',
                      emoji='↩️', custom_id='stats:back', row=2)
        back.callback = self.menu if screen == 'all' else self.all
        self.add_item(back)

    async def search(self, interaction: Interaction):
        await interaction.response.send_modal(StatsSearchModal(self))

    async def leaderboards(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.leaderboard())

    async def open_leaderboard(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.leaderboard(interaction.data['values'][0]))

    async def change_page(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.paths(self.value, self.parse_page(interaction.custom_id)))

    async def open_path(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.path_beyonders(
            int(interaction.data['values'][0]), self.value, self.search_page))

    async def all(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.all())

    async def menu(self, interaction: Interaction):
        await self.answer(interaction, self.servise.menu())
