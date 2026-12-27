import json
import unicodedata

from discord import Guild, Member, User

from app.core.schemas import AnswerActivityPoints, BaseExceptionResponse, HTTPValidationError
from app.exception.base import CoreError
from app.logic.base import BaseLogic
from app.logic.utils import class_decor


MESSAGES_PER_REWARD = 10
VOICE_MINUTES_PER_REWARD = 10
COOLDOWN_SECONDS = 60
HISTORY_SIZE = 20
HISTORY_TTL_SECONDS = 90
DUPLICATE_SIMILARITY = 0.7
MIN_UNIQUE_GRAMS = 3
ACTIVITY_LIMIT_STATUS = 480


def message_ngrams(text: str) -> set[str]:
    normalized = unicodedata.normalize('NFKC', text).casefold()
    cleaned = ''.join(
        char
        if char.isalnum() or unicodedata.category(char).startswith('M') or char.isspace()
        else ' '
        for char in normalized
    )
    cleaned = ' '.join(cleaned.split())
    # Как в Telegram, используем биграммы для письменностей без пробелов.
    gram_size = 2 if any(
        unicodedata.name(char, '').startswith((
            'CJK UNIFIED IDEOGRAPH', 'CJK COMPATIBILITY IDEOGRAPH',
            'HIRAGANA', 'KATAKANA', 'HANGUL', 'THAI', 'LAO', 'KHMER',
        ))
        for char in cleaned
    ) else 3
    return {cleaned[index:index + gram_size] for index in range(len(cleaned) - gram_size + 1)}


@class_decor
class ActivityLogic(BaseLogic):
    async def limits(self):
        return await self.client.activity_points_limit()

    async def reset(self, user_id):
        if user_id is None:
            return await self.client.activity_points_limit_reset_global(headers={'is_admin': 'true'})
        return await self.client.activity_points_limit_reset(user_id, headers={'is_admin': 'true'})

    async def count_message(self, text: str) -> int | None:
        grams = message_ngrams(text)
        if len(grams) < MIN_UNIQUE_GRAMS:
            return None

        rejected = await self.store.activity.check_and_update(
            self.ds_id,
            json.dumps(sorted(grams), ensure_ascii=False),
            COOLDOWN_SECONDS,
            HISTORY_SIZE,
            HISTORY_TTL_SECONDS,
            DUPLICATE_SIMILARITY,
        )
        if rejected:
            return None

        return await self.store.activity.message_incr(self.ds_id)

    async def reward_messages(self, author: Member | User, guild: Guild | None) -> None:
        await self._pay_pending(author, guild, 'message', MESSAGES_PER_REWARD)

    async def reward_voice(
        self, author: Member | User, guild: Guild | None, minutes: int, *, flush: bool = False,
    ) -> None:
        await self.store.activity.voice_minutes_incr(
            self.ds_id, minutes, VOICE_MINUTES_PER_REWARD, flush=flush,
        )
        await self._pay_pending(author, guild, 'voice', VOICE_MINUTES_PER_REWARD)

    async def _pay_pending(
        self, author: Member | User, guild: Guild | None, kind: str, batch_size: int,
    ) -> None:
        while True:
            reservation = await self.store.activity.reserve(
                self.ds_id, kind, batch_size if kind == 'message' else 1,
            )
            if reservation is None:
                return
            reward_id, amount = reservation
            headers = await self._reward_headers(author, guild)
            if headers is None:
                return
            headers = {**headers, 'activity_reward_id': reward_id}
            if kind == 'message':
                result = await self.client.activity_points(message_count=amount, headers=headers)
            else:
                result = await self.client.activity_points_voice(voice_minutes=amount, headers=headers)
            self._check_reward_result(result)
            await self.store.activity.acknowledge(self.ds_id, kind, reward_id)

    async def _reward_headers(self, author: Member | User, guild: Guild | None) -> dict[str, str] | None:
        user_id = await self.register_discord(author, guild, request_id=self.request_id)
        return {'user_id': str(user_id)} if user_id is not None else None

    def _check_reward_result(
        self, result: AnswerActivityPoints | BaseExceptionResponse | HTTPValidationError,
    ) -> None:
        if isinstance(result, AnswerActivityPoints):
            return
        if isinstance(result, BaseExceptionResponse):
            if result.status_code == ACTIVITY_LIMIT_STATUS:
                return
            raise CoreError(result.message, status_code=result.status_code)
        raise RuntimeError('Core отклонил запрос на начисление очков активности')
