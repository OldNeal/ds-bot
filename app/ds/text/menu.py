from app.ds.text.base import BaseText


class MenuText(BaseText):
    @staticmethod
    def menu() -> str:
        return '🧭 Главное меню'
