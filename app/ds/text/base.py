from discord import Embed

from app.ds.text.utils import TextMD


class BaseText:
    md = TextMD

    @staticmethod
    def old_neal_color() -> int:
        return 0xFFBB00

    @staticmethod
    def menu_title(title: str, prompt: str = 'Выберите действие.') -> str:
        return f'**{title}**\n{prompt}'

    @classmethod
    def panel(cls, title: str, description: str) -> Embed:
        return Embed(title=title[:256], description=description[:4096], color=cls.old_neal_color())

