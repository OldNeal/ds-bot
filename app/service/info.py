from functools import partial
from io import BytesIO

from discord import File, Interaction
from discord.ui import Button

from app.card import CardRenderError, render_info
from app.core.schemas import AnswerProfileInfo
from app.ds.buttons.beyonder import BeyonderIKB
from app.ds.text.info import InfoText
from app.ds.view.achievement import add_achievement_button
from app.ds.view.user import add_profile_button
from app.exception.info import InfoPhotoError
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
        return self.card(await self.logic.info(ds_id))

    async def info_by_user_id(
        self, user_id: int, platform: str | None = None, list_context: UserListContext | None = None,
        *, beyonder_list_context=None,
    ) -> Answer:
        data = await self.logic.info_by_user_id(user_id)
        return self.card(
            data, platform=platform, list_context=list_context, beyonder_list_context=beyonder_list_context,
        )

    def card(
        self, data: AnswerProfileInfo, *, platform: str | None = None,
        list_context: UserListContext | None = None,
        beyonder_list_context=None, photo_mode: bool = False,
    ) -> Answer:
        user_id = (data.purpose or data.user).user_id
        view = BeyonderIKB(BeyonderService, self.ds_id).card_link(user_id, beyonder_list_context)
        add_profile_button(view, user_id, platform, list_context)
        view.clear_attachments_on_answer = True
        button = Button(
            label='Текстовая карточка' if photo_mode else 'Фото-карточка',
            emoji='📄' if photo_mode else '📷', row=0,
            custom_id='info:text' if photo_mode else 'info:photo',
        )
        button.callback = partial(
            self.open_text if photo_mode else self.open_photo,
            profile=data, platform=platform, list_context=list_context,
            beyonder_list_context=beyonder_list_context,
        )
        view.add_item(button)
        if data.member:
            member = Button(label='Участник', emoji='🏛️', row=1, custom_id='info:member')
            member.callback = partial(self.open_member, user_id=user_id)
            view.add_item(member)
        if user_id == self.logic.user_id:
            inventory = Button(label='Инвентарь', emoji='🎒', row=1)
            inventory.callback = self.open_inventory
            view.add_item(inventory)
            add_achievement_button(view)
            effects = Button(label='Эффекты', emoji='✨', row=1, custom_id='info:buffs')
            effects.callback = self.open_buffs
            view.add_item(effects)
        return Answer(
            embed=None if photo_mode else self.text.render(data),
            view=view,
            ephemeral=True,
        )

    async def open_member(self, interaction: Interaction, *, user_id: int):
        from app.service.organ import OrganService
        await interaction.response.defer(ephemeral=True, invisible=False)
        service = await OrganService.from_discord(interaction.user, interaction.guild)
        answer = await service.member(user_id)
        await interaction.edit_original_response(content=answer.content, embed=answer.embed, view=answer.view)

    async def open_photo(self, interaction: Interaction, *, profile: AnswerProfileInfo, **context):
        await interaction.response.defer(invisible=True)
        try:
            png = await render_info(profile)
        except CardRenderError as error:
            raise InfoPhotoError() from error

        view = self.card(profile, photo_mode=True, **context).view
        user_id = (profile.purpose or profile.user).user_id
        with BytesIO(png) as stream:
            file = File(stream, filename=f'info-{user_id}.png')
            try:
                await interaction.edit_original_response(content=None, embed=None, attachments=[], file=file, view=view)
            finally:
                file.close()

    async def open_text(self, interaction: Interaction, *, profile: AnswerProfileInfo, **context):
        await interaction.response.defer(invisible=True)
        answer = self.card(profile, **context)
        await interaction.edit_original_response(
            content=answer.content, embed=answer.embed, view=answer.view, attachments=[],
        )

    @staticmethod
    async def open_buffs(interaction: Interaction):
        from app.service.buff import BuffService

        await interaction.response.defer(invisible=True)
        service = await BuffService.from_discord(interaction.user, interaction.guild)
        answer = await service.collection()
        await interaction.edit_original_response(content=answer.content, embed=answer.embed, view=answer.view, attachments=[])

    @staticmethod
    async def open_inventory(interaction: Interaction):
        service = await ItemService.from_discord(interaction.user, interaction.guild)
        await interaction.response.defer(
            ephemeral=service.response_ephemeral(), invisible=False,
        )
        answer = await service.show_list('inventory', profile=InfoService.open_profile)
        await interaction.edit_original_response(content=answer.content, embed=answer.embed, view=answer.view, attachments=[])

    @classmethod
    async def open_profile(cls, interaction: Interaction) -> Answer:
        service = await cls.from_discord(interaction.user, interaction.guild)
        return await service.info()
