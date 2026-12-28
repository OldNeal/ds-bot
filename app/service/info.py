from discord import Interaction
from discord.ui import Button

from app.core.schemas import AnswerProfileInfo
from app.ds.buttons.beyonder import BeyonderIKB
from app.ds.text.info import InfoText
from app.ds.view.achievement import add_achievement_button
from app.ds.view.info import InfoInvitationView
from app.ds.view.user import add_profile_button
from app.service.user import UserListContext
from app.logic.info import InfoLogic
from app.service.base import BaseService
from app.service.beyonder import BeyonderService
from app.service.items import ItemService
from app.validate.ds import Answer


class InfoService(BaseService):
    logic_class: type[InfoLogic] = InfoLogic
    logic: InfoLogic
    text: type[InfoText] = InfoText

    async def info(self, ds_id: int | None = None) -> Answer:
        return await self.card(await self.logic.info(ds_id))

    async def info_by_user_id(
        self, user_id: int, platform: str | None = None, list_context: UserListContext | None = None,
        *, beyonder_list_context=None,
    ) -> Answer:
        data = await self.logic.info_by_user_id(user_id)
        return await self.card(
            data, platform=platform, list_context=list_context, beyonder_list_context=beyonder_list_context,
        )

    async def card(
        self, data: AnswerProfileInfo, *, platform: str | None = None,
        list_context: UserListContext | None = None,
        beyonder_list_context=None,
    ) -> Answer:
        user_id = (data.purpose or data.user).user_id
        view = BeyonderIKB(BeyonderService, self.ds_id).card_link(user_id, beyonder_list_context)
        add_profile_button(view, user_id, platform, list_context)
        if data.member:
            async def open_member(interaction: Interaction):
                from app.service.organ import OrganService

                await interaction.response.defer(invisible=True)
                service = await OrganService.from_discord(interaction.user, interaction.guild)
                await view.answer(interaction, service.member(
                    user_id, profile_context=(platform, list_context, beyonder_list_context),
                ))

            member = Button(label='Участник', emoji='🏛️', row=0, custom_id='info:member')
            member.callback = open_member
            view.add_item(member)
        elif user_id != self.logic.user_id:
            permissions = await self.logic.organ_permissions()
            if permissions and permissions.is_invite:
                async def invite(interaction: Interaction):
                    confirm = InfoInvitationView(
                        InfoService, self.ds_id, user_id=user_id, platform=platform,
                        list_context=list_context, beyonder_list_context=beyonder_list_context,
                    )
                    await view.answer(interaction, Answer(
                        content=f'📨 Пригласить игрока ID {user_id} в организацию?',
                        view=confirm, ephemeral=True,
                    ))

                invitation = Button(label='Пригласить в организацию', emoji='📨', row=1, custom_id='info:invite')
                invitation.callback = invite
                view.add_item(invitation)
        if user_id == self.logic.user_id:
            inventory = Button(label='Инвентарь', emoji='🎒', row=1)
            inventory.callback = self.open_inventory
            view.add_item(inventory)
            add_achievement_button(view)
            effects = Button(label='Эффекты', emoji='✨', row=1, custom_id='info:buffs')
            effects.callback = self.open_buffs
            view.add_item(effects)
        return Answer(
            embed=self.text.render(data),
            view=view,
            ephemeral=True,
        )

    @staticmethod
    async def open_buffs(interaction: Interaction):
        from app.service.buff import BuffService

        await interaction.response.defer(invisible=True)
        service = await BuffService.from_discord(interaction.user, interaction.guild)
        answer = await service.collection()
        await interaction.edit_original_response(content=answer.content, embed=answer.embed, view=answer.view)

    @staticmethod
    async def open_inventory(interaction: Interaction):
        service = await ItemService.from_discord(interaction.user, interaction.guild)
        await interaction.response.defer(
            ephemeral=service.response_ephemeral(), invisible=False,
        )
        answer = await service.show_list('inventory', profile=InfoService.open_profile)
        await interaction.edit_original_response(content=answer.content, embed=answer.embed, view=answer.view)

    @classmethod
    async def open_profile(cls, interaction: Interaction) -> Answer:
        service = await cls.from_discord(interaction.user, interaction.guild)
        return await service.info()
