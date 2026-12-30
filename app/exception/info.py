from app.exception.base import BotError


class InfoUserNotFoundError(BotError):
    msg = 'Игрок не найден'


class InfoPhotoError(BotError):
    msg = 'Не удалось создать фото-карточку. Попробуйте позже.'
