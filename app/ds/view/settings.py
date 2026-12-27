from functools import partial

from discord import ButtonStyle, SelectOption
from discord.ui import Select

from app.ds.view.base import BaseView


class SettingsView(BaseView):
    def add_items(self, scope, target, group, options, snapshot, page, pages, confirm):
        self.scope, self.target = scope, target
        self.snapshot = snapshot
        self.timeout = 600
        self.group = group.tag if group else None
        self.page = page
        if confirm:
            self.add_confirmation('settings:reset', partial(self.action, 'reset'),
                                  partial(self.action, 'refresh'), danger=True, row=3)
            return
        if options:
            picker = Select(custom_id='settings:choose', row=0,
                            placeholder='⚙️ Выберите параметр' if group else '⚙️ Выберите группу',
                            options=[SelectOption(label=p.name[:100], value=str(i)) for i, p in enumerate(options)])
            picker.callback = partial(self.choose, picker, group, options, snapshot)
            self.add_item(picker)
            if group:
                reset = Select(custom_id='settings:reset_one', placeholder='🔄 Сбросить параметр', row=1, options=[
                    SelectOption(label=p.name[:100], value=str(i)) for i, p in enumerate(options) if p.resettable])
                if reset.options:
                    reset.callback = partial(self.reset_one, reset, options)
                    self.add_item(reset)
            self.button('Сбросить группу' if group else 'Сбросить всё', 'confirm', '🔄')
            self.button('Изменить JSON', 'json', '📝')
        self.add_button_page(self.navigate, page, pages, row=2)
        self.button('Назад', 'back', '↩️')

    def button(self, label, action, emoji, style=ButtonStyle.secondary):
        self.add_control(f'settings:{action}', label, partial(self.action, action), emoji=emoji, row=3, style=style)

    async def choose(self, picker, group, options, snapshot, interaction):
        item = options[int(picker.values[0])]
        if group:
            from app.ds.modal.settings import ParameterModal
            single = group.model_copy(update={'parametrs': [item]})
            return await interaction.response.send_modal(ParameterModal(self, single, snapshot))
        await self.answer(interaction, self.servise.show(self.scope, self.target, item.tag))

    async def reset_one(self, picker, options, interaction):
        await interaction.response.defer(invisible=True)
        await self.servise.logic.reset(self.scope, self.target, tag=options[int(picker.values[0])].tag)
        await self.action('refresh', interaction)

    async def navigate(self, interaction):
        await self.answer(interaction, self.servise.show(
            self.scope, self.target, self.group, self.parse_page(interaction.custom_id)))

    async def action(self, action, interaction):
        if action == 'json':
            from app.ds.modal.settings import ScopeJsonModal
            return await interaction.response.send_modal(ScopeJsonModal(self))
        if not interaction.response.is_done():
            await interaction.response.defer(invisible=True)
        if action == 'reset':
            await self.servise.logic.reset(self.scope, self.target, group=self.group)
        if action == 'back' and not self.group:
            from app.service.organ import OrganService
            from app.service.news_paper import NewsPaperService
            cls = OrganService if self.scope == 'organ' else NewsPaperService
            service = cls(interaction.user, interaction.guild, user_id=self.servise.logic.user_id)
            return await self.answer(interaction, service.menu())
        await self.answer(interaction, self.servise.show(
            self.scope, self.target, None if action == 'back' else self.group,
            0 if action == 'back' else self.page, action == 'confirm'))
