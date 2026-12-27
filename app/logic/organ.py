from app.core import schemas
from app.exception.beyonder import BeyonderActorNotFoundError, BeyonderDiscordUserNotFoundError
from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class OrganLogic(BaseLogic):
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

    async def info_members(self, organ_id=None, page=0):
        return await self.client.organ_info_members(id=organ_id, page=page)

    async def info_description(self, organ_id=None):
        return await self.client.organ_info_description(id=organ_id)

    async def search(self, value, page=0):
        return await self.client.organ_search(name=value, page=page)

    async def list(self, page=0):
        return await self.client.organ_list(page=page)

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
