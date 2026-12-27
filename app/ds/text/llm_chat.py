from app.ds.text.base import BaseText


class LLMChatText(BaseText):
    unavailable = '⚠️ Старый Нил не ответил. Попробуйте ещё раз.'
    stopped = '✅ Диалог завершён. Начать новый можно командой `/ai`.'
    invalid = '⚠️ Введите сообщение длиной от 1 до 2000 символов.'

    @classmethod
    def prompt(cls):
        return cls.menu_title(
            '🤖 Старый Нил',
            'Нажмите «Задать вопрос». На сервере также можно обратиться к Старому Нилу по имени '
            'или ответить на его сообщение.',
        )

    @classmethod
    def limit(cls, data):
        if data.unlimited:
            description = '♾️ У вас нет ограничения на количество ответов.'
        else:
            description = (
                f'Использовано: **{data.used} из {data.limit}**\nОсталось: **{data.remaining}**\n\n'
                'Лимит обновляется в полночь по Москве. Чтобы получить ещё один ответ сегодня, '
                'купите билет Старого Нила в магазине и используйте его в инвентаре.'
            )
        return cls.panel('📊 Лимит ответов ИИ', description)

    @classmethod
    def response(cls, content, help_only):
        return cls.panel('❔ Помощь по командам' if help_only else '🤖 Старый Нил', content)
