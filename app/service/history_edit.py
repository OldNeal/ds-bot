from datetime import datetime

from app.core.schemas import AdvancementSequenceInput, CreateAdvancement
from app.ds.buttons.history_edit import HistoryEditIKB
from app.ds.text.history_edit import HistoryEditText
from app.exception.base import CoreError, PermissionError
from app.logic.history_edit import HistoryEditLogic
from app.service.main import BotService
from app.validate.ds import Answer


def parse_history(user, date, old, new, note):
    try:
        user_id = int(user.strip())
        if not 0 < user_id <= 2147483647:
            raise ValueError(HistoryEditText.invalid_user)
        occurred = datetime.fromisoformat(date.strip().replace('Z', '+00:00'))
        if occurred.tzinfo is None or occurred.utcoffset() is None:
            raise ValueError(HistoryEditText.invalid_timezone)

        def sequence(raw):
            raw = raw.strip()
            if raw == '-':
                return None
            path, number = map(int, raw.split(':'))
            if not 0 < path <= 2147483647 or not -1 <= number <= 9:
                raise ValueError(HistoryEditText.invalid_sequence)
            return AdvancementSequenceInput(path_id=path, number=number)

        old_seq, new_seq = sequence(old), sequence(new)
        note = note.strip()
        if note == '-':
            note = None
        elif not note or len(note) > 1000:
            raise ValueError(HistoryEditText.invalid_note)
        return user_id, CreateAdvancement(occurred_at=occurred.isoformat(), old=old_seq, new=new_seq, note=note)
    except (ValueError, OverflowError) as error:
        raise CoreError(HistoryEditText.invalid_input(error)) from None


class HistoryEditService(BotService):
    logic_class = HistoryEditLogic
    text = HistoryEditText
    ikb_cls = HistoryEditIKB

    def guard(self):
        if not self.ds_id_in_admins:
            raise PermissionError()
        if self.guild is not None:
            raise CoreError(self.text.private_only)
        if self.logic.user_id is None:
            raise CoreError(self.text.account_missing)

    async def prepare(self, user, date, old, new, note):
        self.guard()
        user_id, body = parse_history(user, date, old, new, note)
        return Answer(
            embed=self.text.confirmation(user_id, body),
            view=self.IKB.confirmation(user_id, body, self.logic.user_id),
            ephemeral=True,
        )

    async def create(self, user_id, body, actor_id):
        self.guard()
        if self.logic.user_id != actor_id:
            raise CoreError(self.text.account_changed)
        result = await self.logic.create(user_id, body)
        return Answer(content=self.text.added(result.id), ephemeral=True)
