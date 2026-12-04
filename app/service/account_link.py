from uuid import UUID

from app.core.schemas import AccountLinkResponse, AnswerUserSetting
from app.ds.buttons.account_link import AccountLinkIKB
from app.ds.text.account_link import AccountLinkText
from app.exception.account_link import (
    AccountLinkArgumentsError,
    AccountLinkCodeFormatError,
    AccountLinkRequestIdError,
    AccountLinkResponseError,
    AccountLinkSettingsResponseError,
    AccountLinkTelegramIdError,
)
from app.logic.account_link import AccountLinkLogic
from app.service.main import BotService
from app.validate.ds import Answer


class AccountLinkService(BotService):
    logic_class: type[AccountLinkLogic] = AccountLinkLogic
    logic: AccountLinkLogic
    text: type[AccountLinkText] = AccountLinkText
    ikb_cls = AccountLinkIKB
    IKB: AccountLinkIKB

    async def link(self, request_id: str | None, telegram_id: str | None) -> Answer:
        if request_id is not None and telegram_id is not None:
            raise AccountLinkArgumentsError()

        if telegram_id is not None:
            telegram_id = telegram_id.strip()
            if not (
                telegram_id.isascii() and telegram_id.isdecimal()
                and len(telegram_id) <= 19 and 0 < int(telegram_id) < 2**63
            ):
                raise AccountLinkTelegramIdError()
            return self.link_status(await self.logic.create(int(telegram_id)))

        if request_id is not None:
            try:
                request_id = str(UUID(request_id.strip()))
            except ValueError:
                raise AccountLinkRequestIdError() from None
            return await self.status(request_id)

        current = (await self.logic.current()).request
        if current:
            return self.link_status(current)
        return Answer(
            view=self.IKB.settings(),
            content=self.text.instructions(self.ds_id),
            ephemeral=True,
        )

    async def preferences(self) -> Answer:
        return self.settings_answer(await self.logic.preferences())

    async def block_codes(self, blocked: bool) -> Answer:
        return self.settings_answer(await self.logic.block_codes(blocked))

    def settings_answer(self, result: AnswerUserSetting) -> Answer:
        if not isinstance(result, AnswerUserSetting):
            raise AccountLinkSettingsResponseError()
        return Answer(
            content=self.text.settings(), ephemeral=True,
            view=self.IKB.settings(result.user.setting.block_account_link_codes),
        )

    async def status(self, request_id: str) -> Answer:
        return self.link_status(await self.logic.status(request_id))

    async def close(self, request_id: str) -> Answer:
        return self.link_status(await self.logic.close(request_id))

    async def review(self, request_id: str, code: str) -> Answer:
        result = self.check_link(await self.logic.status(request_id))
        return Answer(
            content=self.text.warning(result),
            view=self.IKB.review(request_id, code),
            ephemeral=True,
        )

    async def confirm(self, request_id: str, code: str | None = None) -> Answer:
        if code is not None and not (len(code) == 8 and code.isascii() and code.isdecimal()):
            raise AccountLinkCodeFormatError()
        result = self.check_link(await self.logic.confirm(request_id, code))
        if code is None:
            return Answer(content=self.text.status(result), ephemeral=True)
        return self.link_status(result)

    @staticmethod
    def check_link(result: AccountLinkResponse) -> AccountLinkResponse:
        if not isinstance(result, AccountLinkResponse):
            raise AccountLinkResponseError()
        return result

    def link_status(self, result: AccountLinkResponse) -> Answer:
        result = self.check_link(result)
        return Answer(content=self.text.status(result), view=self.IKB.status(result), ephemeral=True)
