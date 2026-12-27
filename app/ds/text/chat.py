from app.ds.text.base import BaseText


class ChatText(BaseText):
    @classmethod
    def menu(cls):
        return cls.menu_title('💬 Сервер')

    @classmethod
    def card(cls, guild):
        return cls.panel(f'💬 {guild.name}', f'🆔 ID Discord: `{guild.id}`')

    @classmethod
    def settings(cls, guild, data, confirm=False):
        roles = {'member': 'Все участники', 'admin': 'Администраторы', 'owner': 'Владелец'}
        text = (f'Сервер: {cls.md(guild.name).escape()}\n🆔 ID Discord: `{guild.id}`\n'
                f'👥 Кто меняет настройки: {roles[data["redact_setting"]]}\n'
                f'⏱ Автоудаление ответов: {"включено" if data["auto_delete_messages"] else "выключено"}\n'
                f'⌛ Срок: {data["message_ttl_minutes"]} мин.')
        if confirm:
            text += '\n\nВернуть настройки по умолчанию?'
        return cls.panel('⚙️ Настройки сервера', text)

    @staticmethod
    def delete_confirm():
        return '🗑 Удалить сохранённые настройки сервера?'
