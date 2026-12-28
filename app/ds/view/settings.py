from asyncio import Lock
from time import monotonic

from discord import ButtonStyle, SelectOption
from discord.ui import Select

from app.ds.view.base import BaseView
from app.exception.user import UserSettingsEditorExpiredError

MODAL_PAGE_SIZE = 5


class SettingsView(BaseView):
    def add_items(self, scope, target, snapshot, expires_at=None):
        self.scope, self.target = scope, target
        self.expires_at = expires_at if expires_at is not None else monotonic() + 600
        self.timeout = max(0, self.expires_at - monotonic())
        self.lock = Lock()
        options = []
        for group in snapshot.data.settings.groups:
            count = len(snapshot.editable_parameters(group))
            pages = (count + MODAL_PAGE_SIZE - 1) // MODAL_PAGE_SIZE
            for page in range(pages):
                suffix = f' · {page + 1}/{pages}' if pages > 1 else ''
                options.append(SelectOption(label=group.name[:100 - len(suffix)] + suffix,
                                            emoji='⚙️', value=f'group:{group.tag}:{page}'))
        options.append(SelectOption(label='JSON', emoji='📄', value='json'))
        select = Select(placeholder='⚙️ Выберите группу настроек', options=options, row=0,
                        custom_id='settings:group')
        select.callback = self.open_group
        self.add_item(select)
        self.add_control('settings:reset', 'Сбросить настройки', self.open_reset,
                         emoji='🔄', row=1, style=ButtonStyle.danger)
        self.add_control('settings:back', 'Назад', self.back, emoji='↩️', row=1)

    async def open_group(self, interaction):
        from app.ds.modal.settings import ScopeGroupModal, ScopeJsonModal

        async with self.lock:
            if self.is_finished():
                raise UserSettingsEditorExpiredError()
            snapshot = await self.servise.load_settings(self.scope, self.target)
            selected = interaction.data['values'][0]
            if selected == 'json':
                modal = ScopeJsonModal(self, snapshot)
            else:
                group_tag, _, page_text = selected.removeprefix('group:').rpartition(':')
                group = next((g for g in snapshot.data.settings.groups
                              if g.tag == group_tag), None)
                if group is None or not page_text.isdecimal():
                    raise UserSettingsEditorExpiredError()
                start = int(page_text) * MODAL_PAGE_SIZE
                parameters = snapshot.editable_parameters(group)[start:start + MODAL_PAGE_SIZE]
                if not parameters:
                    raise UserSettingsEditorExpiredError()
                modal = ScopeGroupModal(self, group.model_copy(update={'parametrs': parameters}), snapshot)
            replacement = self.servise.settings_view(self.scope, self.target, snapshot, self.expires_at)
            replacement.lock = self.lock
            modal.view = replacement
            await interaction.response.send_modal(modal)
            await interaction.edit_original_response(view=replacement)
            self.stop()

    async def open_reset(self, interaction):
        from app.ds.modal.settings import ScopeResetModal

        snapshot = await self.servise.load_settings(self.scope, self.target)
        await interaction.response.send_modal(ScopeResetModal(self, snapshot))

    async def back(self, interaction):
        from app.service.organ import OrganService
        from app.service.news_paper import NewsPaperService

        await interaction.response.defer(invisible=True)
        async with self.lock:
            if self.is_finished():
                return
            cls = OrganService if self.scope == 'organ' else NewsPaperService
            service = cls(interaction.user, interaction.guild, user_id=self.servise.logic.user_id)
            await self.answer(interaction, service.menu())
            self.stop()
