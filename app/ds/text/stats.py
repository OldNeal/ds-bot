from discord import Embed

from app.ds.text.base import BaseText


class StatsText(BaseText):
    @classmethod
    def all(cls, data):
        lines = (
            ('👥 Всего пользователей', data.users),
            ('📱 Телеграм-пользователей', data.tg_users),
            ('🧪 Всего потусторонних', data.beyonders),
            ('🎗️ Всего путей', data.paths),
            ('🏵️ Всего ВД', data.gas),
            ('🎎 Всего участников', data.members),
            ('🏛️ Всего организаций', data.organs),
            ('❔ Всего вопросов', data.questions),
            ('📰 Всего газет', data.news_papers),
            ('✨ Заработано очков активности', data.activity_points_all_time),
        )
        return Embed(title='📊 Общая статистика', description='\n'.join(
            f'{label}: {value}' for label, value in lines
        ), color=cls.old_neal_color())

    @classmethod
    def search(cls, value, count, page, max_page):
        query = cls.md(value).escape()
        if not count:
            return f'❌ По запросу «{query}» ничего не найдено'
        return f'🔎 По запросу «{query}» найдено путей: {count} · Страница {page + 1}/{max_page}'
