from asyncio import Lock

from discord import ButtonStyle, Interaction
from discord.ui import Button

from app.ds.modal.account_link import AccountLinkCodeModal, NewLinkModal
from app.ds.view.base import BaseView
from app.exception.base import ALienCallbackError


class AccountLinkView(BaseView):
    def add_items(self, request_id: str, requires_code: bool = False, can_confirm: bool = True, initiator: bool = False):
        self.timeout = 600
        self.request_id = request_id
        self.requires_code = requires_code
        confirm = Button(
            label='Согласен на удаление, ввести код' if requires_code else 'Согласен на удаление аккаунта',
            emoji='🗑️', style=ButtonStyle.danger,
            custom_id=f'account_link:confirm:{request_id}',
        )
        confirm.callback = self.confirm
        if can_confirm:
            self.add_item(confirm)
        close = Button(
            label='Отменить' if initiator else 'Отклонить',
            emoji='❌', style=ButtonStyle.secondary,
            custom_id=f'account_link:close:{request_id}',
        )
        close.callback = self.close_request
        self.add_item(close)
        refresh = Button(label='Обновить статус', emoji='🔄', custom_id=f'account_link:refresh:{request_id}')
        refresh.callback = self.refresh_status
        self.add_item(refresh)

    async def close_request(self, interaction: Interaction):
        await self.answer(interaction, self.servise.close(self.request_id))
        self.stop()

    async def refresh_status(self, interaction: Interaction):
        await self.answer(interaction, self.servise.status(self.request_id))
        self.stop()

    async def interaction_check(self, interaction: Interaction):
        if interaction.user.id != self.ds_id:
            raise ALienCallbackError()
        if self.requires_code and interaction.custom_id == f'account_link:confirm:{self.request_id}':
            return True
        await interaction.response.defer()
        return await super().interaction_check(interaction)

    async def confirm(self, interaction: Interaction):
        if self.requires_code:
            await interaction.response.send_modal(AccountLinkCodeModal(self))
            return
        await self.answer(interaction, self.servise.confirm(self.request_id))
        self.stop()


class FinalLinkView(BaseView):
    def add_items(self, request_id: str, code: str):
        self.timeout = 120
        self.request_id = request_id
        self.code = code
        self.lock = Lock()
        button = Button(
            label='Подтвердить удаление и завершить', emoji='✅',
            style=ButtonStyle.danger,
            custom_id=f'account_link:finish:{request_id}',
        )
        button.callback = self.finish
        self.add_item(button)

    async def finish(self, interaction: Interaction):
        await interaction.response.defer()
        async with self.lock:
            if self.code is None:
                return
            answer = await self.servise.confirm(self.request_id, self.code)
            self.code = None
            await self.answer(interaction, answer)
            self.stop()


class LinkSettingsView(BaseView):
    def add_items(self, blocked: bool | None = None):
        self.timeout = 600
        self.blocked = blocked
        create = Button(
            label='Привязать аккаунт', emoji='🔗', style=ButtonStyle.primary,
            custom_id='account_link:start',
        )
        create.callback = self.start
        self.add_item(create)
        if blocked is not None:
            toggle = Button(
                label='Разрешить коды привязки' if blocked else 'Запретить коды привязки',
                emoji='🔓' if blocked else '🔒',
                custom_id='account_link:toggle_codes',
            )
            toggle.callback = self.change
            self.add_item(toggle)

    async def change(self, interaction: Interaction):
        await self.answer(interaction, self.servise.block_codes(not self.blocked))

    async def interaction_check(self, interaction: Interaction):
        if interaction.custom_id == 'account_link:start':
            if self.is_author_check and interaction.user.id != self.ds_id:
                raise ALienCallbackError()
            return True
        return await super().interaction_check(interaction)

    async def start(self, interaction: Interaction):
        await interaction.response.send_modal(NewLinkModal(self.service_cls, self.ds_id))
