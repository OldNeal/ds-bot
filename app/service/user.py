import json
import math
import re
from dataclasses import dataclass
from typing import Any

import json5
from discord import Attachment, HTTPException

from app.core.schemas import AnswerUserBody, AnswerUserSetting, SettingGroupValidate, SettingParametrValidate
from app.ds.buttons.user import UserIKB
from app.ds.text.user import UserText
from app.exception.user import (
    UserAccountNotFoundError,
    UserIdRangeError,
    UserInvalidIdError,
    UserProfileArgumentsError,
    UserSearchEmptyError,
    UserSettingArrayError,
    UserSettingDependencyError,
    UserSettingDigitsError,
    UserSettingNumberError,
    UserSettingObjectError,
    UserSettingReadOnlyError,
    UserSettingUnknownError,
    UserSettingsEditorExpiredError,
    UserSettingsFileEncodingError,
    UserSettingsFileReadError,
    UserSettingsFileSizeError,
    UserSettingsInvalidJsonError,
    UserSettingsJsonObjectError,
)
from app.logic.user import UserLogic
from app.service.main import BotService
from app.validate.ds import Answer


SEARCH_FIELDS = {
    'purpose_user_id': 'Внутренний ID',
    'tg_id': 'Telegram ID',
    'ds_id': 'Discord ID',
    'name': 'Имя',
    'username': 'Username',
}

SEARCH_ID_LIMITS = {
    'purpose_user_id': 2**31 - 1,
    'tg_id': 2**63 - 1,
    'ds_id': 2**63 - 1,
}


def parse_id(value: str, maximum: int) -> int:
    value = value.strip()
    if not value.isascii() or not value.isdecimal() or len(value) > len(str(maximum)):
        raise UserInvalidIdError()
    number = int(value)
    if not 0 < number <= maximum:
        raise UserIdRangeError()
    return number


def parse_json(raw: str) -> Any:
    try:
        value = json5.loads(raw)
        json.dumps(value, allow_nan=False)
    except (ValueError, TypeError, RecursionError):
        raise UserSettingsInvalidJsonError() from None
    return value


def is_available(parameter: SettingParametrValidate, values: dict) -> bool:
    for dependency in parameter.depends_on or []:
        if dependency.tag not in values:
            return False
        current = values[dependency.tag]
        expected = dependency.value
        if dependency.operator in {'in', 'not_in'}:
            choices = expected if isinstance(expected, (list, tuple, set)) else [expected]
            if (current in choices) != (dependency.operator == 'in'):
                return False
        elif dependency.operator in {'equals', 'not_equals'}:
            if (current == expected) != (dependency.operator == 'equals'):
                return False
        else:
            return False
    return True


def parameter_options(parameter: SettingParametrValidate) -> list:
    if isinstance(parameter.value, bool):
        return [False, True]
    return list(parameter.choises or parameter.allowed_values or [])


def text_value(raw: str, parameter: SettingParametrValidate) -> Any:
    if parameter.tag == 'displayed_achievements':
        return [line.strip() for line in raw.splitlines() if line.strip()]
    kind = (parameter.value_type or parameter.type_).lower()
    example = parameter.value if parameter.value is not None else parameter.default_value
    try:
        if kind in {'int', 'integer', 'long'} or type(example) is int:
            return int(raw)
        if kind in {'float', 'number', 'double'} or isinstance(example, float):
            value = float(raw)
            if not math.isfinite(value):
                raise ValueError
            return value
    except ValueError:
        raise UserSettingNumberError() from None

    if kind in {'dict', 'object'} or isinstance(example, dict):
        value = parse_json(raw)
        if not isinstance(value, dict):
            raise UserSettingObjectError()
        return value
    if kind in {'list', 'array'} or isinstance(example, list):
        value = parse_json(raw)
        if not isinstance(value, list):
            raise UserSettingArrayError()
        return value
    if kind == 'json':
        return parse_json(raw)
    if kind == 'str-int' and re.fullmatch(r'[0-9]+', raw) is None:
        raise UserSettingDigitsError()
    return raw


@dataclass(frozen=True)
class UserListContext:
    page: int
    criteria: dict[str, int | str]


class SettingsSnapshot:
    def __init__(self, data: AnswerUserSetting):
        self.data = data
        self.parameters = {
            parameter.tag: parameter
            for group in data.settings.groups
            for parameter in group.parametrs
        }
        self.values = {tag: parameter.value for tag, parameter in self.parameters.items()}

    def editable_parameters(self, group: SettingGroupValidate) -> list[SettingParametrValidate]:
        return [
            parameter for parameter in group.parametrs
            if parameter.is_redact and not parameter.is_hidden and is_available(parameter, self.values)
        ]

    def to_json(self) -> str:
        return json.dumps(self.values, ensure_ascii=False, indent=2)


