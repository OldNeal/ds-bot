from asyncio import Lock

from discord import ButtonStyle, Interaction, SelectOption
from discord.ui import Button, Select

from app.ds.view.base import BaseView
from app.exception.base import ALienCallbackError


def add_achievement_button(view: BaseView):
    async def open_achievements(interaction: Interaction):
        from app.service.achievement import AchievementService

        await interaction.response.defer(invisible=True)
        service = await AchievementService.from_discord(interaction.user, interaction.guild)
        await view.answer(interaction, service.collection())
        view.stop()

    button = Button(label='Достижения', emoji='🏆', row=0, custom_id='info:achievements')
    button.callback = open_achievements
    view.add_item(button)


class AchievementInteractionView(BaseView):
    def __init__(self, *args, **kwargs):
        self.lock = Lock()
        super().__init__(*args, **kwargs)
        self.timeout = 600

    async def interaction_check(self, interaction: Interaction):
        if interaction.user.id != self.ds_id:
            raise ALienCallbackError()
        return True

    async def update(self, interaction: Interaction, action):
        await interaction.response.defer(invisible=True)
        async with self.lock:
            if self.is_finished():
                await interaction.followup.send('Это меню уже обновилось.', ephemeral=True)
                return
            await super().interaction_check(interaction)
            await self.answer(interaction, action())
            self.stop()


class AchievementView(AchievementInteractionView):
    def add_items(self, entries, page, count, show_all):
        self.page = page
        self.show_all = show_all
        if entries is None:
            button = Button(label='Назад', emoji='⬅️', custom_id='achievement:back')
            button.callback = self.back
            self.add_item(button)
            return
        if entries:
            select = Select(placeholder='🏆 Выберите достижение', custom_id='achievement:select',
                            options=[SelectOption(label=entry.name[:100], emoji='🏆', value=entry.levels[0].code,
                                                  description=('Получено' if entry.has_earned_level else 'Не получено'))
                                     for entry in entries])
            select.callback = self.select
            self.add_item(select)
        self.add_button_page(self.to_page, page, count)
        toggle = Button(label='Полученные' if show_all else 'Все достижения', emoji='🏆',
                        custom_id='achievement:toggle', row=2)
        toggle.callback = self.toggle
        self.add_item(toggle)
        showcase = Button(label='Витрина', emoji='🖼️', custom_id='achievement:showcase', row=2)
        showcase.callback = self.open_showcase
        self.add_item(showcase)
        menu = Button(label='Назад', emoji='⬅️', custom_id='achievement:menu', row=3)
        menu.callback = self.open_menu
        self.add_item(menu)

    async def open_menu(self, interaction: Interaction):
        from app.service.menu import MenuService

        def menu():
            service = MenuService(
                interaction.user, interaction.guild,
                user_id=self.servise.logic.user_id, request_id=self.servise.request_id,
            )
            return service.menu()

        await self.update(interaction, menu)

    async def select(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.card(interaction.data['values'][0], self.page, self.show_all))

    async def back(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.collection(self.page, self.show_all))

    async def to_page(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.collection(self.parse_page(interaction.custom_id), self.show_all))

    async def toggle(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.collection(0, not self.show_all))

    async def open_showcase(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.showcase())


class AchievementShowcaseView(AchievementInteractionView):
    def add_items(self, codes, earned, options, page, count, maximum, selected=None):
        self.codes = tuple(codes)
        self.selected = selected
        self.page = page
        if options and (maximum is None or len(codes) < maximum):
            add = Select(
                placeholder='🏆 Добавить полученное достижение', custom_id='showcase:add', row=0,
                options=[SelectOption(label=entry.name[:100], emoji='🏆', value=entry.code) for entry in options],
            )
            add.callback = self.add
            self.add_item(add)
        if codes:
            choices = [SelectOption(
                label=f'{index + 1}. {(earned[code].name if code in earned else code)[:95]}',
                emoji='🏆', value=code, default=code == selected,
            ) for index, code in enumerate(codes)]
            select = Select(placeholder='🏆 Выберите достижение в витрине', custom_id='showcase:select',
                            row=1, options=choices)
            select.callback = self.select
            self.add_item(select)
            index = codes.index(selected) if selected in codes else None
            for label, emoji, action, disabled, style in (
                ('Выше', '⬆️', 'up', index is None or index == 0, ButtonStyle.secondary),
                ('Ниже', '⬇️', 'down', index is None or index == len(codes) - 1, ButtonStyle.secondary),
                ('Убрать', '🗑️', 'remove', index is None, ButtonStyle.danger),
            ):
                button = Button(label=label, emoji=emoji, custom_id=f'showcase:{action}',
                                row=2, disabled=disabled, style=style)
                button.callback = self.change
                self.add_item(button)
        self.add_button_page(self.to_page, page, count, row=3)
        back = Button(label='К достижениям', emoji='↩️', custom_id='showcase:back', row=4)
        back.callback = self.back
        self.add_item(back)

    async def add(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.change_showcase(
            'add', interaction.data['values'][0], self.codes, self.page))

    async def select(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.showcase(
            self.page, selected=interaction.data['values'][0]))

    async def change(self, interaction: Interaction):
        action = interaction.custom_id.split(':', 1)[1]
        await self.update(interaction, lambda: self.servise.change_showcase(
            action, self.selected, self.codes, self.page))

    async def to_page(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.showcase(
            self.parse_page(interaction.custom_id), selected=self.selected))

    async def back(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.collection())
