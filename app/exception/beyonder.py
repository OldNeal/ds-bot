from app.exception.base import BotError


class BeyonderActorNotFoundError(BotError):
    msg = 'Не удалось определить ваш ID OldNeal.'


class BeyonderDiscordUserNotFoundError(BotError):
    msg = 'Игрок с этим Discord ID не найден в OldNeal.'


class BeyonderMultipleTargetsError(BotError):
    msg = 'Укажите игрока одним способом.'


class BeyonderInvalidTargetError(BotError):
    msg = 'Укажите корректный Discord ID или ID OldNeal.'


class BeyonderInvalidPointsError(BotError):
    msg = 'Введите положительное целое число очков.'


class BeyonderPathNotFoundError(BotError):
    msg = 'Не удалось определить путь потустороннего.'


class BeyonderNoPathError(BotError):
    msg = 'У игрока нет пути потустороннего.'


class BeyonderInvalidDurationError(BotError):
    msg = 'Укажите длительность в формате +2d5h или -30m.'


class BeyonderDurationOverflowError(BotError):
    msg = 'Слишком большая длительность.'


class BeyonderInvalidDateError(BotError):
    msg = 'Укажите дату в формате ДД.ММ.ГГГГ ЧЧ:ММ по Москве.'
