from collections import OrderedDict
from functools import wraps
from inspect import iscoroutinefunction
from time import monotonic

from app.core.schemas import AnswerUserBody


_PREFERENCE_TTL_SECONDS = 300
_MAX_CACHED_PREFERENCES = 4096
_discord_ephemeral_preferences: OrderedDict[str, tuple[bool, float]] = OrderedDict()


def remember_discord_ephemeral(user: AnswerUserBody) -> None:
    key = str(user.user_id)
    _discord_ephemeral_preferences[key] = (
        user.setting.use_discord_ephemeral_message, monotonic() + _PREFERENCE_TTL_SECONDS,
    )
    _discord_ephemeral_preferences.move_to_end(key)
    if len(_discord_ephemeral_preferences) > _MAX_CACHED_PREFERENCES:
        _discord_ephemeral_preferences.popitem(last=False)


class DiscordContextClient:
    def __init__(self, client, headers: dict[str, str]):
        self._client = client
        self._headers = headers

    @property
    def use_discord_ephemeral_message(self) -> bool:
        key = self._headers.get('user_id', '')
        preference = _discord_ephemeral_preferences.get(key)
        if preference is None:
            return True
        ephemeral, expires_at = preference
        if expires_at <= monotonic():
            del _discord_ephemeral_preferences[key]
            return True
        return ephemeral

    def __getattr__(self, name: str):
        method = getattr(self._client, name)
        if not iscoroutinefunction(method):
            return method

        @wraps(method)
        async def request(*args, headers=None, **kwargs):
            result = await method(*args, headers=self._headers | (headers or {}), **kwargs)
            user = result if isinstance(result, AnswerUserBody) else getattr(result, 'user', None)
            if isinstance(user, AnswerUserBody) and str(user.user_id) == self._headers.get('user_id'):
                remember_discord_ephemeral(user)
            return result

        return request
