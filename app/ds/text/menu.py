from app.ds.text.base import BaseText


class MenuText(BaseText):
    @staticmethod
    def menu() -> str:
        return '**🧭 Главное меню**\nВыберите раздел. Кнопки в нижнем ряду пока недоступны.'

    @staticmethod
    def wiki() -> str:
        return '**📚 Вики**\nВыберите, что хотите посмотреть.'
