from app.ds.text.base import BaseText


class ActivityText(BaseText):
    cancelled = '❌ Сброс отменён.'

    @classmethod
    def limits(cls, data):
        return cls.panel('⚡ Лимиты активности', (
            f'Получено за день: **{data.used} из {data.limit}**\n'
            f'Осталось: **{data.remaining}**\nОчков за сообщение: {data.points_per_message}'
        ))

    @staticmethod
    def reset(data, everyone):
        if everyone:
            return f'✅ Лимиты активности сброшены. Игроков: {data.deleted}.'
        return '✅ Лимит активности сброшен.'
