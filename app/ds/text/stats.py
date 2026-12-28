from datetime import date

from discord import Embed

from app.core.schemas import AnswerLeaderboard, LeaderboardEntry
from app.ds.text.base import BaseText
from app.validate.stats import LeaderboardKind


LEADERBOARD_TITLES: dict[LeaderboardKind, str] = {
    'orgs': '🤝 Самые активные организации',
    'streak': '🔥 Серии активности',
    'authors': '🪶 Авторы недели',
    'questions': '🧩 Самые сложные вопросы',
    'quiz_rating': '🧠 Рейтинг игроков викторины',
    'messages': '💬 Сообщения',
    'message_points': '💬 Очки за сообщения',
    'answer_points': '✅ Очки за ответы',
    'question_author_points': '🪶 Очки за авторство вопросов',
    'activity_points': '⚡ Текущие очки действия',
    'total_points': '🏅 Всего очков активности',
    'questions_created': '📝 Созданные вопросы',
    'answers_overall.total': '❔ Всего ответов',
    'answers_overall.correct': '✅ Правильные ответы',
    'answers_overall.incorrect': '❌ Неправильные ответы',
    'answers_overall.longest_streak': '🎯 Рекорд серии правильных ответов',
    'longest_activity_streak': '🔥 Рекорд серии активности',
    'achievement_points_earned': '🏆 Заработанные очки достижений',
}

LEADERBOARD_RULES: dict[LeaderboardKind, str] = {
    'orgs': 'Доля участников с тремя активными днями за неделю. В составе должно быть от пяти участников.',
    'streak': 'Активные дни подряд. Считаются серии, продолжающиеся сегодня или со вчерашнего дня.',
    'authors': 'Число разных игроков, ответивших на вопросы автора за неделю.',
    'questions': 'Вопросы по рейтингу сложности Glicko-2. Начальный рейтинг — 1000.',
    'quiz_rating': 'Игроки по рейтингу викторины Glicko-2. Начальный рейтинг — 1000.',
    'messages': 'Количество сообщений за всё время.',
    'message_points': 'Очки активности за сообщения за всё время.',
    'answer_points': 'Очки активности за ответы за всё время.',
    'question_author_points': 'Очки активности за авторство вопросов за всё время.',
    'activity_points': 'Текущее количество очков действия в инвентаре.',
    'total_points': 'Сумма очков активности за сообщения, ответы и авторство вопросов.',
    'questions_created': 'Количество созданных вопросов за всё время.',
    'answers_overall.total': 'Количество ответов за всё время.',
    'answers_overall.correct': 'Количество правильных ответов за всё время.',
    'answers_overall.incorrect': 'Количество неправильных ответов за всё время.',
    'answers_overall.longest_streak': 'Самая длинная серия правильных ответов за всё время.',
    'longest_activity_streak': 'Самая длинная серия активных дней за всё время.',
    'achievement_points_earned': 'Количество заработанных очков достижений за всё время.',
}


def number(value: float) -> str:
    if 0 < value < 0.01:
        return 'меньше 0,01'
    return f'{value:.2f}'.rstrip('0').rstrip('.').replace('.', ',')


class StatsText(BaseText):
    leaderboards = '🏆 Выберите рейтинг'
    sequences = '🧪 Выберите последовательность'

    @classmethod
    def all(cls, data):
        lines = (
            ('👥 Всего пользователей', data.users),
            ('📱 Телеграм-пользователей', data.tg_users),
            ('🎮 Discord-пользователей', data.ds_users),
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
            f'{label}: {value}' for label, value in lines if value is not None
        ), color=cls.old_neal_color())

    @classmethod
    def leaderboard_line(cls, kind: LeaderboardKind, entry: LeaderboardEntry) -> str:
        name = ' '.join(entry.name.split()) or f'#{entry.entity_id}'
        if len(name) > 160:
            name = f'{name[:159]}…'
        score = number(entry.score)
        if kind == 'orgs':
            score += '%'
            if entry.count is not None and entry.total is not None:
                score += f' ({entry.count}/{entry.total})'
        elif kind == 'streak':
            score += ' дн.'
            if entry.count is not None:
                score += f' (рекорд {entry.count})'
        return f'{entry.rank}. {cls.md(name).escape(ignore_links=False)} — {score}'

    @classmethod
    def leaderboard(cls, kind: LeaderboardKind, data: AnswerLeaderboard) -> Embed:
        lines = [LEADERBOARD_RULES[kind]]
        if data.period_start and data.period_end:
            start = date.fromisoformat(data.period_start)
            end = date.fromisoformat(data.period_end)
            lines.append(f'📅 {start:%d.%m}–{end:%d.%m.%Y} · МСК')
        lines.append('')
        lines.extend(cls.leaderboard_line(kind, entry) for entry in data.entries)
        if not data.entries:
            lines.append('Пока нет данных для рейтинга.')
        embed = Embed(title=LEADERBOARD_TITLES[kind], description='\n'.join(lines), color=cls.old_neal_color())
        if data.personal is not None:
            label = 'Место вашей организации' if kind == 'orgs' else 'Ваше место'
            personal = cls.leaderboard_line(kind, data.personal)
            if data.gap is not None:
                unit = {'orgs': ' п. п.', 'streak': ' дн.', 'authors': ' чел.',
                        'longest_activity_streak': ' дн.'}.get(kind, '')
                personal += f'\nДо следующей позиции · {number(data.gap)}{unit}'
            embed.add_field(name=label, value=personal, inline=False)
        return embed

    @classmethod
    def search(cls, value, count, page, max_page):
        query = cls.md(value).escape()
        if not count:
            return f'❌ По запросу «{query}» ничего не найдено'
        return f'🔎 По запросу «{query}» найдено путей: {count} · Страница {page + 1}/{max_page}'

    @classmethod
    def sequence_beyonders(cls, sequence, data):
        label = 'Великие Древние' if sequence == -1 else f'Последовательность {sequence}'
        description = f'🧪 Потусторонних: {data.count}'
        if not data.beyonders:
            description += '\nПотусторонних на этой последовательности пока нет.'
        return Embed(title=f'📊 {label}', description=description, color=cls.old_neal_color())
