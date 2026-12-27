from discord import InputTextStyle
from discord.ui import InputText

from app.ds.modal.base import BaseModal


class AskModal(BaseModal):
    ephemeral = True

    def __init__(self, service_cls, ds_id, help_only):
        super().__init__(title='Спросить Старого Нила', service_cls=service_cls, ds_id=ds_id)
        self.help_only = help_only
        self.prompt = InputText(label='Ваш вопрос', style=InputTextStyle.long, max_length=2000)
        self.add_item(self.prompt)

    async def submit(self, interaction, service):
        await self.answer(interaction, await service.ask(interaction, self.prompt.value, self.help_only))
