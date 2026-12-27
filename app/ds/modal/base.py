from __future__ import annotations

from typing import Generic, TYPE_CHECKING, TypeVar

from discord import Interaction
from discord.ui import DesignerModal, Modal

from app.exception.base import ALienCallbackError, BotError, PythonError
from app.ds.chat_ttl import public_answer_ttl

if TYPE_CHECKING:
    from app.service.base import BaseService
    from app.validate.ds import Answer


Service = TypeVar('Service', bound='BaseService')


class ServiceModal(Generic[Service]):
    update_message = False
    ephemeral: bool | None = None

    def __init__(self, *, title: str, service_cls: type[Service], ds_id: int, timeout: float = 300):
        super().__init__(title=title, timeout=timeout)
        self.service_cls = service_cls
        self.ds_id = ds_id

    async def callback(self, interaction: Interaction):
        if interaction.user.id != self.ds_id:
            raise ALienCallbackError()
        if self.update_message:
            await interaction.response.defer(invisible=True)
        service = await self.service_cls.from_discord(interaction.user, interaction.guild)
        if not self.update_message:
            self._answer_ephemeral = service.response_ephemeral() if self.ephemeral is None else self.ephemeral
            await interaction.response.defer(
                ephemeral=self._answer_ephemeral,
                invisible=False,
            )
        await self.submit(interaction, service)

    async def submit(self, interaction: Interaction, service: Service):
        raise NotImplementedError

    async def answer(self, interaction: Interaction, answer: Answer):
        ttl = answer.delete_after
        if ttl is None and not getattr(self, '_answer_ephemeral', True):
            ttl = await public_answer_ttl(interaction.guild.id if interaction.guild else None)
        await interaction.edit_original_response(
            content=answer.content,
            embed=answer.embed,
            view=answer.view,
            delete_after=ttl,
        )

    async def on_error(self, error: Exception, interaction: Interaction):
        message = error.to_msg if isinstance(error, BotError) else PythonError.msg
        if interaction.response.is_done() and not self.update_message:
            await interaction.edit_original_response(content=message)
        else:
            ephemeral = True
            if interaction.user.id == self.ds_id:
                service = await self.service_cls.from_discord(interaction.user, interaction.guild)
                ephemeral = service.response_ephemeral() if self.ephemeral is None else self.ephemeral
            await interaction.respond(message, ephemeral=ephemeral)
        if not isinstance(error, BotError):
            raise error


class BaseModal(ServiceModal[Service], Modal):
    pass


class BaseDesignerModal(ServiceModal[Service], DesignerModal):
    pass
