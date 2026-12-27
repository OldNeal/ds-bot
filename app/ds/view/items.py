from functools import partial

from discord import ButtonStyle, Interaction, SelectOption
from discord.ui import Button, InputText, Select, UserSelect

from app.ds.modal.base import BaseModal
from app.ds.modal.items import ItemTransferModal
from app.ds.text.items import ACTIONS
from app.ds.view.base import BaseView
from app.exception.base import CoreError
from app.service.items import ItemService
from app.validate.item_action import action_token, item_actions
from app.validate.item_quantity import MAX_ITEM_VALUE, parse_number

ITEM_BUTTON_EMOJI = {
    'back': '↩️', 'back_to_profile': '👤', 'search': '🔍', 'reset': '🔄',
    'transfer': '🎁', 'use': '✨', 'give': '➕', 'take': '➖',
    'open_form': '✏️', 'confirm': '✅', 'cancel': '❌',
}


class ItemView(BaseView):
    servise: ItemService

    def __init__(self, service_cls: type[ItemService], ds_id: int, **kwargs):
        super().__init__(service_cls, ds_id, **kwargs)
        self.timeout = 300

    def add_button(self, label, action, callback, *, row=1, style=ButtonStyle.secondary):
        button = Button(label=label, emoji=ITEM_BUTTON_EMOJI.get(action),
                        custom_id=f'items:{action}', row=row, style=style)
        button.callback = callback
        self.add_item(button)

    async def open_transfer_form(self, interaction: Interaction, item_id: int, item_name: str):
        await interaction.response.send_modal(ItemTransferModal(self.service_cls, self.ds_id, item_id, item_name))


class ItemListView(ItemView):
    def add_items(
        self, source, page, pages, items, *, query='', transfer=False, profile=None,
    ):
        self.source = source
        self.query = query
        self.transfer = transfer
        self.profile = profile
        self.item_names = {item.item_id: item.name for item in items}
        if items:
            select = Select(placeholder='📦 Выберите предмет', custom_id='items:select_item', row=0, options=[
                SelectOption(label=item.name[:100], value=str(item.item_id), emoji=item.emodzi or '📦',
                             description=f'ID {item.item_id}' + (
                                 f' · В наличии {item.quantity}' if item.quantity is not None else ''
                             ))
                for item in items
            ])
            select.callback = self.select
            self.add_item(select)
        self.add_button_page(self.to_page, page, pages)
        self.add_button('Поиск', 'search', self.search, row=2)
        if query:
            self.add_button('Сбросить поиск', 'reset', self.reset, row=2)
        if profile is not None:
            self.add_button('К профилю', 'back_to_profile', self.back_to_profile, row=2)

    async def back_to_profile(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.profile(interaction))

    def options(self):
        return dict(query=self.query, transfer=self.transfer, profile=self.profile)

    async def to_page(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        page = self.parse_page(interaction.custom_id)
        await self.answer(interaction, self.servise.show_list(self.source, page, **self.options()))

    async def select(self, interaction: Interaction):
        item_id = int(interaction.data['values'][0])
        if self.transfer:
            await self.open_transfer_form(interaction, item_id, self.item_names[item_id])
            return
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.show_card(
            self.source, item_id, self.page, self.query, self.profile,
        ))

    async def search(self, interaction: Interaction):
        await interaction.response.send_modal(ItemSearchModal(self))

    async def reset(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.show_list(
            self.source, transfer=self.transfer, profile=self.profile,
        ))


class ItemSearchModal(BaseModal):
    update_message = True

    def __init__(self, view):
        super().__init__(title='Поиск предметов', service_cls=view.service_cls, ds_id=view.ds_id)
        self.view = view
        self.query = InputText(label='Название, тег или ID', max_length=100)
        self.add_item(self.query)

    async def submit(self, interaction: Interaction, service):
        options = self.view.options() | {'query': self.query.value.strip()}
        await self.answer(interaction, await service.show_list(self.view.source, **options))


