from uuid import uuid4

from discord import ButtonStyle, Interaction, SelectOption
from discord.ui import Select

from app.ds.modal.action_use import ActionPointsModal
from app.ds.view.base import BaseView
from app.exception.base import CoreError


class ActionCatalogView(BaseView):
    def add_items(self, actions, page, pages):
        self.timeout = 300
        self.actions = actions
        self.catalog_page = page
        if actions:
            select = Select(placeholder='✨ Выберите действие', custom_id='action:select', row=0, options=[
                SelectOption(label=a.name[:100] or 'Действие', value=str(i),
                             description=('Доступно' if a.available else (a.reason or 'Недоступно'))[:100])
                for i, a in enumerate(actions)
            ])
            select.callback = self.select_action
            self.add_item(select)
        self.add_button_page(self.change_page, page, pages, row=1)
        self.add_control('action:items', 'Предметы', self.items, emoji='📦', row=2)

    async def select_action(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        action = self.actions[int(interaction.data['values'][0])]
        await self.answer(interaction, self.servise.prepare_catalog_action(action.code, self.catalog_page))

    async def change_page(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.action_catalog(self.parse_page(interaction.custom_id)))

    async def items(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.use_selection())


class ActionConfirmView(BaseView):
    def add_items(self, action, page, actor_id):
        self.timeout = 300
        self.action, self.catalog_page, self.actor_id = action, page, actor_id
        self.request_id = uuid4().hex
        self.closed = False
        if action.min_points is not None:
            self.add_control('action:points', 'Ввести очки', self.confirm, emoji='✏️', style=ButtonStyle.primary)
        else:
            self.add_control('action:confirm', 'Подтвердить', self.confirm, emoji='✅', style=ButtonStyle.success)
        self.add_control('action:back', 'Назад', self.back, emoji='↩️')

    def claim(self):
        if self.closed:
            raise CoreError('Действие уже выполняется или завершено. Откройте /use заново.')
        self.closed = True

    async def confirm(self, interaction: Interaction):
        if self.closed:
            raise CoreError('Действие уже выполняется или завершено. Откройте /use заново.')
        if self.action.min_points is not None:
            await interaction.response.send_modal(ActionPointsModal(self))
            return
        self.claim()
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.confirm_catalog_action(
            self.action, self.catalog_page, self.actor_id, None, self.request_id))

    async def back(self, interaction: Interaction):
        self.claim()
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.action_catalog(self.catalog_page))
