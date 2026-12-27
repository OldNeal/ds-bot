from app.logic.activity import ActivityLogic, MESSAGES_PER_REWARD
from app.service.main import BotService
from app.ds.text.activity import ActivityText
from app.exception.base import PermissionError
from app.exception.user import UserAccountNotFoundError
from app.validate.ds import Answer


class ActivityService(BotService):
    text = ActivityText
    logic_class: type[ActivityLogic] = ActivityLogic
    logic: ActivityLogic

    async def limits(self) -> Answer:
        data = await self.logic.limits()
        return Answer(embed=self.text.limits(data), ephemeral=True)

    async def reset(self, member=None, *, everyone=False, confirm=True) -> Answer:
        if not confirm:
            return Answer(content=self.text.cancelled, ephemeral=True)
        if not self.ds_id_in_admins:
            raise PermissionError()
        target = None
        if not everyone:
            target = self.logic.user_id if member is None else await self.logic.store.user.get_user_id_by_ds_id(member.id)
            if target is None:
                raise UserAccountNotFoundError()
        data = await self.logic.reset(target)
        return Answer(content=self.text.reset(data, everyone), ephemeral=True)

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
