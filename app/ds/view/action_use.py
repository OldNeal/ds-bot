from uuid import uuid4

from discord import ButtonStyle, Interaction, SelectOption
from discord.ui import Button, InputText, Select

from app.ds.modal.base import BaseModal
from app.ds.view.base import BaseView
from app.exception.base import CoreError


class ActionCatalogView(BaseView):
    def add_items(self, actions, page, pages):
        self.timeout = 300
        self.actions = actions
        self.catalog_page = page
        if actions:
            select = Select(placeholder='Выберите действие', row=0, options=[
                SelectOption(label=a.name[:100] or 'Действие', value=str(i),
                             description=('Доступно' if a.available else (a.reason or 'Недоступно'))[:100])
                for i, a in enumerate(actions)
            ])
            select.callback = self.select_action
            self.add_item(select)
        self.add_button_page(self.change_page, page, pages, row=1)
        items = Button(label='Предметы', emoji='🎒', row=2)
        items.callback = self.items
        self.add_item(items)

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
        button = Button(label='Ввести очки' if action.min_points is not None else 'Подтвердить',
                        style=ButtonStyle.primary, row=0)
        button.callback = self.confirm
        self.add_item(button)
        back = Button(label='Назад', row=0)
        back.callback = self.back
        self.add_item(back)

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


class ActionPointsModal(BaseModal):
    update_message = True

    def __init__(self, view):
        super().__init__(title='Количество очков', service_cls=view.service_cls, ds_id=view.ds_id)
        self.view = view
        self.value = InputText(label='Количество очков', max_length=10)
        self.add_item(self.value)

    async def submit(self, interaction, service):
        raw = (self.value.value or '').strip()
        if not raw.isascii() or not raw.isdecimal():
            raise CoreError('Введите целое неотрицательное число.')
        points = int(raw)
        if points < self.view.action.min_points or points > 2**31 - 1:
            raise CoreError(f'Введите число от {self.view.action.min_points} до {2**31 - 1}.')
        self.view.claim()
        await self.answer(interaction, await service.confirm_catalog_action(
            self.view.action, self.view.catalog_page, self.view.actor_id, points, self.view.request_id))
