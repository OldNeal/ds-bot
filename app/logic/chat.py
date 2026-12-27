from app.exception.base import BotError
from app.logic.base import BaseLogic
from app.logic.utils import class_decor


class ChatUnavailableError(BotError):
    msg = '💬 Настройки сервера недоступны в личных сообщениях.'


class ChatAccessError(BotError):
    msg = '⛔ У вас нет доступа к настройкам сервера.'


class ChatInputError(BotError):
    msg = '⚠️ Некорректные настройки. Проверьте значения и попробуйте снова.'


@class_decor
class ChatLogic(BaseLogic):
    async def settings(self, guild_id):
        return await self.store.chat.get(guild_id)

    async def save(self, guild_id, changes):
        if set(changes) - {'redact_setting', 'auto_delete_messages', 'message_ttl_minutes'}:
            raise ChatInputError()
        if 'redact_setting' in changes and changes['redact_setting'] not in ('member', 'admin', 'owner'):
            raise ChatInputError()
        if 'auto_delete_messages' in changes and type(changes['auto_delete_messages']) is not bool:
            raise ChatInputError()
        if 'message_ttl_minutes' in changes and (type(changes['message_ttl_minutes']) is not int or not 1 <= changes['message_ttl_minutes'] <= 10080):
            raise ChatInputError()
        if changes:
            await self.store.chat.set(guild_id, changes)

    async def delete(self, guild_id):
        await self.store.chat.delete(guild_id)
