from app.ds.modal.user import SettingsGroupModal, SettingsJsonModal, SettingsResetModal
from app.exception.user import UserSettingsEditorExpiredError, UserSettingsJsonObjectError
from app.service.user import parse_json


class ScopeModalMixin:
    async def submit(self, interaction, service):
        view = self.view
        async with view.lock:
            if view.is_finished():
                raise UserSettingsEditorExpiredError()
            await self.save_scope(service, view)
            answer = await service.show(view.scope, view.target)
            await self.answer(interaction, answer)
            view.stop()


class ScopeGroupModal(ScopeModalMixin, SettingsGroupModal):
    async def save_scope(self, service, view):
        await service.save(view.scope, view.target, self.changes())


class ScopeJsonModal(ScopeModalMixin, SettingsJsonModal):
    async def save_scope(self, service, view):
        data = parse_json(self.submitted['json']['value'])
        if not isinstance(data, dict):
            raise UserSettingsJsonObjectError()
        if self.original is not None:
            data = {tag: value for tag, value in data.items()
                    if tag not in self.original or type(value) is not type(self.original[tag])
                    or value != self.original[tag]}
        await service.save(view.scope, view.target, data)


class ScopeResetModal(ScopeModalMixin, SettingsResetModal):
    async def save_scope(self, service, view):
        groups, tags = [], []
        for group in self.group_tags:
            selected = self.submitted.get(f'reset:{group}', {}).get('values', [])
            if 'group' in selected:
                groups.append(group)
            else:
                tags.extend(value.removeprefix('parameter:') for value in selected
                            if value.startswith('parameter:'))
        await service.reset_selected(view.scope, view.target, groups, tags,
                                     self.submitted.get('all', {}).get('value', False) is True)
