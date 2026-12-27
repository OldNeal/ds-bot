import json
from discord import InputTextStyle
from discord.ui import InputText

from app.ds.modal.base import BaseModal
from app.logic.chat import ChatInputError


class ChatModal(BaseModal):
    def __init__(self, view, mode):
        super().__init__(title='Настройки сервера', service_cls=view.service_cls, ds_id=view.ds_id)
        self.custom_id = f'chat:modal:{mode}:{self.custom_id}'
        self.mode = mode
        self.value = InputText(custom_id='chat:value', label='Минуты (1–10080)' if mode == 'ttl' else 'JSON настроек',
                               value=str(view.data['message_ttl_minutes']) if mode == 'ttl' else json.dumps(view.data, ensure_ascii=False, indent=2),
                               max_length=1000, style=InputTextStyle.short if mode == 'ttl' else InputTextStyle.long)
        self.add_item(self.value)

    async def submit(self, interaction, service):
        try:
            changes = {'message_ttl_minutes': int(self.value.value)} if self.mode == 'ttl' else json.loads(self.value.value)
            if not isinstance(changes, dict): raise ValueError()
        except (ValueError, TypeError):
            raise ChatInputError()
        await self.answer(interaction, await service.save(changes))
