from app.core.schemas import (
    AnswerUserBody,
    AnswerUserSetting,
    AnswerUsersBody,
    BaseExceptionResponse,
    HTTPValidationError,
    QueryUserSetting,
    QueryUserSettingDefault,
    UserSettingDefault,
)
from app.exception.base import CoreError
from app.exception.user import (
    UserAccountNotFoundError,
    UserDiscordAccountNotFoundError,
    UserListResponseError,
    UserSettingsResponseError,
    UserTelegramLinkChangedError,
    UserTelegramUnlinkPermissionError,
    UserTelegramUnlinkResponseError,
)
from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class UserLogic(BaseLogic):
    async def users(self, page: int, *, without_organ: bool = False, **criteria) -> AnswerUsersBody:
        result = await (
            self.client.user_search(page=page, per_page=5, without_organ=without_organ, **criteria)
            if criteria else self.client.user_list(page=page, per_page=5, without_organ=without_organ)
        )
        if isinstance(result, BaseExceptionResponse):
            raise CoreError(result.message, status_code=result.status_code)
        if not isinstance(result, AnswerUsersBody) or result.page is None:
            raise UserListResponseError()
        return result

    async def account(self, user_id: int):
        data = await self.users(0, purpose_user_id=user_id)
        return next((user for user in data.users if user.user_id == user_id), None)

    async def discord_account(self, ds_id: int):
        user_id = self.user_id if ds_id == self.ds_id else await self.store.user.get_user_id_by_ds_id(ds_id)
        user = await self.account(user_id) if user_id is not None else None
        if user is None or user.discord is None or user.discord.ds_id != ds_id:
            raise UserDiscordAccountNotFoundError()
        return user

    async def own_account(self, user_id: int) -> AnswerUserBody:
        if self.user_id != user_id:
            raise UserAccountNotFoundError()
        return await self.discord_account(self.ds_id)

    async def delete_own_account(self, user_id: int) -> None:
        await self.own_account(user_id)
        result = await self.client.user_delete(purpose_user_id=user_id)
        if isinstance(result, BaseExceptionResponse):
            raise CoreError(result.message, status_code=result.status_code)
        if not isinstance(result, AnswerUserBody):
            raise CoreError('Core не подтвердил удаление аккаунта')

    async def telegram_link(self, user_id: int, tg_id: int) -> AnswerUserBody:
        if self.user_id != user_id:
            raise UserTelegramUnlinkPermissionError()
        user = await self.discord_account(self.ds_id)
        if user.telegram is None or user.telegram.tg_id != tg_id:
            raise UserTelegramLinkChangedError()
        return user

    async def unlink_telegram(self, user_id: int, tg_id: int) -> AnswerUserBody:
        user = await self.telegram_link(user_id, tg_id)
        result = await self.client.account_link_unlink()
        if isinstance(result, BaseExceptionResponse):
            raise CoreError(result.message, status_code=result.status_code)
        if isinstance(result, HTTPValidationError):
            raise UserTelegramUnlinkResponseError()
        return user.model_copy(update={'telegram': None})

    async def load_settings(self) -> AnswerUserSetting:
        if self.user_id is None:
            raise UserAccountNotFoundError()
        return self.check_settings(await self.client.user_settings())

    async def update_settings(self, values: dict) -> AnswerUserSetting:
        if self.user_id is None:
            raise UserAccountNotFoundError()
        return self.check_settings(await self.client.user_settings_redact(QueryUserSetting(parametrs=values)))

    async def reset_settings(self, *, tag: str | None = None, group: str | None = None) -> AnswerUserSetting:
        if self.user_id is None:
            raise UserAccountNotFoundError()
        query = QueryUserSettingDefault(
            to_default=UserSettingDefault(parametr=tag, group=group, is_all=tag is None and group is None),
        )
        self.check_settings(await self.client.user_settings_default(query))
        # Core can return the pre-reset values after clearing a single parameter.
        return await self.load_settings()

    @classmethod
    def check_settings(cls, result) -> AnswerUserSetting:
        if isinstance(result, BaseExceptionResponse):
            raise CoreError(result.message, status_code=result.status_code)
        if not isinstance(result, AnswerUserSetting):
            raise UserSettingsResponseError()
        return result
