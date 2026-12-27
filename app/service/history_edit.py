from datetime import datetime

from app.core.schemas import AdvancementSequenceInput, CreateAdvancement
from app.exception.base import CoreError, PermissionError
from app.logic.history_edit import HistoryEditLogic
from app.service.base import BaseService
from app.validate.ds import Answer


def parse_history(user, date, old, new, note):
    try:
        user_id = int(user.strip())
        if not 0 < user_id <= 2147483647:
            raise ValueError('Укажите положительный ID игрока.')
        occurred = datetime.fromisoformat(date.strip().replace('Z', '+00:00'))
        if occurred.tzinfo is None or occurred.utcoffset() is None:
            raise ValueError('Укажите часовой пояс даты.')

        def sequence(raw):
            raw = raw.strip()
            if raw == '-':
                return None
            path, number = map(int, raw.split(':'))
            if not 0 < path <= 2147483647 or not -1 <= number <= 9:
                raise ValueError('Укажите путь и последовательность в формате 1:9 или -.')
            return AdvancementSequenceInput(path_id=path, number=number)

        old_seq, new_seq = sequence(old), sequence(new)
        note = note.strip()
        if note == '-':
            note = None
        elif not note or len(note) > 1000:
            raise ValueError('Примечание должно содержать от 1 до 1000 символов или -.')
        return user_id, CreateAdvancement(occurred_at=occurred.isoformat(), old=old_seq, new=new_seq, note=note)
    except (ValueError, OverflowError) as error:
        raise CoreError(f'Некорректные данные: {error}. Дата должна содержать часовой пояс; последовательности укажите как 1:9 или -.') from None


class HistoryEditService(BaseService):
    logic_class = HistoryEditLogic

    def guard(self):
        if not self.ds_id_in_admins:
            raise PermissionError()
        if self.guild is not None:
            raise CoreError('Команда доступна в личном чате с ботом.')
        if self.logic.user_id is None:
            raise CoreError('Не удалось определить аккаунт OldNeal.')

    async def prepare(self, user, date, old, new, note):
        from app.ds.view.history_edit import HistoryEditConfirmView
        self.guard()
        user_id, body = parse_history(user, date, old, new, note)
        def label(seq):
            return f'{seq.path_id}:{seq.number}' if seq else 'смертный'
        # A code block prevents supplied text from mentioning other Discord users.
        safe_note = (body.note or '—').replace('`', 'ˋ').replace('@', '@\u200b')
        content = (f'Подтвердите добавление записи:\nИгрок: {user_id}\nДата: {body.occurred_at}\n'
                   f'Было: {label(body.old)}\nСтало: {label(body.new)}\nПримечание:\n```{safe_note}```')
        return Answer(content=content, view=HistoryEditConfirmView(
            self.__class__, self.ds_id, user_id=user_id, body=body, actor_id=self.logic.user_id), ephemeral=True)

    async def create(self, user_id, body, actor_id):
        self.guard()
        if self.logic.user_id != actor_id:
            raise CoreError('Аккаунт изменился. Откройте редактор заново.')
        result = await self.logic.create(user_id, body)
        return Answer(content=f'✅ Запись истории добавлена: {result.id}.', ephemeral=True)
