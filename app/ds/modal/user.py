from __future__ import annotations

import json
from typing import TYPE_CHECKING

from discord import Interaction

from app.ds.modal.base import BaseModal
from app.exception.user import UserSearchEmptyError, UserSettingsEditorExpiredError
from app.service.user import SEARCH_FIELDS, SettingsSnapshot, UserService, parameter_options, text_value

if TYPE_CHECKING:
    from app.core.schemas import SettingGroupValidate, SettingParametrValidate
    from app.ds.view.user import UserSettingsView


class UserSearchModal(BaseModal[UserService]):
    update_message = True

    def __init__(self, ds_id: int, criteria: dict[str, int | str]):
        super().__init__(title='Поиск пользователей', service_cls=UserService, ds_id=ds_id)
        self.fields: list[dict] = []
        self.values: dict[str, str] = {}
        prompts = {'name': 'Имя или его часть', 'username': 'Username или его часть'}
        for field, label in SEARCH_FIELDS.items():
            component = {
                'type': 4, 'style': 1, 'custom_id': field, 'required': False, 'max_length': 100,
            }
            if field in criteria:
                component['value'] = str(criteria[field])
            self.fields.append({'type': 18, 'label': prompts.get(field, label), 'component': component})

    def to_components(self) -> list[dict]:
        return self.fields

    def refresh(self, interaction: Interaction, data: list[dict]):
        self.values = {
            component['custom_id']: component.get('value') or ''
            for field in data
            if (component := field.get('component'))
        }

    def criteria(self):
        criteria = {
            field: UserService.search_value(field, value)
            for field in SEARCH_FIELDS
            if (value := self.values.get(field, '').strip())
        }
        if not criteria:
            raise UserSearchEmptyError()
        return criteria

    async def submit(self, interaction: Interaction, service: UserService):
        await self.answer(interaction, await service.show_users(criteria=self.criteria()))


class RecruitmentUserSearchModal(UserSearchModal):
    def __init__(self, view):
        super().__init__(view.ds_id, view.state['criteria'])
        self.service_cls = view.service_cls

    async def submit(self, interaction: Interaction, service):
        await self.answer(interaction, await service.recruitment_choices('invitation', criteria=self.criteria()))


class SettingsModal(BaseModal[UserService]):
    update_message = True

    def __init__(self, view: UserSettingsView, title: str):
        super().__init__(title=title[:45], service_cls=view.service_cls, ds_id=view.ds_id)
        self.view = view
        self.fields: list[dict] = []
        self.submitted: dict[str, dict] = {}

    # Pycord 2.7 does not model Discord's checkbox components. Serialize
    # labeled fields and read their submissions using Discord's payload format.
    def to_components(self) -> list[dict]:
        return self.fields

    def refresh(self, interaction: Interaction, data: list[dict]):
        self.submitted = {
            field['component']['custom_id']: field['component']
            for field in data if 'component' in field
        }

    def add_field(self, label: str, kind: int, custom_id: str, **kwargs):
        self.fields.append({
            'type': 18, 'label': label[:45],
            'component': {'type': kind, 'custom_id': custom_id, **kwargs},
        })

    def add_checkboxes(self, label: str, custom_id: str, options: list[dict]):
        self.add_field(label, 22, custom_id, options=options, required=False, min_values=0, max_values=len(options))

    async def submit(self, interaction: Interaction, service: UserService):
        async with self.view.lock:
            if self.view.is_finished():
                raise UserSettingsEditorExpiredError()
            snapshot = await self.save(service)
            answer = service.settings_answer(snapshot)
            answer.view.menu_interaction = interaction
            await self.answer(interaction, answer)
            self.view.stop()

    async def save(self, service: UserService) -> SettingsSnapshot:
        raise NotImplementedError


