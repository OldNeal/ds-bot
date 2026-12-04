from app.exception.base import BotError


class InfoUserNotFoundError(BotError):
    msg = 'Игрок не зарегистрирован в OldNeal'
