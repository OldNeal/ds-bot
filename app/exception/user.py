from app.exception.base import BotError


class UserInvalidIdError(BotError):
    msg = 'Введите корректный положительный ID'


class UserIdRangeError(BotError):
    msg = 'ID вне допустимого диапазона'


class UserSettingsInvalidJsonError(BotError):
    msg = 'Введите корректное значение в формате JSON'


class UserSettingNumberError(BotError):
    msg = 'Введите число в формате этой настройки'


class UserSettingObjectError(BotError):
    msg = 'Ожидается JSON-объект'


class UserSettingArrayError(BotError):
    msg = 'Ожидается JSON-массив'


class UserSettingDigitsError(BotError):
    msg = 'Введите строку из цифр'


class UserProfileArgumentsError(BotError):
    msg = 'Выберите пользователя или укажите его Discord ID'


class UserAccountNotFoundError(BotError):
    msg = 'Аккаунт OldNeal не найден'


class UserSearchEmptyError(BotError):
    msg = 'Введите значение для поиска'


class UserSettingsFileSizeError(BotError):
    msg = 'Файл настроек должен быть размером до 256 КБ'


class UserSettingsFileEncodingError(BotError):
    msg = 'Сохраните файл настроек в кодировке UTF-8'


class UserSettingsFileReadError(BotError):
    msg = 'Не удалось прочитать вложение. Загрузите файл ещё раз'


class UserSettingsJsonObjectError(BotError):
    msg = 'Ожидается JSON-объект с настройками'


class UserListResponseError(BotError):
    msg = 'Core не вернул страницу пользователей'


class UserDiscordAccountNotFoundError(BotError):
    msg = 'У пользователя Discord нет привязанного аккаунта OldNeal'


class UserTelegramUnlinkPermissionError(BotError):
    msg = 'Можно отвязать Telegram только от своего аккаунта'


class UserTelegramLinkChangedError(BotError):
    msg = 'Привязка Telegram уже изменилась. Откройте /user заново'


class UserTelegramUnlinkResponseError(BotError):
    msg = 'Core отклонил запрос на отвязку Telegram'


class UserSettingsResponseError(BotError):
    msg = 'Core отклонил запрос настроек'


class UserSettingsEditorExpiredError(BotError):
    msg = 'Откройте редактор настроек заново'


class UserSettingUnknownError(BotError):
    msg = 'Неизвестная настройка «{tag}»'


class UserSettingReadOnlyError(BotError):
    msg = 'Настройка «{setting}» доступна только для просмотра'


class UserSettingDependencyError(BotError):
    msg = 'Сначала выполните зависимости настройки «{setting}»'
