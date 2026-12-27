from functools import partial

from discord.ui import Button

from app.ds.modal.llm_chat import AskModal
from app.ds.view.base import BaseView


class LLMChatView(BaseView):
    def add_items(self, help_only, pages, page):
        self.help_only = help_only
        self.pages = pages
        for action, label in [('ask', '🤖 Спросить ИИ'), ('limit', '📊 Лимит ответов'),
                              ('stop', 'Завершить диалог'), ('back', '↩️ Назад')]:
            button = Button(label=label, row=0, custom_id=f'ai:{action}')
            button.callback = partial(self.open, action)
            self.add_item(button)
        if pages:
            self.add_button_page(self.navigate, page, len(pages))

    async def navigate(self, interaction):
        await self.answer(interaction, self.servise.page(
            self.pages, self.parse_page(interaction.custom_id), self.help_only))

    async def open(self, action, interaction):
        if action == 'ask':
            return await interaction.response.send_modal(AskModal(self.service_cls, self.ds_id, self.help_only))
        if action == 'limit':
            await interaction.response.defer(ephemeral=True, invisible=False)
            return await self.answer(interaction, self.servise.limit(self.help_only))
        if action == 'stop':
            cog = interaction.client.get_cog('LLMChatCog')
            if cog:
                cog.stop(interaction.channel_id, self.ds_id)
            return await interaction.response.edit_message(content=self.servise.text.stopped, embed=None, view=None)
        from app.service.help import HelpService
        service = HelpService(interaction.user, interaction.guild, user_id=self.servise.logic.user_id)
        await self.answer(interaction, service.main() if self.help_only else service.back_to_menu())
