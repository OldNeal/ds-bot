from datetime import datetime

from discord import Guild, Member, User
from httpx2 import RequestError
from redis.exceptions import RedisError

from app.core import client, schemas
from app.logging.base import botlog
from app.exception.base import CoreError, CoreTimeoutError
from app.logic.core_client import DiscordContextClient, remember_discord_ephemeral
from app.logic.utils import class_decor
from app.redis.store import store

@class_decor
class BaseLogic:
    core_client = client
    schemas = schemas
    store = store
    platform = 'discord'

    def __init__(
        self, ds_id: int, fullname: str | None = None, purpose_ds_id: int | None = None,
        *, user_id: int | None = None, **kwargs,
    ):
        self.ds_id = ds_id
        self.fullname = fullname
        self.purpose_ds_id = purpose_ds_id or ds_id
        self.kwargs = kwargs
        self.user_id = user_id
        headers = self.request_headers(self.request_id)
        if user_id is not None:
            headers['user_id'] = str(user_id)
        self.client = DiscordContextClient(type(self).core_client, headers)

    async def organ_permissions(self) -> schemas.ForButtons | None:
        result = await self.client.organ_info()
        if isinstance(result, schemas.BaseExceptionResponse) and result.status_code == 458:
            return None
        if isinstance(result, schemas.AnswerOrganInfo):
            return result.for_buttons
        return result

    def request_headers(self, request_id: str | None) -> dict[str, str]:
        headers = {'platform': self.platform}
        if request_id:
            headers['request_id'] = request_id
        return headers

    async def register_discord(
        self, user: Member | User, guild: Guild | None, *, request_id: str | None = None,
    ) -> int | None:
        headers = self.request_headers(request_id)
        user_id = None

        if not user.bot:
            try:
                user_id = await self.store.user.get_user_id_by_ds_id(user.id)
                if user_id is None:
                    user_id = await self.update_discord_user(user, headers=headers)
            except (CoreError, CoreTimeoutError, RequestError, RedisError) as error:
                botlog.logger.warning(
                    'Не удалось обновить пользователя Discord', ds_id=user.id, error=str(error),
                )

        if guild is not None and not guild.unavailable:
            try:
                await self.update_discord_server(guild, headers=headers)
            except (CoreError, CoreTimeoutError, RequestError, RedisError) as error:
                botlog.logger.warning(
                    'Не удалось обновить сервер Discord', guild_id=guild.id, error=str(error),
                )

        return user_id

    async def update_discord_user(self, user: Member | User, *, headers: dict[str, str]) -> int:
        result = await self.core_client.user_new(
            self.schemas.QueryUserUpdate(
                platform=self.platform,
                discord=self.schemas.DiscordBody(
                    ds_id=user.id, username=user.name, global_name=user.global_name,
                ),
            ),
            headers=headers,
        )
        if isinstance(result, self.schemas.BaseExceptionResponse):
            raise CoreError(result.message, status_code=result.status_code)
        if not isinstance(result, self.schemas.AnswerUserBody):
            raise CoreError('Core отклонил данные пользователя Discord')
        remember_discord_ephemeral(result)
        return result.user_id

    async def update_discord_server(self, guild: Guild, *, headers: dict[str, str]) -> None:
        if await self.store.user.get_server_id_by_ds_id(guild.id) is not None:
            return

        result = await self.core_client.discord_server_update(
            self.schemas.QueryDiscordServerUpdate(
                discord=self.schemas.DiscordServerBody(ds_id=guild.id, name=guild.name),
            ),
            headers=headers,
        )
        if isinstance(result, self.schemas.BaseExceptionResponse):
            raise CoreError(result.message, status_code=result.status_code)
        if not isinstance(result, self.schemas.AnswerDiscordServerBody):
            raise CoreError('Core отклонил данные сервера Discord')

    @property
    async def body(self):
        return self.schemas.QueryBody(
            user_id=self.user_id or 0,
            is_admin=self.is_admin,
            )

    @property
    def is_admin(self):
        return self.kwargs.get('is_admin', False)

    @property
    def request_id(self):
        return self.kwargs.get('request_id')

    @property
    def guild_id(self):
        return self.kwargs.get('guild_id')

    @classmethod
    async def test_core_connect(cls, logged: bool = True, is_raise: bool = False):
        try:
            start = datetime.now()
            cls.core_client.client.config.timeout = 10
            response = await cls.core_client.main_endpoint()
            if response:
                end = datetime.now()
                result = f'{int((end - start).total_seconds()*1000)}'
                if logged:
                    botlog.logger.info('Core работает', ping=result, url=cls.core_client.client.config.base_url)
                return response
        except Exception as e:
            exc = CoreTimeoutError(url=cls.core_client.client.config.base_url)
            if is_raise:
                raise exc

    def redact_kwargs(self, **new_kwargs):
        self.kwargs |= new_kwargs
        return self

    def check_is_not_none(self, *objs):
        for obj in objs:
            if not obj is None:
                return obj