class UserService(BotService):
    logic_class = UserLogic
    logic: UserLogic
    text = UserText
    ikb_cls = UserIKB
    IKB: UserIKB

    async def refresh_account(self):
        return await self.logic.update_discord_user(self.user, headers=self.logic.request_headers(self.request_id))

    async def profile(self, member=None, discord_id: str | None = None):
        if member is not None and discord_id is not None:
            raise UserProfileArgumentsError()
        ds_id = member.id if member is not None else self.ds_id
        if discord_id is not None:
            ds_id = parse_id(discord_id, 2**64 - 1)
        return await self.logic.discord_account(ds_id)

    async def listed_profile(self, user_id: int):
        user = await self.logic.account(user_id)
        if user is None:
            raise UserAccountNotFoundError()
        return user

    async def users(self, page: int, criteria: dict[str, int | str], *, without_organ: bool = False):
        data = await self.logic.users(page, without_organ=without_organ, **criteria)
        last_page = max(0, data.page.max - 1)
        if page > last_page:
            data = await self.logic.users(last_page, without_organ=without_organ, **criteria)
        return data

    @staticmethod
    def search_value(field: str, value: str) -> int | str:
        value = value.strip()
        if field in SEARCH_ID_LIMITS:
            return parse_id(value, SEARCH_ID_LIMITS[field])
        if field == 'username':
            value = value.lstrip('@').strip()
        if not value:
            raise UserSearchEmptyError()
        return value

    def profile_answer(
        self, user: AnswerUserBody, platform: str | None = None,
        list_context: UserListContext | None = None,
    ) -> Answer:
        if (platform == 'discord' and not user.discord) or (platform == 'telegram' and not user.telegram):
            platform = None
        platform = platform or ('discord' if user.discord else 'telegram')
        return Answer(
            embed=self.text.profile(user, platform),
            view=self.IKB.profile(user, platform, list_context),
            ephemeral=True,
        )

    async def show_profile(
        self, member=None, discord_id: str | None = None, *,
        user_id: int | None = None,
        platform: str | None = None,
        list_context: UserListContext | None = None,
    ) -> Answer:
        if user_id is not None:
            user = await self.listed_profile(user_id)
        else:
            user = await self.profile(member, discord_id)
        return self.profile_answer(user, platform, list_context)

    async def show_users(self, page: int = 0, criteria: dict[str, int | str] | None = None) -> Answer:
        criteria = criteria or {}
        data = await self.users(page, criteria)
        return Answer(
            embed=self.text.users(data, bool(criteria)), view=self.IKB.users(data, criteria), ephemeral=True,
        )

    async def link_telegram(
        self, user_id: int, platform: str, list_context: UserListContext | None,
    ) -> Answer:
        from app.service.account_link import AccountLinkService

        user = await self.logic.own_account(user_id)
        if user.telegram is not None:
            return self.profile_answer(user, platform, list_context)
        service = AccountLinkService(self.user, self.guild, user_id=user.user_id)
        return await service.link(None, None)

    async def confirm_delete(
        self, user_id: int, platform: str, list_context: UserListContext | None,
    ) -> Answer:
        user = await self.logic.own_account(user_id)
        return Answer(
            content=self.text.delete_confirm,
            embed=self.text.profile(user, platform),
            view=self.IKB.confirm_delete(user_id, platform, list_context),
        )

    async def delete_account(self, user_id: int) -> Answer:
        await self.logic.delete_own_account(user_id)
        return Answer(content=self.text.deleted)

    async def cancel_delete(
        self, user_id: int, platform: str, list_context: UserListContext | None,
    ) -> Answer:
        user = await self.logic.own_account(user_id)
        return self.profile_answer(user, platform, list_context)

    async def load_settings(self) -> SettingsSnapshot:
        return SettingsSnapshot(await self.logic.load_settings())

    async def settings_menu(self, attachment: Attachment | None = None) -> Answer:
        if attachment is None:
            return self.settings_answer(await self.load_settings())
        if attachment.size > 256 * 1024:
            raise UserSettingsFileSizeError()
        try:
            raw = (await attachment.read()).decode('utf-8-sig')
        except UnicodeDecodeError:
            raise UserSettingsFileEncodingError() from None
        except HTTPException:
            raise UserSettingsFileReadError() from None
        return self.settings_answer(
            await self.import_settings_json(raw), content='Настройки импортированы',
        )

    def settings_answer(self, snapshot: SettingsSnapshot, *, content: str | None = None) -> Answer:
        return Answer(
            content=content or self.text.settings_menu(), view=self.IKB.settings(snapshot), ephemeral=True,
        )

    async def import_settings_json(
        self, raw: str, *, original: dict | None = None,
    ) -> SettingsSnapshot:
        updates = parse_json(raw)
        if not isinstance(updates, dict):
            raise UserSettingsJsonObjectError()
        if original is not None:
            updates = {
                tag: value for tag, value in updates.items()
                if tag not in original or type(value) is not type(original[tag]) or value != original[tag]
            }
        return await self.save_settings(updates)

    async def save_settings(self, updates: dict) -> SettingsSnapshot:
        snapshot = await self.load_settings()
        proposed = snapshot.values | updates
        changes = {}
        for tag, value in updates.items():
            parameter = snapshot.parameters.get(tag)
            if parameter is None:
                raise UserSettingUnknownError(tag=tag[:100])
            current = parameter.value
            if type(value) is type(current) and value == current:
                continue
            if not parameter.is_redact:
                raise UserSettingReadOnlyError(setting=parameter.name)
            if not is_available(parameter, proposed):
                raise UserSettingDependencyError(setting=parameter.name)
            changes[tag] = value
        return SettingsSnapshot(await self.logic.update_settings(changes)) if changes else snapshot

    async def reset_selected_settings(
        self, *, tags: list[str], groups: list[str], reset_all: bool,
    ) -> SettingsSnapshot:
        if reset_all:
            return SettingsSnapshot(await self.logic.reset_settings())
        snapshot = await self.load_settings()
        group_by_tag = {group.tag: group for group in snapshot.data.settings.groups}
        for group in groups:
            if group not in group_by_tag:
                raise UserSettingsEditorExpiredError()
        for tag in tags:
            if tag not in snapshot.parameters:
                raise UserSettingsEditorExpiredError()
        grouped_tags = {parameter.tag for group in groups for parameter in group_by_tag[group].parametrs}
        for group in groups:
            snapshot = SettingsSnapshot(await self.logic.reset_settings(group=group))
        for tag in tags:
            if tag not in grouped_tags:
                snapshot = SettingsSnapshot(await self.logic.reset_settings(tag=tag))
        return snapshot
