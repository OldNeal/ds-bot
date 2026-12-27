from discord import Embed

from app.ds.text.base import BaseText


class HistoryEditText(BaseText):
    cancelled = 'Добавление записи отменено.'
    account_missing = 'Не удалось определить аккаунт OldNeal.'
    account_changed = 'Аккаунт изменился. Откройте редактор заново.'
    private_only = 'Команда доступна в личном чате с ботом.'
    invalid_user = 'Укажите положительный ID игрока.'
    invalid_timezone = 'Укажите часовой пояс даты.'
    invalid_sequence = 'Укажите путь и последовательность в формате 1:9 или -.'
    invalid_note = 'Примечание должно содержать от 1 до 1000 символов или -.'

    @classmethod
    def invalid_input(cls, error):
        return f'Некорректные данные: {error}. Дата должна содержать часовой пояс; последовательности укажите как 1:9 или -.'

    @classmethod
    def confirmation(cls, user_id, body):
        def sequence(value):
            return f'{value.path_id}:{value.number}' if value else 'смертный'

        note = str(cls.md(body.note or '—').escape()).replace('@', '@\u200b')
        description = (
            f'Игрок: #{user_id}\nДата: {body.occurred_at}\n'
            f'Было: {sequence(body.old)}\nСтало: {sequence(body.new)}\n'
            f'Примечание: {note}'
        )
        return Embed(title='📜 Подтвердите запись истории', description=description, color=cls.old_neal_color())

    @classmethod
    def added(cls, record_id):
        return f'✅ Запись истории #{record_id} добавлена.'
