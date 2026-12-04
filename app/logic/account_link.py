from app.core.schemas import (
    AccountLinkResponse, AnswerUserSetting, ConfirmDiscordAccountLink, CreateAccountLink, CurrentAccountLink,
)
from app.exception.account_link import AccountLinkDiscordAccountError
from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class AccountLinkLogic(BaseLogic):
    def account_link_headers(self) -> dict[str, str]:
        if self.user_id is None:
            raise AccountLinkDiscordAccountError()
        return {'user_id': str(self.user_id)}

    async def create(self, telegram_id: int) -> AccountLinkResponse:
        return await self.client.account_link_create(
            data=CreateAccountLink(telegram_id=telegram_id),
            headers=self.account_link_headers(),
        )

    async def status(self, request_id: str) -> AccountLinkResponse:
        return await self.client.account_link_status(
            request_id=request_id,
            headers=self.account_link_headers(),
        )

    async def confirm(self, request_id: str, code: str | None) -> AccountLinkResponse:
        return await self.client.account_link_confirm_discord(
            data=ConfirmDiscordAccountLink(accept_deletion=True, code=code),
            request_id=request_id,
            headers=self.account_link_headers(),
        )

    async def current(self) -> CurrentAccountLink:
        return await self.client.account_link_current(
            headers=self.account_link_headers(),
        )

    async def close(self, request_id: str) -> AccountLinkResponse:
        return await self.client.account_link_close(
            request_id=request_id,
            headers=self.account_link_headers(),
        )

    async def preferences(self) -> AnswerUserSetting:
        return await self.client.user_settings(headers=self.account_link_headers())

    async def block_codes(self, blocked: bool) -> AnswerUserSetting:
        return await self.client.user_settings_redact(
            self.schemas.QueryUserSetting(parametrs={'block_account_link_codes': blocked}),
            headers=self.account_link_headers(),
        )
