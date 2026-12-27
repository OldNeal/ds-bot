from app.logic.activity import ActivityLogic, MESSAGES_PER_REWARD
from app.service.base import BaseService
from app.exception.base import PermissionError
from app.exception.user import UserAccountNotFoundError
from app.validate.ds import Answer


class ActivityService(BaseService):
    logic_class: type[ActivityLogic] = ActivityLogic
    logic: ActivityLogic

    async def limits(self):
        data = await self.logic.limits()
        return Answer(content=(
            f'**⚡ Лимиты активности**\nПолучено · {data.used} / {data.limit}\n'
            f'Осталось · {data.remaining}\nОчков за сообщение · {data.points_per_message}'
        ), ephemeral=True)

    async def reset(self, member=None, *, everyone=False):
        if not self.ds_id_in_admins:
            raise PermissionError()
        target = None
        if not everyone:
            target = self.logic.user_id if member is None else await self.logic.store.user.get_user_id_by_ds_id(member.id)
            if target is None:
                raise UserAccountNotFoundError()
        data = await self.logic.reset(target)
        return f'✅ Сброшено лимитов · {data.deleted}' if everyone else '✅ Лимит активности сброшен.'

    async def record_message(self, text: str) -> None:
        try:
            count = await self.logic.count_message(text)
            if count is not None and count >= MESSAGES_PER_REWARD:
                await self.logic.reward_messages(self.user, self.guild)
        except Exception:
            self.botlog.logger.exception('Не удалось обработать активность Discord в текстовом канале')

    async def record_voice(self, minutes: int, *, flush: bool = False) -> None:
        try:
            await self.logic.reward_voice(self.user, self.guild, minutes, flush=flush)
        except Exception:
            self.botlog.logger.exception('Не удалось начислить награду за голосовую активность Discord')
