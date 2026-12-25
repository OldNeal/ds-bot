from discord import ButtonStyle, InputTextStyle, Interaction, SelectOption
from discord.ui import Button, InputText, Select, UserSelect
from functools import partial

from app.ds.modal.base import BaseModal
from app.ds.view.base import BaseView
from app.exception.base import CoreError
from app.validate.item_action import action_token

USE_BUTTON_EMOJI = {'back': '↩️', 'input': '✏️', 'skip': '⏭️', 'confirm': '✅', 'cancel': '❌'}


class ItemUseView(BaseView):
    def __init__(self, service_cls, ds_id, **kwargs):
        super().__init__(service_cls, ds_id, **kwargs)
        self.timeout = 300

    def button(self, label, name, callback, *, row=2, style=ButtonStyle.secondary):
        button = Button(label=label, emoji=USE_BUTTON_EMOJI.get(name),
                        custom_id=f'item_use:{name}', row=row, style=style)
        button.callback = callback
        self.add_item(button)


class ItemUseSelectionView(ItemUseView):
    def add_items(self, items, page, pages):
        if items:
            select = Select(placeholder='📦 Выберите предмет', custom_id='item_use:item', row=0,
                            options=[SelectOption(label=item.name[:100] or 'Предмет', value=str(item.item_id),
                                                  emoji=item.emodzi or '📦')
                                     for item in items])
            select.callback = self.select
            self.add_item(select)
        self.add_button_page(self.change_page, page, pages)
        self.page = page
        self.button('К действиям', 'back', self.back)
        self.button('К инвентарю', 'inventory', self.inventory)

    async def select(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.start_item_use(int(interaction.data['values'][0]), self.page))

    async def change_page(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.use_selection(self.parse_page(interaction.custom_id)))

    async def back(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.action_catalog())

    async def inventory(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.show_list('inventory', self.page))


