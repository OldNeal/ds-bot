from discord import Embed
from discord.utils import escape_markdown

from app.ds.text.base import BaseText


class QuestionText(BaseText):
    @staticmethod
    def rating(label, rating):
        return f'\n{label} · {rating.value:.0f}' if rating else ''

    @classmethod
    def quiz(cls, question, answers, rating):
        lines = [escape_markdown(question.body)]
        lines.extend(f'**{i}.** {escape_markdown(a.body)}' for i, a in enumerate(answers, 1))
        embed = Embed(title='🎲 Случайный вопрос', description='\n\n'.join(lines)[:4096])
        embed.set_footer(text='На ответ — 1 минута' + cls.rating('Ваш рейтинг', rating)
                         + cls.rating('Рейтинг вопроса', question.rating))
        return embed

    @classmethod
    def result(cls, data, reason):
        title = reason or (f'✅ Правильно! +{data.activity_points} очков активности'
                           if data.is_correct else '❌ Неправильно')
        lines = [a.body for a in data.question.answers if a.is_correct]
        description = 'Правильный ответ · ' + ', '.join(lines) if lines else ''
        if data.question.description:
            description += '\n' + data.question.description
        description += cls.rating('Ваш рейтинг', data.player_rating)
        description += cls.rating('Рейтинг вопроса', data.question.rating)
        return Embed(title=title, description=description[:4096])

    @staticmethod
    def statistics(stats):
        return (f'Всего ответов · {stats.total}\n✅ Правильные · {stats.correct}\n'
                f'❌ Неправильные · {stats.incorrect}\n🎯 Точность · {stats.accuracy:.1f}%')
