from discord import Member
from app.service.main import BotService
from app.logic.chat import ChatLogic, ChatAccessError, ChatUnavailableError
from app.ds.buttons.chat import ChatIKB
from app.ds.text.chat import ChatText
from app.validate.ds import Answer


class ChatService(BotService):
    logic_class = ChatLogic
    ikb_cls = ChatIKB
    text = ChatText

    def member(self):
        if self.guild is None:
            raise ChatUnavailableError()
        member = self.user if isinstance(getattr(self, 'user', None), Member) else self.guild.get_member(self.ds_id)
        if member is None:
            raise ChatAccessError()
        return member

    async def check_access(self, admin_only=False):
        member = self.member()
        owner = self.guild.owner_id == self.ds_id
        admin = owner or member.guild_permissions.administrator
        if admin_only:
            if not admin:
                raise ChatAccessError()
            return
        values = await self.logic.settings(self.guild.id)
        if not (owner or (values['redact_setting'] == 'member') or
                (values['redact_setting'] == 'admin' and admin)):
            raise ChatAccessError()

    async def menu(self):
        self.member()
        return Answer(content=self.text.menu(), embed=self.text.card(self.guild), ephemeral=True,
                      view=self.IKB.screen(screen='menu'))

    async def show_settings(self, confirm=False):
        await self.check_access()
        data = await self.logic.settings(self.guild.id)
        return Answer(embed=self.text.settings(self.guild, data, confirm), ephemeral=True,
                      view=self.IKB.screen(screen='settings', data=data, confirm=confirm))

    async def save(self, changes):
        await self.check_access()
        await self.logic.save(self.guild.id, changes)
        try:
            return await self.show_settings()
        except ChatAccessError:
            return await self.menu()

    async def reset(self):
        await self.check_access()
        await self.logic.delete(self.guild.id)
        try:
            return await self.show_settings()
        except ChatAccessError:
            return await self.menu()

    async def delete(self, confirm=False):
        await self.check_access(admin_only=True)
        if not confirm:
            return Answer(content=self.text.delete_confirm(), ephemeral=True,
                          view=self.IKB.screen(screen='delete'))
        await self.logic.delete(self.guild.id)
        return await self.menu()
