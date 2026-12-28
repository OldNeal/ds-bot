from functools import partial

from discord import ButtonStyle

from app.ds.modal.llm_chat import AskModal
from app.ds.view.base import BaseView


class LLMChatView(BaseView):
    def add_items(self, help_only, pages, page):
        self.help_only = help_only
        self.pages = pages
        actions = (
            ('ask', 'Задать вопрос', '🤖', 0, ButtonStyle.primary),
            ('limit', 'Мой лимит', '📊', 0, ButtonStyle.secondary),
            ('shop', 'Купить билет', '🛒', 1, ButtonStyle.secondary),
            ('inventory', 'Использовать билет', '🎒', 1, ButtonStyle.secondary),
            ('stop', 'Завершить диалог', '⏹️', 2, ButtonStyle.secondary),
            ('back', 'К справке' if help_only else 'В главное меню', '↩️', 2, ButtonStyle.secondary),
        )
        for action, label, emoji, row, style in actions:
            self.add_control(f'ai:{action}', label, partial(self.open, action), emoji=emoji, row=row, style=style)
        if pages:
            self.add_button_page(self.navigate, page, len(pages), row=3)

    async def navigate(self, interaction):
        await self.answer(interaction, self.servise.page(
            self.pages, self.parse_page(interaction.custom_id), self.help_only))

    async def open(self, action, interaction):
        if action == 'ask':
            return await interaction.response.send_modal(AskModal(self.service_cls, self.ds_id, self.help_only))
        if action == 'limit':
            await interaction.response.defer(ephemeral=True, invisible=False)
            return await self.answer(interaction, self.servise.limit(self.help_only))
        if action in ('shop', 'inventory'):
            from app.service.items import ItemService
            from app.service.shop import ShopService

            await interaction.response.defer(invisible=True)
            service_cls = ShopService if action == 'shop' else ItemService
            service = await service_cls.from_discord(interaction.user, interaction.guild)
            result = service.show() if action == 'shop' else service.show_list('inventory')
            return await self.answer(interaction, result)
        if action == 'stop':
            cog = interaction.client.get_cog('LLMChatCog')
            if cog:
                cog.stop(interaction.channel_id, self.ds_id)
            return await interaction.response.edit_message(content=self.servise.text.stopped, embed=None, view=None)
        from app.service.help import HelpService
        service = HelpService(interaction.user, interaction.guild, user_id=self.servise.logic.user_id)
        await self.answer(interaction, service.main() if self.help_only else service.back_to_menu())
