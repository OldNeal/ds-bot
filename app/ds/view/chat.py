from functools import partial

from discord import ButtonStyle

from app.ds.modal.chat import ChatModal
from app.ds.view.base import BaseView


class ChatView(BaseView):
    def button(self, label, action, emoji, row=0, style=ButtonStyle.secondary):
        self.add_control(f'chat:{action}', label, partial(self.dispatch, action=action),
                         emoji=emoji, row=row, style=style)

    def add_items(self, screen, data=None, confirm=False):
        self.screen, self.data, self.confirm = screen, data, confirm
        if screen == 'menu':
            self.button('Настройки сервера', 'settings', '⚙️')
            self.button('Удалить настройки', 'delete', '🗑️', style=ButtonStyle.danger)
            self.button('В главное меню', 'home', '↩️', 1)
        elif screen == 'delete' or confirm:
            action, back = ('delete_confirm', 'menu') if screen == 'delete' else ('reset_confirm', 'settings')
            self.add_confirmation(
                f'chat:{action}', partial(self.dispatch, action=action), partial(self.dispatch, action=back),
                danger=True,
            )
        else:
            self.button('Доступ', 'role', '👥')
            self.button('Автоудаление', 'toggle', '⏱')
            self.button('Срок хранения', 'ttl', '⌛')
            self.button('Изменить JSON', 'json', '📝', 1)
            self.button('Сбросить всё', 'reset', '🔄', 1)
            self.button('Назад', 'menu', '↩️', 1)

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
        elif action == 'toggle':
            result = service.save({'auto_delete_messages': not self.data['auto_delete_messages']})
        elif action == 'delete':
            result = service.delete()
        elif action == 'delete_confirm':
            result = service.delete(True)
        elif action == 'reset':
            result = service.show_settings(confirm=True)
        elif action == 'reset_confirm':
            result = service.reset()
        elif action == 'settings':
            result = service.show_settings()
        else:
            result = getattr(service, action)()
        return await self.answer(interaction, result)
