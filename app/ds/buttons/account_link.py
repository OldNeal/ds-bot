from app.core.schemas import AccountLinkResponse
from app.ds.buttons.base import BaseIKB
from app.ds.view.account_link import AccountLinkView, FinalLinkView, LinkSettingsView


class AccountLinkIKB(BaseIKB):
    def settings(self, blocked: bool | None = None) -> LinkSettingsView:
        return LinkSettingsView(self.service_cls, self.ds_id, blocked=blocked)

    def invitation(self, request_id: str) -> AccountLinkView:
        return AccountLinkView(self.service_cls, self.ds_id, request_id=request_id)

    def review(self, request_id: str, code: str) -> FinalLinkView:
        return FinalLinkView(self.service_cls, self.ds_id, request_id=request_id, code=code)

    def status(self, result: AccountLinkResponse) -> AccountLinkView | LinkSettingsView:
        if result.status not in {'delivering', 'pending', 'discord_confirmed', 'telegram_confirmed'}:
            return self.settings()
        initiator = result.initiator_platform == 'discord'
        return AccountLinkView(
            self.service_cls, self.ds_id, request_id=result.request_id, initiator=initiator,
            can_confirm=(result.status == 'pending' and not initiator) or result.status == 'telegram_confirmed',
            requires_code=result.status == 'telegram_confirmed',
        )
