from functools import partial

from discord import ButtonStyle, Interaction, SelectOption
from discord.ui import Button, Select

from app.ds.view.base import BaseView


class HelpView(BaseView):
    def add_items(self, *, screen, title=None, pages=None, page=0, settings_options=None):
        if screen == 'main':
            self.add_action('ask', 'Спросить ИИ о командах', '🤖', 1)
            self.add_action('commands', 'Список команд', '🕹️', 0)
            self.add_action('beyonder_system', 'Система потусторонних', '⚗️', 0)
            self.add_action('madness_help', 'Безумие', '🌀', 0)
            self.add_action('settings_help', 'Параметры настроек', '⚙️', 0)
            settings = self.service_cls.settings
            for label, emoji, url, row in (
                ('Гайд на бота', '📖', settings.docs_url, 1),
                ('Газета Старого Нила', '📰', settings.news_url, 1),
                ('Политика конфиденциальности', '🔒', settings.privacy_url, 2),
                ('Пользовательское соглашение', '📄', settings.terms_url, 2),
            ):
                self.add_item(Button(label=label, emoji=emoji, url=url, row=row, style=ButtonStyle.link))
            self.add_action('back_to_menu', 'В главное меню', '↩️', 3)
            return

        if settings_options is not None:
            data, types, groups, setting_type, group_tag = settings_options
            if types:
                self.add_selector('type', '⚙️ Тип настроек', types, setting_type, 0,
                                  partial(self.select_settings, data, None))
            if groups:
                self.add_selector('group', '🗂️ Группа настроек', groups, group_tag, 1,
                                  partial(self.select_settings, data, setting_type))
        self.add_button_page(
            partial(self.change_page, screen, title, pages, settings_options),
            page, len(pages), row=2,
        )
        self.add_action('main', 'Назад', '↩️', 3)

    def add_action(self, action, label, emoji, row):
        button = Button(label=label, emoji=emoji, row=row, custom_id=f'help:{action}')
        button.callback = partial(self.open_section, action)
        self.add_item(button)

    def add_selector(self, kind, placeholder, entries, selected, row, callback):
        select = Select(
            custom_id=f'help:settings:{kind}', placeholder=placeholder, row=row,
            options=[
                SelectOption(label=entry.name[:100], emoji='⚙️', value=tag, default=tag == selected)
                for tag, entry in entries.items()
            ],
        )
        select.callback = callback
        self.add_item(select)

    async def open_section(self, action, interaction: Interaction):
        if action == 'ask':
            from app.ds.modal.llm_chat import AskModal
            from app.service.llm_chat import LLMChatService
            return await interaction.response.send_modal(AskModal(LLMChatService, self.ds_id, True))
        method = getattr(self.servise, action)
        if action in {'commands', 'settings_help', 'beyonder_system'}:
            await interaction.response.defer(invisible=True)
            result = method(interaction) if action == 'commands' else method()
        else:
            result = method()
        await self.answer(interaction, result)

    async def change_page(self, screen, title, pages, settings_options, interaction: Interaction):
        await self.answer(interaction, self.servise.section_page(
            screen, title, pages, self.parse_page(interaction.custom_id),
            settings_options=settings_options,
        ))

    async def select_settings(self, data, setting_type, interaction: Interaction):
        selected = interaction.data['values'][0]
        if setting_type is None:
            answer = self.servise.settings_section(data, setting_type=selected)
        else:
            answer = self.servise.settings_section(data, setting_type=setting_type, group_tag=selected)
        await self.answer(interaction, answer)
