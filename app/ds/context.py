from __future__ import annotations

from typing import TYPE_CHECKING, Generic, TypeVar

from discord import ApplicationContext, Interaction, Message
from discord.ext import commands

if TYPE_CHECKING:
    from app.service.base import BaseService

ServiceT = TypeVar('ServiceT', bound='BaseService')


class SlashContext(ApplicationContext, Generic[ServiceT]):
    service: ServiceT
    user_id: int | None

    async def respond(self, *args, ephemeral: bool = False, **kwargs):
        service = getattr(self, 'service', None)
        if service is not None and not self.interaction.response.is_done():
            ephemeral = service.response_ephemeral(ephemeral)
        return await super().respond(*args, ephemeral=ephemeral, **kwargs)

    async def defer_answer(self):
        await self.defer(ephemeral=self.service.response_ephemeral())


class PrefixContext(commands.Context, Generic[ServiceT]):
    service: ServiceT
    user_id: int | None


class DiscordBot(commands.Bot):
    def setup_cogs(self) -> None:
        from app.ds.cogs import cogs

        for cog_cls in cogs:
            self.add_cog(cog_cls(self))

    async def get_application_context(self, interaction: Interaction, cls=SlashContext):
        return await super().get_application_context(interaction, cls=cls)

    async def get_context(self, message: Message, *, cls=PrefixContext):
        return await super().get_context(message, cls=cls)