class ItemCardView(ItemView):
    def add_items(self, source, item, page, query, admin, profile):
        self.source = source
        self.item_id = item.item_id
        self.item_name = item.name
        self.page = page
        self.query = query
        self.profile = profile
        self.add_button('Назад', 'back', self.back)
        if item.tag == 'activity_point':
            self.add_button('⚡ Лимиты активности', 'limits', self.limits, row=0)
        if source == 'inventory' and item.quantity:
            if (item.parameters.transferable and item.parameters.player_transfer_allowed):
                self.add_button(ACTIONS['transfer'], 'transfer', self.transfer)
            actions = item_actions(item.actions) if item.parameters.usable else {}
            if actions and any(stack.quantity > 0 for stack in item.stacks or []):
                for index, (tag, action) in enumerate(list(actions.items())[:10]):
                    token = action_token(tag)
                    button = Button(label=action.button_text.strip()[:80], emoji=action.button_emoji or '✨',
                                    custom_id=f'items:use:{token}', row=2 + index // 5)
                    button.callback = partial(self.use, token)
                    self.add_item(button)
                if len(actions) > 10:
                    self.add_button('Все действия', 'use', partial(self.use, None), row=4)
        if admin:
            self.add_action('give')
            self.add_action('take')

    async def limits(self, interaction):
        from app.service.activity import ActivityService
        await interaction.response.defer(ephemeral=True, invisible=False)
        service = ActivityService(interaction.user, interaction.guild, user_id=self.servise.logic.user_id)
        await self.answer(interaction, service.limits())

    def add_action(self, action):
        self.add_button(ACTIONS[action], action, self.open_action)

    async def transfer(self, interaction: Interaction):
        await self.open_transfer_form(interaction, self.item_id, self.item_name)

    async def use(self, token: str | None, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        service = self.servise
        if not isinstance(service, ItemService):
            service = await ItemService.from_discord(interaction.user, interaction.guild)
        await self.answer(interaction, ItemService.start_item_use(service, self.item_id, self.page, token))

    async def open_action(self, interaction: Interaction):
        action = interaction.custom_id.rsplit(':', 1)[-1]
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.start_action(action, self.item_id, self.source))

    async def back(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.show_list(self.source, self.page, query=self.query, profile=self.profile))


class ItemActionView(ItemView):
    def add_items(self, action, item_id, source, quantity, recipient):
        self.action = action
        self.item_id = item_id
        self.source = source
        self.quantity = quantity
        self.recipient = recipient
        users = UserSelect(placeholder='👤 Выберите пользователя Discord', custom_id='items:select_recipient', row=0)
        users.callback = self.select
        self.users = users
        self.add_item(users)
        self.add_button('Количество и ID', 'open_form', self.open_form)
        self.add_button('Назад', 'back', self.back)

    async def select(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        recipient = await self.servise.recipient_id(member=self.users.values[0])
        await self.answer(interaction, self.servise.start_action(
            self.action, self.item_id, self.source,
            quantity=self.quantity, recipient=recipient,
        ))

    async def open_form(self, interaction: Interaction):
        await interaction.response.send_modal(ItemActionModal(self))

    async def back(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.show_list(self.source))


class ItemActionModal(BaseModal):
    update_message = True

    def __init__(self, view):
        super().__init__(title=ACTIONS[view.action], service_cls=view.service_cls, ds_id=view.ds_id)
        self.view = view
        self.quantity = InputText(label='Количество', max_length=10, value=str(view.quantity or 1))
        self.discord_id = InputText(label='ID Discord', max_length=20, required=False)
        self.oldneal_id = InputText(label='ID OldNeal', max_length=10, required=False)
        for field in (self.quantity, self.discord_id, self.oldneal_id):
            self.add_item(field)

    async def submit(self, interaction: Interaction, service):
        view = self.view
        quantity = parse_number(self.quantity.value, MAX_ITEM_VALUE)
        recipient = view.recipient or await service.recipient_id(
            discord_id=self.discord_id.value, oldneal_id=self.oldneal_id.value,
        )
        if recipient is None:
            recipient = service.actor_id()
        await self.answer(interaction, await service.start_action(
            view.action, view.item_id, view.source, quantity=quantity, recipient=recipient,
        ))


class ItemConfirmView(ItemView):
    def add_items(self, actor_id, request, preview):
        self.actor_id = actor_id
        self.request = request
        self.preview = preview
        self.closed = False
        self.add_button('Подтвердить', 'confirm', self.confirm, style=ButtonStyle.primary)
        self.add_button('Отмена', 'cancel', self.cancel)

    async def show_inventory_result(self, interaction: Interaction, notice):
        await self.answer(interaction, self.servise.show_list(self.request.source, notice=notice))

    async def cancel(self, interaction: Interaction):
        if self.closed:
            await interaction.response.send_message(
                'Подтверждение уже закрыто', ephemeral=self.response_ephemeral(interaction),
            )
            return
        self.closed = True
        await interaction.response.defer(invisible=True)
        await self.show_inventory_result(interaction, 'Действие отменено')

    async def confirm(self, interaction: Interaction):
        if self.closed:
            await interaction.response.send_message(
                'Подтверждение уже закрыто', ephemeral=self.response_ephemeral(interaction),
            )
            return
        self.closed = True
        await interaction.response.defer(invisible=True)
        request = self.request
        try:
            if self.servise.actor_id() != self.actor_id:
                raise CoreError('Аккаунт изменился. Откройте предмет заново.')
            current = await self.servise.preview(request)
            if current.item != self.preview.item or current.available != self.preview.available:
                await self.show_inventory_result(interaction, 'Данные изменились. Список обновлён.')
                if request.action == 'give' or current.available >= request.quantity:
                    answer = await self.servise.preview_action(request, current)
                    await interaction.followup.send(
                        answer.content, view=answer.view,
                        ephemeral=self.response_ephemeral(interaction),
                    )
                return
            result = await self.servise.logic.change(
                request.action, request.item_id, request.quantity, request.recipient_id,
            )
        except CoreError as error:
            await self.show_inventory_result(interaction, error.to_msg)
            return
        notice = self.servise.text.changed(request.action, request.quantity, result.item)
        await self.show_inventory_result(interaction, notice)
