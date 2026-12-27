import math

from app.core.schemas import BuffGrantInput
from app.exception.base import CoreError, PermissionError
from app.logic.buff_admin import BuffAdminLogic
from app.service.base import BaseService
from app.validate.ds import Answer


class BuffAdminService(BaseService):
    logic_class = BuffAdminLogic

    def guard(self):
        if not self.ds_id_in_admins or self.guild is not None:
            raise PermissionError()
        if self.logic.user_id is None:
            raise CoreError('Не удалось определить аккаунт OldNeal.')

    async def catalog(self):
        self.guard()
        entries = await self.logic.catalog()
        return Answer(content=('✨ Каталог эффектов\n' + '\n'.join(
            f'{e.definition} — {e.name}: {e.description}' for e in entries))[:2000], ephemeral=True)

    async def grants(self, page):
        self.guard()
        data = await self.logic.grants(page)
        lines = [f'#{e.id} · {e.definition} · {e.scope} · {e.target_id or "все"} · {e.status}' for e in data.items]
        return Answer(content=f'Выдачи · {data.page + 1}/{max(1, data.pages)}\n' + ('\n'.join(lines) or 'Нет выдач.'), ephemeral=True)

    async def player(self, user_id, page):
        self.guard()
        data = await self.logic.player(user_id, page)
        lines = [f'{e.name} — {e.bonus}' for e in data.items]
        return Answer(content=(f'Эффекты игрока #{user_id} · {data.page + 1}/{max(1, data.pages)}\n' + ('\n'.join(lines) or 'Нет эффектов.'))[:2000], ephemeral=True)

    async def prepare_grant(self, definition, scope, target_id, magnitude, duration, uses):
        self.guard()
        if ((scope == 'global') != (target_id is None) or scope not in ('personal', 'organization', 'chat', 'server', 'global')
            or (target_id is not None and not 0 < target_id <= 2147483647)
            or (magnitude is not None and (not math.isfinite(magnitude) or magnitude <= 0))
            or (duration is not None and not 0 < duration <= 3153600000)
            or (uses is not None and (scope != 'personal' or not 0 < uses <= 2147483647))):
            raise CoreError('Проверьте область, получателя и положительные значения параметров.')
        data = BuffGrantInput(definition=definition, scope=scope, target_id=target_id, source='Администратор', magnitude=magnitude, duration_seconds=duration, uses=uses)
        return self.confirmation('grant', data, f'Выдать эффект {definition}: {scope}, получатель {target_id or "все"}, величина {magnitude}, срок {duration} с, применения {uses}?')

    async def prepare_revoke(self, grant_id):
        self.guard()
        return self.confirmation('revoke', grant_id, f'Снять выдачу #{grant_id}?')

    def confirmation(self, action, data, text):
        from app.ds.view.buff_admin import AdminConfirmView
        return Answer(content=text, view=AdminConfirmView(self.__class__, self.ds_id, action=action, data=data, actor_id=self.logic.user_id), ephemeral=True)

    async def execute(self, action, data, actor_id):
        self.guard()
        if actor_id != self.logic.user_id:
            raise CoreError('Аккаунт изменился. Повторите команду.')
        result = await (self.logic.grant(data) if action == 'grant' else self.logic.revoke(data))
        return Answer(content=f'✅ Выдача #{result.id}: {result.status}.', ephemeral=True)
