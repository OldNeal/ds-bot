from app.exception.base import BotError


class InfoUserNotFoundError(BotError):
    msg = 'Игрок не зарегистрирован в OldNeal'


class InfoPhotoError(BotError):
    msg = 'Не удалось создать фото-карточку. Попробуйте позже.'
