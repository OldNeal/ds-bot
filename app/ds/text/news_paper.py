from discord import Embed

from app.ds.text.base import BaseText


class NewsPaperText(BaseText):
    @classmethod
    def menu(cls):
        return cls.menu_title('📰 Газеты')

    @classmethod
    def listing(cls, mode, value, data, page, max_page):
        titles = {'search': '🔍 Поиск газет', 'all': '📰 Все газеты', 'list': '🗞 Ваши подписки',
                  'editors': '✒️ Газеты редактора', 'for_subscribe': '🔔 Доступные подписки'}
        lines = [f'Найдено: {data.count}']
        if mode == 'search':
            lines.append(f'Запрос: {cls.md(value).escape()}')
        lines.extend(f'{paper.emodzi or "📰"} {cls.md(paper.name).escape()} · `{paper.id}`' for paper in data.news_papers)
        if not data.news_papers:
            lines.append('Газеты не найдены.')
        embed = Embed(title=titles[mode], description='\n'.join(lines)[:4096], color=cls.old_neal_color())
        if max_page > 1:
            embed.set_footer(text=f'Страница {page + 1} из {max_page}')
        return embed

    @classmethod
    def info(cls, paper):
        return Embed(title=f'{paper.emodzi or "📰"} {paper.name}'[:256],
                     description=f'🏷 ID: `{paper.id}`\n👥 Читателей: {paper.reader_counts}', color=cls.old_neal_color())

    @classmethod
    def description(cls, data):
        return Embed(title='🪶 Описание', description=(data.description or 'Описание отсутствует.')[:4096],
                     color=cls.old_neal_color())

    @classmethod
    def readers(cls, data, page, max_page):
        lines = []
        for item in data.readers:
            if item.purpose:
                user = item.purpose
                name = user.name or (user.discord.global_name or user.discord.username if user.discord else None) or str(user.user_id)
                lines.append(f'👤 {cls.md(name).escape()}')
        embed = Embed(title=f'👥 Читатели · {data.name}'[:256],
                      description=(f'Всего: {data.count}\n' + ('\n'.join(lines) or 'Читателей пока нет.'))[:4096],
                      color=cls.old_neal_color())
        if max_page > 1:
            embed.set_footer(text=f'Страница {page + 1} из {max_page}')
        return embed

    @classmethod
    def reader(cls, data):
        user = data.purpose
        if user is None:
            return Embed(title='🗞 Читатель', description='Читатель не найден.', color=cls.old_neal_color())
        name = user.name or (user.discord.global_name or user.discord.username if user.discord else None) or str(user.user_id)
        rank = data.reader.rank_name if data.reader else 'не читатель'
        return Embed(title=f'🗞 {name}'[:256], description=f'🏷 ID OldNeal: `{user.user_id}`\n👤 Роль: {cls.md(rank or "—").escape()}',
                     color=cls.old_neal_color())

    @staticmethod
    def confirmation(action):
        return {'delete': '❓ Удалить газету? Это действие нельзя отменить.',
                'unsubscribe': '❔ Отписаться от газеты?', 'give': '👑 Передать газету этому читателю?'}[action]
