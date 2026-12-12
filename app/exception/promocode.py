from app.exception.base import BotError


class PromoCodeInputError(BotError):
    msg = 'Код не должен быть пустым или содержать пробелы.'
