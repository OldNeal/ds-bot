from asyncio import Lock
from time import monotonic

from discord import ButtonStyle, Interaction, NotFound, SelectOption
from discord.ui import Button, Select

from app.core.schemas import AnswerUserBody, AnswerUsersBody
from app.ds.modal.user import SettingsGroupModal, SettingsJsonModal, SettingsResetModal, UserSearchModal
from app.ds.view.base import BaseView
from app.exception.base import ALienCallbackError
from app.exception.user import UserSettingsEditorExpiredError
from app.service.user import SettingsSnapshot, UserListContext, UserService
from app.validate.ds import Answer


def add_profile_button(
    view: BaseView, user_id: int, platform: str | None, list_context: UserListContext | None,
):
    async def open_profile(interaction: Interaction):
        await interaction.response.defer(invisible=True)
        service = await UserService.from_discord(interaction.user, interaction.guild)
        await view.answer(interaction, service.show_profile(
            user_id=user_id, platform=platform, list_context=list_context,
        ))
        view.stop()

    button = Button(label='Аккаунт', emoji='👤', row=0, custom_id='user:open_profile')
    button.callback = open_profile
    view.add_item(button)


class UsersView(BaseView):
    def add_items(self, data: AnswerUsersBody, criteria: dict[str, int | str]):
        self.timeout = 600
        self.criteria = criteria
        if data.users:
            users = Select(
                custom_id='user:select_profile', placeholder='👤 Выберите аккаунт', row=0,
                options=[
                    SelectOption(
                        label=f'{user.emodzi or "👤"} {UserService.text.name(user)[:24]}',
                        value=str(user.user_id),
                    )
                    for user in data.users
                ],
            )

            users.callback = self.select_profile
            self.add_item(users)

        self.add_button_page(self.to_page, data.page.number, max(1, data.page.max))
        search = Button(label='Поиск', emoji='🔎', row=2, custom_id='user:search')
        search.callback = self.open_search
        self.add_item(search)
        if criteria:
            reset = Button(label='Сбросить поиск', emoji='🔄', row=3, custom_id='user:reset_search')
            reset.callback = self.reset
            self.add_item(reset)

    async def select_profile(self, interaction: Interaction):
        user_id = int(interaction.data['values'][0])
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.show_profile(
            user_id=user_id, list_context=UserListContext(self.page, self.criteria),
        ))

    async def open_search(self, interaction: Interaction):
        await interaction.response.send_modal(UserSearchModal(self.ds_id, self.criteria))

    async def to_page(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.show_users(self.parse_page(interaction.custom_id), self.criteria))

    async def reset(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.show_users())


