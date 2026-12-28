from app.ds.buttons.settings import SettingsIKB
from app.ds.text.settings import SettingsText
from app.exception.user import UserSettingsEditorExpiredError
from app.logic.settings import SettingsLogic
from app.service.main import BotService
from app.service.user import SettingsSnapshot, is_available
from app.validate.ds import Answer


class SettingsService(BotService):
    logic_class = SettingsLogic
    logic: SettingsLogic
    ikb_cls = SettingsIKB
    IKB: SettingsIKB
    text = SettingsText

    async def load_settings(self, scope, target):
        return SettingsSnapshot(await self.logic.load(scope, target))

    def settings_view(self, scope, target, snapshot, expires_at=None):
        return self.IKB.show(scope=scope, target=target, snapshot=snapshot, expires_at=expires_at)

    async def show(self, scope, target_id=None) -> Answer:
        snapshot = await self.load_settings(scope, target_id)
        return Answer(content=f'⚙️ {self.text.titles[scope]}',
                      view=self.settings_view(scope, target_id, snapshot), ephemeral=True)

    async def reset_selected(self, scope, target, groups, tags, reset_all):
        if reset_all:
            await self.logic.reset(scope, target)
            return
        snapshot = await self.load_settings(scope, target)
        group_by_tag = {group.tag: group for group in snapshot.data.settings.groups}
        if any(group not in group_by_tag for group in groups) or any(tag not in snapshot.parameters for tag in tags):
            raise UserSettingsEditorExpiredError()
        grouped_tags = {parameter.tag for group in groups for parameter in group_by_tag[group].parametrs}
        for group in groups:
            await self.logic.reset(scope, target, group=group)
        for tag in tags:
            if tag not in grouped_tags:
                await self.logic.reset(scope, target, tag=tag)

    async def save(self, scope, target, changes):
        snapshot = SettingsSnapshot(await self.logic.load(scope, target))
        editable = {p.tag for p in snapshot.parameters.values()
                    if p.is_redact and not p.is_hidden and is_available(p, snapshot.values | changes)}
        if not changes.keys() <= editable:
            raise UserSettingsEditorExpiredError()
        if changes:
            await self.logic.save(scope, target, changes)
