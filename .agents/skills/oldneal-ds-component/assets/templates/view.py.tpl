from discord import Interaction
from discord.ui import Button

from app.ds.view.base import BaseView


class FeatureView(BaseView):
    def add_items(self, **kwargs):
        refresh = Button(label='Обновить', custom_id='feature:refresh')
        refresh.callback = self.refresh
        self.add_item(refresh)

    async def refresh(self, interaction: Interaction):
        await self.answer(interaction, self.servise.show())
