from asyncio import Lock

from discord import Interaction, SelectOption
from discord.ui import Button, Select

from app.ds.view.base import BaseView
from app.exception.base import ALienCallbackError


class BuffView(BaseView):
    def __init__(self, *args, **kwargs):
        self.lock = Lock()
        super().__init__(*args, **kwargs)
        self.timeout = 600

    async def interaction_check(self, interaction):
        if interaction.user.id != self.ds_id:
            raise ALienCallbackError()
        return True

    def add_items(self, entries, page, pages, history, selected, detail_page, detail_pages):
        self.page, self.history = page, history
        self.selected = selected
        if selected is not None:
            self.add_button_page(self.to_detail_page, detail_page, detail_pages, row=1)
            self.page = page
            button = Button(label='К эффектам', emoji='↩️', custom_id='buff:back', row=2)
            button.callback = self.back
            self.add_item(button)
            return
        if entries:
            select = Select(placeholder='✨ Выберите эффект', custom_id='buff:select',
                            options=[SelectOption(label=entry.name[:100], value=entry.definition,
                                                  emoji='✨' if entry.kind == 'buff' else '🔻')
                                     for entry in entries])
            select.callback = self.select
            self.add_item(select)
        self.add_button_page(self.to_page, page, pages)
        menu = Button(label='К карточке', emoji='⬅️', row=2, custom_id='buff:menu')
        menu.callback = self.menu
        self.add_item(menu)

    async def update(self, interaction, action):
        await interaction.response.defer(invisible=True)
        async with self.lock:
            if self.is_finished():
                await interaction.followup.send('Это меню уже обновилось.', ephemeral=True)
                return
            await super().interaction_check(interaction)
            await self.answer(interaction, action())
            self.stop()

    async def select(self, interaction):
        await self.update(interaction, lambda: self.servise.collection(self.page, self.history,
                                                                      interaction.data['values'][0]))

    async def back(self, interaction):
        await self.update(interaction, lambda: self.servise.collection(self.page, self.history))

    async def to_page(self, interaction):
        await self.update(interaction, lambda: self.servise.collection(self.parse_page(interaction.custom_id), self.history))

    async def to_detail_page(self, interaction):
        await self.update(interaction, lambda: self.servise.collection(
            self.page, self.history, self.selected, self.parse_page(interaction.custom_id)))

    async def menu(self, interaction: Interaction):
        from app.service.info import InfoService

        def open_menu():
            return InfoService(interaction.user, interaction.guild, user_id=self.servise.logic.user_id,
                               request_id=self.servise.request_id).info()
        await self.update(interaction, open_menu)
