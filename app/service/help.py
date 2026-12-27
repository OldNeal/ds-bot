from copy import copy

from discord import Embed, HTTPException, InteractionContextType, IntegrationType, SlashCommand
from discord.errors import CheckFailure

from app.core.schemas import SettingGroupMetadata, SettingParametrMetadata, SettingTypeMetadata
from app.ds.buttons.help import HelpIKB
from app.ds.text.help import HelpText
from app.logic.help import HelpLogic
from app.service.main import BotService
from app.validate.ds import Answer


class HelpService(BotService):
    logic_class = HelpLogic
    text = HelpText
    ikb_cls = HelpIKB
    IKB: HelpIKB

    def main(self):
        return Answer(content='📚 Меню справки', view=self.IKB.help(), ephemeral=True)

    def back_to_menu(self):
        from app.service.menu import MenuService

        return MenuService(
            self.user, self.guild, user_id=self.logic.user_id, request_id=self.request_id,
        ).menu()

    def section(self, screen, title, sections, page=0, **kwargs):
        pages = self.text.pages(sections)
        return self.section_page(screen, title, pages, page, **kwargs)

    def section_page(self, screen, title, pages, page, **kwargs):
        return Answer(
            embed=Embed(title=title, description=pages[page], colour=self.text.old_neal_color()),
            view=self.IKB.help(screen, title=title, pages=pages, page=page, **kwargs),
            ephemeral=True,
        )

    async def available_commands(self, interaction):
        ctx = await interaction.client.get_application_context(copy(interaction))
        ctx.service = self
        ctx.user_id = self.logic.user_id
        overrides = {}
        if (
            interaction.guild_id and interaction.is_guild_authorised()
            and interaction.permissions.use_application_commands
            and not interaction.permissions.administrator
        ):
            try:
                entries = await interaction.client.http.get_guild_application_command_permissions(
                    interaction.application_id, interaction.guild_id,
                )
                overrides = {int(entry['id']): entry['permissions'] for entry in entries}
            except HTTPException as error:
                self.botlog.logger.warning('Не удалось получить права команд Discord', error=str(error))
        available = {}
        for command in interaction.client.walk_application_commands():
            if isinstance(command, SlashCommand) and await self.command_available(command, ctx, overrides):
                available[command.qualified_name] = command.description
        return [f'`/{name}` — {description}' for name, description in sorted(available.items())]

    async def commands(self, interaction):
        lines = await self.available_commands(interaction)
        return self.section('commands', '📜 Все команды', lines or ['Нет доступных команд.'])

    async def command_available(self, command, ctx, overrides):
        root = command
        while root.parent is not None:
            root = root.parent
        interaction = ctx.interaction
        if root.guild_ids and interaction.guild_id not in root.guild_ids:
            return False
        context = interaction.context
        if context is None:
            context = InteractionContextType.guild if interaction.guild_id else InteractionContextType.bot_dm
        if root.contexts and context not in root.contexts:
            return False
        if root.integration_types and context == InteractionContextType.guild:
            if not (
                IntegrationType.guild_install in root.integration_types and interaction.is_guild_authorised()
                or IntegrationType.user_install in root.integration_types and interaction.is_user_authorised()
            ):
                return False
        if interaction.guild_id:
            entries = overrides.get(root.id, overrides.get(interaction.application_id, ()))
            if not self.guild_command_available(interaction, root.default_member_permissions, entries):
                return False
        if root.name == 'promo_list' and interaction.guild_id:
            return False
        if root.name in {'history_add', 'buff', 'promo_create'}:
            if interaction.guild_id or not self.ds_id_in_admins:
                return False
        if root.name in {'activity_reset', 'activity_reset_global'} and not self.ds_id_in_admins:
            return False
        if command.qualified_name in {'item give', 'item take'}:
            if self.logic.user_id not in self.settings.item_admin_user_ids:
                return False
        ctx.command = command
        try:
            return await command.can_run(ctx)
        except CheckFailure:
            return False

    @staticmethod
    def guild_command_available(interaction, required, entries):
        permissions = interaction.permissions
        if permissions.administrator:
            return True
        if not permissions.use_application_commands:
            return False
        if not entries:
            return required is None or bool(required.value and permissions.is_superset(required))

        overrides = {(entry['type'], int(entry['id'])): entry['permission'] for entry in entries}
        channel_id = getattr(interaction.channel, 'parent_id', None) or interaction.channel_id
        if not overrides.get((3, channel_id), overrides.get((3, interaction.guild_id - 1), True)):
            return False
        user_permission = overrides.get((2, interaction.user.id))
        if user_permission is not None:
            return user_permission
        role_permissions = [
            overrides[1, role.id] for role in interaction.user.roles
            if role.id != interaction.guild_id and (1, role.id) in overrides
        ]
        if role_permissions:
            return any(role_permissions)
        default = required is None or bool(required.value and permissions.is_superset(required))
        return overrides.get((1, interaction.guild_id), default)

    async def beyonder_system(self):
        data = await self.logic.beyonder_system()
        return self.section(
            'beyonder', '⚗️ Система потусторонних', self.text.beyonder_system(data),
        )

    async def settings_help(self):
        return self.settings_section(await self.logic.settings_metadata())

    def settings_section(self, data, setting_type=None, group_tag=None):
        types = {tag: SettingTypeMetadata.model_validate(data.type_info[tag]) for tag in data.types}
        if setting_type not in types:
            setting_type = next(iter(types), None)

        parameters = [
            SettingParametrMetadata.model_validate(parameter)
            for parameter in data.types.get(setting_type, {}).values()
            if not parameter['is_hidden']
        ]
        used_groups = {parameter.group for parameter in parameters}
        groups = {
            tag: SettingGroupMetadata.model_validate(group)
            for tag, group in data.groups.items()
            if tag in used_groups
        }
        if group_tag not in groups:
            group_tag = next(iter(groups), None)

        return self.section(
            'settings', '⚙️ Параметры настроек',
            self.text.settings_group(
                types.get(setting_type), groups.get(group_tag),
                [parameter for parameter in parameters if parameter.group == group_tag],
            ),
            settings_options=(data, types, groups, setting_type, group_tag),
        )

    def madness_help(self):
        return self.section('madness', '🌀 Безумие', self.text.madness())
