import json

from discord import InputTextStyle
from discord.ui import InputText

from app.ds.modal.base import BaseModal
from app.ds.modal.user import SettingsGroupModal
from app.exception.user import UserSettingsJsonObjectError
from app.service.user import parse_json


class ScopeJsonModal(BaseModal):
    update_message = True

    def __init__(self, view):
        super().__init__(title='Изменить настройки', service_cls=view.service_cls, ds_id=view.ds_id)
        self.view = view
        self.original = {
            p.tag: p.value for group in view.snapshot.data.settings.groups
            if not view.group or group.tag == view.group for p in view.snapshot.editable_parameters(group)
        }
        raw = json.dumps(self.original, ensure_ascii=False, indent=2)
        self.field = InputText(label='JSON с изменяемыми настройками', style=InputTextStyle.long,
                               value=raw if len(raw) <= 4000 else None, max_length=4000)
        self.add_item(self.field)

    async def submit(self, interaction, service):
        data = parse_json(self.field.value)
        if not isinstance(data, dict):
            raise UserSettingsJsonObjectError()
        changes = {key: value for key, value in data.items()
                   if key not in self.original or self.original[key] != value or type(self.original[key]) is not type(value)}
        view = self.view
        await service.save(view.scope, view.target, changes)
        await self.answer(interaction, await service.show(view.scope, view.target, view.group, view.page))


class ParameterModal(SettingsGroupModal):
    async def submit(self, interaction, service):
        view = self.view
        changes = self.changes()
        await service.save(view.scope, view.target, changes)
        await self.answer(interaction, await service.show(view.scope, view.target, view.group, view.page))