class ItemUseActionsView(ItemUseView):
    def add_items(self, item_id, page, actions, action_page, parent_token=None):
        self.parent_token = parent_token
        self.item_id = item_id
        self.page = page
        options = list(actions.items())
        pages = max(1, (len(options) + 14) // 15)
        action_page = max(0, min(action_page, pages - 1))
        for index, (tag, action) in enumerate(options[action_page * 15:(action_page + 1) * 15]):
            token = action_token(tag)
            button = Button(label=action.button_text.strip()[:80], emoji=action.button_emoji or '✨',
                            custom_id=f'item_use:action:{token}', row=index // 5)
            button.callback = partial(self.select, token)
            self.add_item(button)
        self.add_button_page(self.change_page, action_page, pages, row=3)
        self.page = page
        self.button('Назад', 'back', self.back, row=4)

    async def change_page(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.start_item_use(
            self.item_id, self.page, self.parent_token, action_page=self.parse_page(interaction.custom_id)))

    async def select(self, token: str, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.start_item_use(self.item_id, self.page, token))

    async def back(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.use_selection(self.page))


class ItemUseStepView(ItemUseView):
    def add_items(self, item_id, page, draft, actor_id, maximum=1):
        self.item_id, self.page, self.draft, self.actor_id = item_id, page, draft, actor_id
        self.closed = False
        argument = draft.next_argument
        if maximum > 1:
            self.button('Указать количество', 'quantity', self.quantity, row=1, style=ButtonStyle.primary)
        elif argument:
            key, parameter = argument
            if parameter.is_user:
                select = UserSelect(placeholder='👤 Выберите пользователя Discord', custom_id='item_use:user', row=0)
                select.callback = self.select_user
                self.user_select = select
                self.add_item(select)
            elif parameter.options():
                options = parameter.options()
                select = Select(placeholder='📝 Выберите значение', custom_id='item_use:choice', row=0,
                                options=[SelectOption(label=str(label)[:100] or 'Значение', emoji='📝', value=str(index))
                                         for index, (label, _) in enumerate(options[:25])])
                select.callback = self.select_choice
                self.add_item(select)
            self.button('Ввести значение' if not parameter.is_user else 'Указать OldNeal ID',
                        'input', self.input, row=1)
            if not parameter.required:
                self.button('Пропустить', 'skip', self.skip, row=1)
        else:
            self.button('Подтвердить', 'confirm', self.confirm, row=1, style=ButtonStyle.primary)
        self.button('Отмена', 'cancel', self.cancel)

    async def quantity(self, interaction: Interaction):
        if self.closed:
            raise CoreError('Этот шаг уже закрыт. Откройте предмет заново.')
        await interaction.response.send_modal(ItemUseQuantityModal(self))

    def claim(self):
        if self.closed:
            raise CoreError('Этот шаг уже закрыт. Откройте предмет заново.')
        self.closed = True

    async def input(self, interaction: Interaction):
        if self.closed:
            raise CoreError('Этот шаг уже закрыт. Откройте предмет заново.')
        await interaction.response.send_modal(ItemUseInputModal(self))

    async def select_user(self, interaction: Interaction):
        self.claim()
        try:
            await interaction.response.defer(invisible=True)
            answer = await self.servise.use_value(
                self.item_id, self.page, self.draft, self.actor_id, member=self.user_select.values[0])
            await self.answer(interaction, answer)
        except Exception:
            self.closed = False
            raise

    async def select_choice(self, interaction: Interaction):
        self.claim()
        await interaction.response.defer(invisible=True)
        try:
            answer = await self.servise.use_value(
                self.item_id, self.page, self.draft, self.actor_id,
                option_index=int(interaction.data['values'][0]))
        except CoreError:
            self.closed = False
            raise
        await self.answer(interaction, answer)

    async def skip(self, interaction: Interaction):
        self.claim()
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.use_value(self.item_id, self.page, self.draft, self.actor_id))

    async def confirm(self, interaction: Interaction):
        self.claim()
        await interaction.response.defer(invisible=True)
        try:
            answer = await self.servise.confirm_use(self.item_id, self.page, self.draft, self.actor_id)
        except CoreError as error:
            if isinstance(error.code, int) and 400 <= error.code < 500:
                self.closed = False
            raise
        await self.answer(interaction, answer)

    async def cancel(self, interaction: Interaction):
        self.claim()
        try:
            await interaction.response.defer(invisible=True)
            answer = await self.servise.use_selection(self.page)
            await self.answer(interaction, answer)
        except Exception:
            self.closed = False
            raise


class ItemUseInputModal(BaseModal):
    update_message = True

    def __init__(self, view):
        key, parameter = view.draft.next_argument
        super().__init__(title=(parameter.name or key)[:45], service_cls=view.service_cls, ds_id=view.ds_id)
        self.view = view
        options = parameter.options() if not parameter.is_user else []
        labels = ', '.join(str(value) for _, value in options)
        self.value = InputText(label=(parameter.name or key)[:45],
                               placeholder=(labels[:100] or None), max_length=4000,
                               style=InputTextStyle.long if parameter.type_ in ('str', 'text', 'json', 'dict', 'list') else InputTextStyle.short)
        self.add_item(self.value)

    async def submit(self, interaction: Interaction, service):
        self.view.claim()
        try:
            answer = await service.use_value(self.view.item_id, self.view.page, self.view.draft,
                                             self.view.actor_id, raw=(self.value.value or '').strip())
        except CoreError:
            self.view.closed = False
            raise
        await self.answer(interaction, answer)


class ItemUseQuantityModal(BaseModal):
    update_message = True

    def __init__(self, view):
        super().__init__(title='Количество предметов', service_cls=view.service_cls, ds_id=view.ds_id)
        self.view = view
        self.value = InputText(label='Количество', max_length=10, value='1')
        self.add_item(self.value)

    async def submit(self, interaction: Interaction, service):
        self.view.claim()
        try:
            answer = await service.use_quantity(self.view.item_id, self.view.page, self.view.draft,
                                                self.view.actor_id, self.value.value or '')
        except CoreError:
            self.view.closed = False
            raise
        await self.answer(interaction, answer)
