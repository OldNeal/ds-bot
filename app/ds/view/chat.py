import json
from discord import ButtonStyle, InputTextStyle
from discord.ui import Button, InputText
from app.ds.modal.base import BaseModal
from app.ds.view.base import BaseView
from app.logic.chat import ChatInputError


class ChatModal(BaseModal):
    def __init__(self, view, mode):
        super().__init__(title='Настройки сервера', service_cls=view.service_cls, ds_id=view.ds_id)
        self.mode = mode
        self.value = InputText(label='Минуты (1–10080)' if mode == 'ttl' else 'JSON настроек',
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


class ChatView(BaseView):
    def button(self, label, action, row=0, style=ButtonStyle.secondary):
        button = Button(label=label, custom_id=f'chat:{action}', row=row, style=style)
        async def callback(interaction): await self.dispatch(interaction, action)
        button.callback = callback
        self.add_item(button)

    def add_items(self, screen, data=None, confirm=False):
        self.screen, self.data, self.confirm = screen, data, confirm
        if screen == 'menu':
            self.button('⚙️ Настройки сервера', 'settings')
            self.button('🗑 Удалить данные', 'delete')
            self.button('↩️ В главное меню', 'home', 1)
        elif screen == 'delete':
            self.button('🗑 Удалить', 'delete_confirm', style=ButtonStyle.danger)
            self.button('Отмена', 'menu')
        elif confirm:
            self.button('✅ Сбросить', 'reset_confirm', style=ButtonStyle.danger)
            self.button('Отмена', 'settings')
        else:
            self.button('👥 Доступ', 'role')
            self.button('⏱ Автоудаление', 'toggle')
            self.button('⌛ Срок', 'ttl')
            self.button('🧾 JSON', 'json', 1)
            self.button('🔩 Сбросить', 'reset', 1)
            self.button('↩️ К серверу', 'menu', 1)

    async def dispatch(self, interaction, action):
        service = self.servise
        if action == 'home':
            from app.service.menu import MenuService
            return await self.answer(interaction, MenuService(interaction.user, interaction.guild).menu())
        if action in ('ttl', 'json'):
            await service.check_access()
            return await interaction.response.send_modal(ChatModal(self, action))
        if action == 'role':
            roles = ('admin', 'owner', 'member')
            result = service.save({'redact_setting': roles[(roles.index(self.data['redact_setting']) + 1) % len(roles)]})
        elif action == 'toggle': result = service.save({'auto_delete_messages': not self.data['auto_delete_messages']})
        elif action == 'delete': result = service.delete()
        elif action == 'delete_confirm': result = service.delete(True)
        elif action == 'reset': result = service.show_settings(confirm=True)
        elif action == 'reset_confirm': result = service.reset()
        elif action == 'settings': result = service.show_settings()
        else: result = getattr(service, action)()
        return await self.answer(interaction, result)
