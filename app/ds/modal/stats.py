from discord.ui import InputText

from app.ds.modal.base import BaseModal


class StatsSearchModal(BaseModal):
    update_message = True

    def __init__(self, view):
        super().__init__(title='Поиск пути', service_cls=view.service_cls, ds_id=view.ds_id)
        self.query = InputText(label='Название пути', max_length=100)
        self.add_item(self.query)

    async def submit(self, interaction, service):
        value = (self.query.value or '').strip()
        if not value:
            await self.answer(interaction, await service.all())
            return
        await self.answer(interaction, await service.paths(value, 0))
