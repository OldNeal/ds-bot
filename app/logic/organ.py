from app.core import schemas
from app.exception.beyonder import BeyonderActorNotFoundError, BeyonderDiscordUserNotFoundError
from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class OrganLogic(BaseLogic):
    async def invitation_list(self, scope, page=0):
        return await self.client.organ_invitation_list(scope=scope, page=page, per_page=10)

    async def invitation_create(self, target):
        return await self.client.organ_invitation_create(purpose_user_id=target)

    async def invitation_accept(self, token):
        return await self.client.organ_invitation_accept(invitation_id=token)

    async def invitation_decline(self, token):
        return await self.client.organ_invitation_decline(invitation_id=token)

    async def invitation_revoke(self, token):
        return await self.client.organ_invitation_revoke(invitation_id=token)

    async def application_list(self, scope, page=0):
        return await self.client.organ_application_list(scope=scope, page=page, per_page=10)

    async def application_create(self, target):
        return await self.client.organ_application_create(organ_id=target)

    async def application_accept(self, token):
        return await self.client.organ_application_accept(application_id=token)

    async def application_decline(self, token):
        return await self.client.organ_application_decline(application_id=token)

    async def application_revoke(self, token):
        return await self.client.organ_application_revoke(application_id=token)

    async def resolve_target(self, discord_id=None, user_id=None):
        if user_id is not None:
            return user_id
        if discord_id is None or discord_id == self.ds_id:
            if self.user_id is None:
                raise BeyonderActorNotFoundError()
            return self.user_id
        target = await self.store.user.get_user_id_by_ds_id(discord_id)
        if target is None:
            raise BeyonderDiscordUserNotFoundError()
        return target

    async def member(self, user_id=None):
        return await self.client.organ_member(purpose_user_id=user_id)

    async def info(self, organ_id=None, user_id=None):
        return await self.client.organ_info(id=organ_id, member_user_id=user_id)

    async def buffs(self, page=0):
        return await self.client.organ_buff_list(history=False, page=page, per_page=5)

    async def info_members(self, organ_id=None, page=0):
        return await self.client.organ_info_members(id=organ_id, page=page)

    async def info_description(self, organ_id=None):
        return await self.client.organ_info_description(id=organ_id)

    async def search(self, value, page=0, *, applications_only=False):
        return await self.client.organ_search(name=value, page=page, applications_only=applications_only)

    async def list(self, page=0, *, applications_only=False):
        return await self.client.organ_list(page=page, applications_only=applications_only)

    async def top_members(self, page=0):
        return await self.client.organ_top_members(page=page)

    async def top_days(self, page=0):
        return await self.client.organ_top_days(page=page)

    async def login(self, organ_id):
        return await self.client.organ_login(id=organ_id)

    async def create(self, name):
        return await self.client.organ_create(name=name)

    async def exit(self):
        return await self.client.organ_exit()

    async def delete(self, organ_id):
        return await self.client.organ_delete(id=organ_id)

    async def capture(self):
        return await self.client.organ_capture()

    async def uprank(self, user_id, rank=None):
        return await self.client.organ_uprank(purpose_user_id=user_id, rank=rank)

    async def downrank(self, user_id, rank=None):
        return await self.client.organ_downrank(purpose_user_id=user_id, rank=rank)

    async def kick(self, user_id):
        return await self.client.organ_kick(purpose_user_id=user_id)

    async def titul_redact(self, user_id, titul):
        return await self.client.organ_titul_redact(purpose_user_id=user_id, titul=titul)

    async def titul_delete(self, user_id):
        return await self.client.organ_titul_delete(purpose_user_id=user_id)

    async def give(self, user_id):
        return await self.client.organ_give(purpose_user_id=user_id)

    async def settings(self):
        return await self.client.organ_settings_values()

    async def settings_detail(self):
        return await self.client.organ_settings()

    async def settings_redact(self, data):
        return await self.client.organ_settings_redact(data=schemas.QueryOrganSetting(parametrs=data))

    async def settings_default(self, parametr=None, group=None, is_all=False):
        value = schemas.OrganSettingDefault(parametr=parametr, group=group, is_all=is_all)
        return await self.client.organ_settings_default(data=schemas.QueryOrganSettingDefault(to_default=value))

    async def quest(self):
        return await self.client.organ_quest()

    async def warehouses(self):
        return await self.client.warehouse_list()

    async def warehouse_contents(self, warehouse_id, page=0):
        return await self.client.warehouse_contents(warehouse_id=warehouse_id, page=page, per_page=10)

    async def warehouse_inventory(self, page):
        return await self.client.item_inventory(page=page, per_page=10)

    async def warehouse_create(self, name):
        return await self.client.warehouse_create(data=schemas.WarehouseName(name=name))

    async def warehouse_rename(self, warehouse_id, name):
        return await self.client.warehouse_rename(warehouse_id=warehouse_id, data=schemas.WarehouseName(name=name))

    async def warehouse_delete(self, warehouse_id):
        return await self.client.warehouse_delete(warehouse_id=warehouse_id)

    async def warehouse_transfer(self, item_id, quantity, source_warehouse_id=None, target_warehouse_id=None):
        data = schemas.WarehouseTransfer(item_id=item_id, quantity=quantity,
                                         source_warehouse_id=source_warehouse_id,
                                         target_warehouse_id=target_warehouse_id)
        return await self.client.warehouse_transfer(data=data)

    async def warehouse_settings(self, warehouse_id):
        return await self.client.warehouse_settings(warehouse_id=warehouse_id)

    async def warehouse_settings_values(self, warehouse_id):
        return await self.client.warehouse_settings_values(warehouse_id=warehouse_id)

    async def warehouse_settings_redact(self, warehouse_id, values):
        return await self.client.warehouse_settings_redact(
            warehouse_id=warehouse_id, data=schemas.QueryOrganSetting(parametrs=values))

    async def warehouse_reset(self, warehouse_id):
        reset = schemas.WarehouseSettingDefault(parametr=None, group=None, is_all=True)
        return await self.client.warehouse_settings_default(
            warehouse_id=warehouse_id, data=schemas.QueryWarehouseSettingDefault(to_default=reset))

    async def warehouse_access(self, warehouse_id, member_user_id):
        return await self.client.warehouse_access_get(warehouse_id=warehouse_id, member_user_id=member_user_id)

    async def warehouse_access_replace(self, warehouse_id, member_user_id, values):
        return await self.client.warehouse_access_replace(
            warehouse_id=warehouse_id, member_user_id=member_user_id,
            data=schemas.WarehouseAccessOverride(**values))

    async def quest_ranking(self, weeks_ago=0, page=0):
        return await self.client.organ_quest_ranking(weeks_ago=weeks_ago, page=page, per_page=10)

    async def chronicle(self, organ_id, page=0, event_type=None):
        return await self.client.organ_chronicle(organ_id=organ_id, page=page, per_page=8, event_type=event_type)

    async def chronicle_event(self, organ_id, event_id):
        return await self.client.organ_chronicle_event(organ_id=organ_id, event_id=event_id)

    async def restore_chronicle(self):
        return await self.client.organ_chronicle_restore()

    async def announcement_access(self):
        return await self.client.organ_announcement_access()

    async def announcement_send(self, text):
        return await self.client.organ_announcement_send(data=schemas.QueryOrganAnnouncement(text=text))
