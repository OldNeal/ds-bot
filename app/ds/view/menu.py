from functools import partial

from discord import Interaction, NotFound
from discord.ui import Button

from app.ds.view.base import BaseView
from app.service.help import HelpService
from app.service.items import ItemService
from app.service.user import UserService
from app.service.wiki import WikiService


class MenuView(BaseView):
    def add_items(self, *, delete_on_open: bool):
        self.delete_on_open = delete_on_open
        sections = (
            ('profile', 'Аккаунт', '👤', 0, UserService, UserService.show_profile, ()),
            ('paths', 'Пути', '📚', 0, WikiService, WikiService.all_paths, ()),
            ('gas', 'Великие Древние', '📖', 1, WikiService, WikiService.all_gas, ()),
            ('items', 'Предметы', '📦', 1, ItemService, ItemService.show_list, ('items',)),
            ('help', 'Справка', '❔', 2, HelpService, HelpService.main, ()),
        )
        for action, label, emoji, row, service_cls, method, args in sections:
            button = Button(label=label, emoji=emoji, row=row, custom_id=f'menu:{action}')
            button.callback = partial(self.open_section, service_cls, method, args)
            self.add_item(button)

    async def open_section(self, service_cls, method, args, interaction: Interaction):
        if self.delete_on_open:
            await interaction.response.defer(
                ephemeral=self.servise.response_ephemeral(), invisible=False,
            )
        else:
            await interaction.response.defer(invisible=True)
        service = service_cls(
            interaction.user,
            interaction.guild,
            user_id=self.servise.logic.user_id,
            request_id=self.servise.request_id,
        )
        await self.answer(interaction, method(service, *args))
        if self.delete_on_open:
            try:
                await interaction.message.delete()
            except NotFound:
                pass
