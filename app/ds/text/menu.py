from app.ds.text.base import BaseText


class MenuText(BaseText):
    @classmethod
    def menu(cls) -> str:
        return cls.menu_title('🧭 Главное меню', 'Выберите раздел.')

    @classmethod
    def wiki(cls) -> str:
        return cls.menu_title('📚 Вики', 'Выберите раздел.')
