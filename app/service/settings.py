from app.ds.buttons.settings import SettingsIKB
from app.exception.user import UserSettingsEditorExpiredError
from app.logic.settings import SettingsLogic
from app.service.main import BotService
from app.service.user import SettingsSnapshot, is_available
from app.validate.ds import Answer


class SettingsService(BotService):
    logic_class = SettingsLogic
    ikb_cls = SettingsIKB

    async def show(self, scope, target_id=None, group=None, page=0, confirm=False):
        title = {'organ': 'организации', 'news_paper': 'газеты'}[scope]
        snapshot = SettingsSnapshot(await self.logic.load(scope, target_id))
        groups = [g for g in snapshot.data.settings.groups if snapshot.editable_parameters(g)]
        selected = next((g for g in groups if g.tag == group), None)
        options = snapshot.editable_parameters(selected) if selected else groups
        page = min(page, max(0, (len(options) - 1) // 10))
        visible = options[page * 10:page * 10 + 10]
        lines = [f'**⚙️ Настройки {title}**']
        if selected:
            lines.append(selected.name)
            lines.extend(f'**{p.name[:60]}** · {p.text_value[:100]}' for p in visible)
        elif not groups:
            lines.append('Нет доступных параметров.')
        if confirm:
            lines.append('Вернуть настройки группы к исходным?' if selected else 'Сбросить все настройки?')
        return Answer(content='\n'.join(lines), ephemeral=True, view=self.IKB.show(
            scope=scope, target=target_id, group=selected, options=visible, snapshot=snapshot,
            page=page, pages=(len(options)+9)//10, confirm=confirm))

    async def save(self, scope, target, changes):
        snapshot = SettingsSnapshot(await self.logic.load(scope, target))
        editable = {p.tag for p in snapshot.parameters.values()
                    if p.is_redact and not p.is_hidden and is_available(p, snapshot.values | changes)}
        if not changes.keys() <= editable:
            raise UserSettingsEditorExpiredError()
        if changes:
            await self.logic.save(scope, target, changes)
