import math

from app.core.schemas import BuffGrantInput
from app.ds.buttons.buff_admin import BuffAdminIKB
from app.ds.text.buff_admin import BuffAdminText
from app.exception.base import CoreError, PermissionError
from app.logic.buff_admin import BuffAdminLogic
from app.service.main import BotService
from app.validate.ds import Answer


class BuffAdminService(BotService):
    logic_class = BuffAdminLogic
    text = BuffAdminText
    ikb_cls = BuffAdminIKB

    def guard(self):
        if not self.ds_id_in_admins or self.guild is not None:
            raise PermissionError()
        if self.logic.user_id is None:
            raise CoreError(self.text.account_missing)

    async def catalog(self):
        self.guard()
        entries = await self.logic.catalog()
        return Answer(embed=self.text.catalog(entries), ephemeral=True)

    async def grants(self, page):
        self.guard()
        data = await self.logic.grants(page)
        return Answer(embed=self.text.grants(data), ephemeral=True)

    async def player(self, user_id, page):
        self.guard()
        data = await self.logic.player(user_id, page)
        return Answer(embed=self.text.player(user_id, data), ephemeral=True)

    async def prepare_grant(self, definition, scope, target_id, magnitude, duration, uses):
        self.guard()
        if ((scope == 'global') != (target_id is None) or scope not in ('personal', 'organization', 'chat', 'server', 'global')
            or (target_id is not None and not 0 < target_id <= 2147483647)
            or (magnitude is not None and (not math.isfinite(magnitude) or magnitude <= 0))
            or (duration is not None and not 0 < duration <= 3153600000)
            or (uses is not None and (scope != 'personal' or not 0 < uses <= 2147483647))):
            raise CoreError(self.text.invalid_grant)
        data = BuffGrantInput(definition=definition, scope=scope, target_id=target_id, source='Администратор', magnitude=magnitude, duration_seconds=duration, uses=uses)
        return self.confirmation('grant', data, self.text.grant_confirmation(data))

    async def prepare_revoke(self, grant_id):
        self.guard()
        return self.confirmation('revoke', grant_id, self.text.revoke_confirmation(grant_id))

    def confirmation(self, action, data, embed):
        return Answer(
            embed=embed,
            view=self.IKB.confirmation(action, data, self.logic.user_id),
            ephemeral=True,
        )

    async def execute(self, action, data, actor_id):
        self.guard()
        if actor_id != self.logic.user_id:
            raise CoreError(self.text.account_changed)
        result = await (self.logic.grant(data) if action == 'grant' else self.logic.revoke(data))
        return Answer(content=self.text.result(result), ephemeral=True)
