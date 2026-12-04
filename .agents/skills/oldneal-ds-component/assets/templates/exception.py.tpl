from app.exception.base import BotError


class FeatureNotFoundError(BotError):
    msg = 'Запись не найдена'
