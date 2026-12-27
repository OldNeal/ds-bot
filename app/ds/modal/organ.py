from discord.ui import InputText

from app.ds.modal.base import BaseModal


class OrganModal(BaseModal):
    update_message = True

    def __init__(self, view, action, label, args=(), limit=100):
        super().__init__(title=label, service_cls=view.service_cls, ds_id=view.ds_id)
        self.action, self.args = action, args
        if action == 'announcement':
            self.update_message = False
            self.ephemeral = True
        self.value = InputText(label=label, max_length=limit)
        self.add_item(self.value)

    async def submit(self, interaction, service):
        answer = await getattr(service, self.action)(*self.args, self.value.value.strip())
        await self.answer(interaction, answer)
