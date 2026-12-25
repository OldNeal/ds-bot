from app.logic.activity import ActivityLogic, MESSAGES_PER_REWARD
from app.service.base import BaseService


class ActivityService(BaseService):
    logic_class: type[ActivityLogic] = ActivityLogic
    logic: ActivityLogic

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