class SettingsGroupModal(SettingsModal):
    def __init__(self, view: UserSettingsView, group: SettingGroupValidate, snapshot: SettingsSnapshot):
        super().__init__(view, group.name)
        self.booleans: list[SettingParametrValidate] = []
        self.choices: dict[str, list] = {}
        self.texts: dict[str, tuple[SettingParametrValidate, str]] = {}
        for parameter in snapshot.editable_parameters(group):
            if isinstance(parameter.value, bool):
                self.booleans.append(parameter)
                continue
            options = parameter_options(parameter)
            if options:
                self.add_choices(parameter, options)
            else:
                self.add_text(parameter)
        if self.booleans:
            self.add_checkboxes('Параметры', 'booleans', [
                {'label': parameter.name[:100], 'value': parameter.tag, 'default': parameter.value}
                for parameter in self.booleans
            ])
            self.fields.insert(0, self.fields.pop())
        self.original = snapshot.values

    def add_choices(self, parameter: SettingParametrValidate, options: list):
        self.choices[parameter.tag] = options
        labels = parameter.choises or {}
        self.add_field(parameter.name, 3, parameter.tag, required=False, min_values=0, max_values=1, options=[
            {
                'label': str(labels.get(str(value), value))[:100], 'value': str(index),
                'default': value == parameter.value,
            }
            for index, value in enumerate(options)
        ])

    def add_text(self, parameter: SettingParametrValidate):
        value = parameter.value
        if parameter.tag == 'displayed_achievements' and isinstance(value, list):
            raw = '\n'.join(value)
        elif isinstance(value, (dict, list)):
            raw = json.dumps(value, ensure_ascii=False)
        else:
            raw = '' if value is None else str(value)
        limit = min(parameter.max_length or 4000, 4000)
        default = raw if len(raw) <= limit else ''
        self.texts[parameter.tag] = (parameter, default)
        self.add_field(parameter.name, 4, parameter.tag, style=2, required=False, max_length=limit, value=default)

    def changes(self) -> dict:
        updates = {}
        if 'booleans' in self.submitted:
            checked = set(self.submitted['booleans'].get('values', []))
            for parameter in self.booleans:
                value = parameter.tag in checked
                if value != parameter.value:
                    updates[parameter.tag] = value
        for tag, options in self.choices.items():
            selected = self.submitted.get(tag, {}).get('values', [])
            if selected:
                value = options[int(selected[0])]
                if value != self.original[tag]:
                    updates[tag] = value
        for tag, (parameter, default) in self.texts.items():
            submitted = self.submitted.get(tag, {}).get('value', '')
            if submitted != default:
                updates[tag] = text_value(submitted, parameter)
        return updates

    async def save(self, service: UserService) -> SettingsSnapshot:
        return await service.save_settings(self.changes())


class SettingsJsonModal(SettingsModal):
    def __init__(self, view: UserSettingsView, snapshot: SettingsSnapshot):
        super().__init__(view, 'Настройки аккаунта · JSON')
        raw = snapshot.to_json()
        if len(raw) > 4000:
            raw = json.dumps(snapshot.values, ensure_ascii=False, separators=(',', ':'))
        self.original = snapshot.values if len(raw) <= 4000 else None
        self.add_field(
            'JSON' if self.original is not None else 'JSON с изменяемыми настройками',
            4, 'json', style=2, required=True, max_length=4000,
            **({'value': raw} if self.original is not None else {}),
        )

    async def save(self, service: UserService) -> SettingsSnapshot:
        return await service.import_settings_json(self.submitted['json']['value'], original=self.original)


class SettingsResetModal(SettingsModal):
    def __init__(self, view: UserSettingsView, snapshot: SettingsSnapshot):
        super().__init__(view, 'Сброс настроек')
        self.add_field('Сбросить все настройки аккаунта', 23, 'all')
        self.group_tags = []
        for group in snapshot.data.settings.groups:
            self.group_tags.append(group.tag)
            self.add_checkboxes(f'Группа: {group.name}', f'reset:{group.tag}', [
                {'label': 'Сбросить всю группу', 'value': 'group'},
                *({'label': parameter.name[:100], 'value': f'parameter:{parameter.tag}'}
                  for parameter in group.parametrs),
            ])

    async def save(self, service: UserService) -> SettingsSnapshot:
        groups = []
        tags = []
        for group in self.group_tags:
            selected = self.submitted.get(f'reset:{group}', {}).get('values', [])
            if 'group' in selected:
                groups.append(group)
            else:
                tags.extend(value.removeprefix('parameter:') for value in selected if value.startswith('parameter:'))
        return await service.reset_selected_settings(
            tags=tags, groups=groups,
            reset_all=self.submitted.get('all', {}).get('value', False) is True,
        )
