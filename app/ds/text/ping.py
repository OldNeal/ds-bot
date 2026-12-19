from app.ds.text.base import BaseText


class PingText(BaseText):
    @staticmethod
    def render(core: int | None, discord: int | None) -> str:
        def display(value):
            return f'{value} мс' if value is not None else 'нет ответа'

        return f'🏓 Задержка\nDiscord: {display(discord)}\nCore: {display(core)}'
