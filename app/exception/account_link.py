from app.exception.base import BotError


class AccountLinkArgumentsError(BotError):
    msg = 'Укажите что-то одно: ID заявки или Telegram ID'


class AccountLinkTelegramIdError(BotError):
    msg = 'Введите Telegram ID числом больше нуля'


class AccountLinkRequestIdError(BotError):
    msg = 'Скопируйте ID заявки целиком из сообщения бота'


class AccountLinkCodeFormatError(BotError):
    msg = 'Введите 8 цифр из сообщения бота в Telegram'


class AccountLinkDiscordAccountError(BotError):
    msg = 'Ваш аккаунт OldNeal не найден'


class AccountLinkResponseError(BotError):
    msg = 'Не удалось получить заявку. Откройте её заново через /link'


class AccountLinkSettingsResponseError(BotError):
    msg = 'Не удалось получить настройки. Откройте /settings заново'
