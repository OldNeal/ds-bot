from app.ds.text.base import BaseText


class QuestionText(BaseText):
    already_active = '⚠️ Сначала ответьте на текущий вопрос или откажитесь от него.'
    closed = '⏳ Вопрос уже закрыт.'
    leave_prompt = 'Отказаться от ответа? Отказ засчитается как неправильный ответ.'
    declined = '❌ Вы отказались от ответа'
    timeout = '⏳ Время вышло'

    @classmethod
    def menu(cls):
        return cls.menu_title('📯 Викторина', 'Отвечайте на вопросы и получайте очки активности.')

    @staticmethod
    def rating(label, rating):
        return f'\n{label}: {rating.value:.0f}' if rating else ''

    @classmethod
    def quiz(cls, question, answers, rating):
        lines = [cls.md(question.body).escape()]
        lines.extend(f'**{i}.** {cls.md(answer.body).escape()}' for i, answer in enumerate(answers, 1))
        embed = cls.panel('🎲 Случайный вопрос', '\n\n'.join(lines))
        embed.set_footer(text='На ответ — 1 минута' + cls.rating('Ваш рейтинг', rating)
                         + cls.rating('Рейтинг вопроса', question.rating))
        return embed

    @classmethod
    def result(cls, data, reason):
        title = reason or ('✅ Правильно!' if data.is_correct else '❌ Неправильно')
        lines = []
        if data.is_correct:
            lines.append(f'⚡ Очки активности: **+{data.activity_points}**')
        correct = [cls.md(a.body).escape() for a in data.question.answers if a.is_correct]
        if correct:
            lines.append('Правильный ответ: ' + ', '.join(correct))
        if data.question.description:
            lines.append(cls.md(data.question.description).escape())
        ratings = cls.rating('Ваш рейтинг', data.player_rating) + cls.rating('Рейтинг вопроса', data.question.rating)
        return cls.panel(title, ('\n'.join(lines) + ratings).strip())

    @staticmethod
    def statistics(stats):
        return (f'Всего ответов: **{stats.total}**\n✅ Правильные: {stats.correct}\n'
                f'❌ Неправильные: {stats.incorrect}\n🎯 Точность: {stats.accuracy:.1f}%')

    @classmethod
    def player_stats(cls, data):
        return cls.panel('📊 Моя статистика', cls.statistics(data.statistics) + cls.rating('📈 Ваш рейтинг', data.rating))

    @classmethod
    def limits(cls, data):
        return cls.panel('⚡ Лимиты ответов', (
            f'Использовано: **{data.used} из {data.limit}**\nОсталось: **{data.remaining}**\n\n'
            f'Награда за правильный ответ: **{data.correct_answer_reward} очков активности**.\n\n'
            'Лимит обновляется каждый день.'
        ))

    @classmethod
    def mine(cls, data):
        lines = [f'**{i}.** {cls.md(q.body[:300]).escape()}' for i, q in enumerate(data.questions, 1)]
        return cls.panel(f'📝 Мои вопросы ({data.count})', '\n'.join(lines) or 'У вас пока нет вопросов.')

    @classmethod
    def detail(cls, question, data):
        lines = [cls.statistics(data.statistics), '']
        for answer in data.answers:
            icon = '✅' if answer.is_correct else '▫️'
            lines.append(f'{icon} {cls.md(answer.body).escape()} — {answer.count}')
        return cls.panel(question.body, '\n'.join(lines))
