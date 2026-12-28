from discord import Interaction, SelectOption
from discord.ui import Button, Select

from app.ds.modal.stats import StatsSearchModal
from app.ds.text.stats import LEADERBOARD_TITLES
from app.ds.view.base import BaseView


class StatsView(BaseView):
    def add_items(self, *, screen, value=None, paths=None, page=0, max_page=0, sequence=None, beyonders=None):
        self.value = value
        self.search_page = page
        if screen in ('sequences', 'sequence_beyonders'):
            self.sequence = sequence
            self.sequence_page = page
            if screen == 'sequences':
                options = [SelectOption(label='Великие Древние', value='-1')]
                options.extend(SelectOption(label=f'Последовательность {number}', value=str(number))
                               for number in range(10))
                select = Select(placeholder='🧪 Выберите последовательность', custom_id='stats:sequence',
                                row=0, options=options)
                select.callback = self.open_sequence
                self.add_item(select)
            elif beyonders:
                from app.ds.text.beyonder import BeyonderText

                options = []
                for record in beyonders:
                    user = record.purpose or record.user
                    name = BeyonderText.user_name(user)
                    beyonder = record.beyonder
                    path = (beyonder.seq_name if sequence == -1 else beyonder.path_name) if beyonder else None
                    path = (path or 'Неизвестный путь')[:45]
                    label = f'{name[:100 - len(path) - 3]} · {path}'
                    options.append(SelectOption(label=label, value=str(user.user_id)))
                select = Select(placeholder='👤 Открыть карточку потустороннего', custom_id='stats:sequence_card',
                                row=0, options=options)
                select.callback = self.open_sequence_card
                self.add_item(select)
            if screen == 'sequence_beyonders':
                self.add_button_page(self.sequence_change_page, page, max_page, row=1)
            back = Button(label='К статистике' if screen == 'sequences' else 'К выбору последовательности',
                          emoji='↩️', custom_id='stats:sequence_back', row=2)
            back.callback = self.all if screen == 'sequences' else self.sequences
            self.add_item(back)
            return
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
        search = Button(label='Статистика путей' if screen == 'all' else 'Поискать ещё раз',
                        emoji='🔍', custom_id='stats:search', row=2)
        search.callback = self.search
        self.add_item(search)
        if screen == 'all':
            sequences = Button(label='Последовательности', emoji='🧪', custom_id='stats:sequences', row=2)
            sequences.callback = self.sequences
            self.add_item(sequences)
            rankings = Button(label='Рейтинги', emoji='🏆', custom_id='stats:leaderboards', row=2)
            rankings.callback = self.leaderboards
            self.add_item(rankings)
        back = Button(label='В главное меню' if screen == 'all' else 'Назад',
                      emoji='↩️', custom_id='stats:back', row=2)
        back.callback = self.menu if screen == 'all' else self.all
        self.add_item(back)

    async def sequences(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.sequences())

    async def open_sequence(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.sequence_beyonders(int(interaction.data['values'][0])))

    async def sequence_change_page(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.sequence_beyonders(
            self.sequence, self.parse_page(interaction.custom_id)))

    async def open_sequence_card(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.beyonder_card(
            int(interaction.data['values'][0]), self.sequence, self.sequence_page))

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