class UserProfileView(BaseView):
    def add_items(self, user: AnswerUserBody, platform: str, list_context: UserListContext | None):
        self.timeout = 600
        self.user_id = user.user_id
        self.platform = platform
        self.list_context = list_context
        if user.telegram and user.discord:
            for key, label in (('telegram', 'Telegram'), ('discord', 'Discord')):
                selected = key == platform
                button = Button(
                    label=label, emoji='✅' if selected else '🔗', disabled=selected, row=0,
                    style=ButtonStyle.primary if selected else ButtonStyle.secondary,
                    custom_id=f'user:platform:{key}',
                )
                button.callback = self.switch_platform
                self.add_item(button)
        info = Button(label='Карточка', emoji='🪪', row=1, custom_id='user:open_info')
        info.callback = self.open_info
        self.add_item(info)
        if user.discord and user.discord.ds_id == self.ds_id:
            settings = Button(label='Настройки', emoji='⚙️', row=1, custom_id='user:settings')
            settings.callback = self.open_settings
            self.add_item(settings)
            if user.telegram is None:
                link = Button(
                    label='Привязать Telegram', emoji='🔗', style=ButtonStyle.primary,
                    row=3, custom_id='user:link_telegram',
                )
                link.callback = self.link_telegram
                self.add_item(link)
            delete = Button(
                label='Удалить аккаунт', emoji='🗑️', style=ButtonStyle.danger,
                row=3, custom_id='user:prepare_delete',
            )
            delete.callback = self.prepare_delete
            self.add_item(delete)
        if list_context is not None:
            back = Button(label='К списку', emoji='↩️', row=2, custom_id='user:back')
            back.callback = self.back
            self.add_item(back)
        if platform == 'telegram' and user.telegram and user.discord and user.discord.ds_id == self.ds_id:
            self.telegram_id = user.telegram.tg_id
            unlink = Button(label='Отвязать Telegram', emoji='🔓', style=ButtonStyle.danger, row=3, custom_id='user:prepare_unlink')
            unlink.callback = self.prepare_unlink
            self.add_item(unlink)

    async def open_settings(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        answer = await self.servise.settings_menu()
        answer.view.menu_interaction = interaction
        await self.answer(interaction, answer)
        self.stop()

    async def link_telegram(self, interaction: Interaction):
        await interaction.response.defer(ephemeral=True, invisible=False)
        await self.answer(interaction, self.servise.link_telegram(self.user_id, self.platform, self.list_context))

    async def prepare_unlink(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        user = await self.servise.logic.telegram_link(self.user_id, self.telegram_id)
        view = ConfirmTelegramUnlinkView(
            self.service_cls, self.ds_id, user_id=self.user_id, tg_id=self.telegram_id,
            list_context=self.list_context,
        )
        await self.answer(interaction, Answer(
            content='Отвязать этот Telegram-аккаунт?',
            embed=UserService.text.profile(user, 'telegram'),
            view=view,
        ))
        self.stop()

    async def prepare_delete(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.confirm_delete(self.user_id, self.platform, self.list_context))
        self.stop()

    async def switch_platform(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        platform = interaction.custom_id.rsplit(':', 1)[-1]
        await self.answer(interaction, self.servise.show_profile(
            user_id=self.user_id, platform=platform, list_context=self.list_context,
        ))
        self.stop()

    async def open_info(self, interaction: Interaction):
        from app.service.info import InfoService

        await interaction.response.defer(invisible=True)
        service = await InfoService.from_discord(interaction.user, interaction.guild)
        await self.answer(interaction, service.info_by_user_id(self.user_id, self.platform, self.list_context))
        self.stop()

    async def back(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        await self.answer(interaction, self.servise.show_users(self.list_context.page, self.list_context.criteria))
        self.stop()


class ConfirmAccountDeleteView(BaseView):
    def add_items(self, user_id: int, platform: str, list_context: UserListContext | None):
        self.timeout = 120
        self.user_id = user_id
        self.platform = platform
        self.list_context = list_context
        self.lock = Lock()
        confirm = Button(label='Да, удалить', emoji='🗑️', style=ButtonStyle.danger, custom_id='user:confirm_delete')
        confirm.callback = self.confirm
        self.add_item(confirm)
        cancel = Button(label='Отмена', emoji='❌', custom_id='user:cancel_delete')
        cancel.callback = self.cancel
        self.add_item(cancel)

    async def interaction_check(self, interaction: Interaction):
        if interaction.user.id != self.ds_id:
            raise ALienCallbackError()
        return True

    async def confirm(self, interaction: Interaction):
        await self.finish(interaction, confirmed=True)

    async def cancel(self, interaction: Interaction):
        await self.finish(interaction, confirmed=False)

    async def finish(self, interaction: Interaction, *, confirmed: bool):
        await interaction.response.defer(invisible=True)
        async with self.lock:
            if self.is_finished():
                return
            # Use the account shown in the prompt without auto-registering a deleted account.
            service = self.service_cls(interaction.user, interaction.guild, user_id=self.user_id)
            service.botlog.callback(interaction.custom_id, interaction.data)
            if confirmed:
                answer = await service.delete_account(self.user_id)
                self.stop()
            else:
                answer = await service.cancel_delete(self.user_id, self.platform, self.list_context)
            await self.answer(interaction, answer)
            self.stop()


class ConfirmTelegramUnlinkView(BaseView):
    def add_items(self, user_id: int, tg_id: int, list_context: UserListContext | None):
        self.timeout = 120
        self.user_id = user_id
        self.tg_id = tg_id
        self.list_context = list_context
        self.lock = Lock()
        confirm = Button(label='Отвязать', emoji='🔓', style=ButtonStyle.danger, custom_id='user:confirm_unlink')
        confirm.callback = self.confirm
        self.add_item(confirm)
        cancel = Button(label='Отмена', emoji='❌', custom_id='user:cancel_unlink')
        cancel.callback = self.cancel
        self.add_item(cancel)

    async def confirm(self, interaction: Interaction):
        await self.finish(interaction, confirmed=True)

    async def cancel(self, interaction: Interaction):
        await self.finish(interaction, confirmed=False)

    async def finish(self, interaction: Interaction, *, confirmed: bool):
        await interaction.response.defer(invisible=True)
        async with self.lock:
            if self.is_finished():
                return
            if confirmed:
                user = await self.servise.logic.unlink_telegram(self.user_id, self.tg_id)
                self.stop()
            else:
                user = await self.servise.listed_profile(self.user_id)
            answer = self.servise.profile_answer(user, 'telegram', self.list_context)
            answer.content = 'Telegram отвязан' if confirmed else None
            await self.answer(interaction, answer)
            self.stop()


class UserSettingsView(BaseView):
    menu_interaction: Interaction

    def add_items(self, snapshot: SettingsSnapshot, expires_at: float | None = None):
        self.expires_at = expires_at if expires_at is not None else monotonic() + 600
        self.timeout = max(0, self.expires_at - monotonic())
        self.lock = Lock()
        options = []
        for group in snapshot.data.settings.groups:
            if snapshot.editable_parameters(group):
                options.append(SelectOption(label=group.name[:100], emoji='⚙️', value=f'group:{group.tag}'))
        options.append(SelectOption(label='JSON', emoji='📄', value='json'))
        select = Select(placeholder='⚙️ Выберите группу настроек', options=options, row=0, custom_id='user:group')
        select.callback = self.open_group
        self.add_item(select)
        self.add_button('Витрина достижений', self.open_showcase, emoji='🏆', row=1)
        self.add_button('Сбросить настройки', self.open_reset, emoji='🔄', row=1, style=ButtonStyle.danger)
        self.add_button('К аккаунту', self.open_profile, emoji='↩️', row=1)

    def add_button(self, label, callback, *, emoji, row, style=ButtonStyle.secondary):
        button = Button(label=label, emoji=emoji, row=row, style=style, custom_id=f'user:{callback.__name__}')
        button.callback = callback
        self.add_item(button)

    async def interaction_check(self, interaction: Interaction):
        if interaction.user.id != self.ds_id:
            raise ALienCallbackError()
        return True

    async def open_group(self, interaction: Interaction):
        selected = interaction.data['values'][0]
        async with self.lock:
            if self.is_finished():
                raise UserSettingsEditorExpiredError()
            service = await self.service_cls.from_discord(interaction.user, interaction.guild)
            snapshot = await service.load_settings()
            replacement = type(self)(
                self.service_cls, self.ds_id, snapshot=snapshot, expires_at=self.expires_at,
            )
            replacement.lock = self.lock
            replacement.menu_interaction = self.menu_interaction
            if selected == 'json':
                modal = SettingsJsonModal(self, snapshot)
            else:
                tag = selected.removeprefix('group:')
                group = next((group for group in snapshot.data.settings.groups if group.tag == tag), None)
                if group is None or not snapshot.editable_parameters(group):
                    raise UserSettingsEditorExpiredError()
                modal = SettingsGroupModal(self, group, snapshot)
            await interaction.response.send_modal(modal)
            # The private menu is edited through its original message, since the
            # selection interaction has already been answered with the modal.
            try:
                await self.menu_interaction.edit_original_response(view=replacement)
            except NotFound:
                raise UserSettingsEditorExpiredError() from None
            modal.view = replacement
            self.stop()

    async def open_showcase(self, interaction: Interaction):
        from app.service.achievement import AchievementService

        await interaction.response.defer(invisible=True)
        service = await AchievementService.from_discord(interaction.user, interaction.guild)
        await self.answer(interaction, service.showcase())
        self.stop()

    async def open_reset(self, interaction: Interaction):
        service = await self.service_cls.from_discord(interaction.user, interaction.guild)
        snapshot = await service.load_settings()
        await interaction.response.send_modal(SettingsResetModal(self, snapshot))

    async def open_profile(self, interaction: Interaction):
        await interaction.response.defer(invisible=True)
        async with self.lock:
            if self.is_finished():
                return
            service = await self.service_cls.from_discord(interaction.user, interaction.guild)
            await self.answer(interaction, service.show_profile())
            self.stop()
