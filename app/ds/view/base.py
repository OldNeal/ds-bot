from __future__ import annotations

from discord import ButtonStyle, Interaction
from discord.ui import View, Item, Button
from typing import TYPE_CHECKING, Any, Coroutine

from app.exception.base import BotError, PythonError, ALienCallbackError
from app.validate.ds import Answer
from app.ds.chat_ttl import public_answer_ttl

if TYPE_CHECKING:
    from app.service.base import BaseService

class BaseView(View):
    clear_attachments_on_answer = False

    def __init__(self, service_cls: type[BaseService], ds_id: int, is_author_check: bool = True, **kwargs):
        super().__init__(timeout=None, disable_on_timeout=False)
        self.service_cls = service_cls
        self.ds_id = ds_id
        self.is_author_check = is_author_check
        self.page = 0
        self.max_page = 0
        self.add_items(**kwargs)

    def add_items(self, **kwargs):
        pass

    def add_control(
        self, custom_id: str, label: str | None, callback, *,
        emoji: str | None = None, row: int | None = 0, style: ButtonStyle = ButtonStyle.secondary,
    ) -> None:
        button = Button(custom_id=custom_id, label=label, emoji=emoji, row=row, style=style)
        button.callback = callback
        self.add_item(button)

    def add_confirmation(self, prefix: str, confirm, cancel, *, danger: bool = False, row: int = 0) -> None:
        self.add_control(f'{prefix}:confirm', 'Подтвердить', confirm, emoji='✅', row=row,
                         style=ButtonStyle.danger if danger else ButtonStyle.success)
        self.add_control(f'{prefix}:cancel', 'Отмена', cancel, emoji='❌', row=row)

    async def interaction_check(self, interaction: Interaction):
        if self.is_author_check and interaction.user.id != self.ds_id:
            raise ALienCallbackError()
        self.servise = await self.service_cls.from_discord(interaction.user, interaction.guild)
        self.servise.botlog.callback(interaction.custom_id, interaction.data)
        return True

    async def on_error(self, error, item: Item, interaction: Interaction):
        await interaction.respond(
            error.to_msg if isinstance(error, BotError) else PythonError.msg,
            ephemeral=self.response_ephemeral(interaction),
        )
        if not isinstance(error, BotError):
            raise error

    def response_ephemeral(self, interaction: Interaction) -> bool:
        if self.is_author_check and interaction.user.id != self.ds_id:
            return True
        service = getattr(self, 'servise', None)
        if service is None or service.ds_id != interaction.user.id:
            return True
        return service.response_ephemeral()

    def create_button_page(self, page: int = 0, max_page: int = 0, row: int = 1):
        last_page = max(0, max_page - 1)
        back_page_10 = Button(emoji='⏮️', custom_id=f'back_page_10:{max(0, page - 5)}', disabled=page <= 0, row=row)
        back_page = Button(emoji='◀️', custom_id=f'back_page:{max(0, page - 1)}', disabled=page <= 0, row=row)
        this_page = Button(label=f'Страница {page + 1} из {max_page}', emoji='📄',
                           custom_id=f'page:{page}', disabled=True, row=row)
        next_page = Button(emoji='▶️', custom_id=f'next_page:{min(last_page, page + 1)}', disabled=page >= last_page, row=row)
        next_page_10 = Button(emoji='⏭️', custom_id=f'next_page_10:{min(last_page, page + 5)}', disabled=page >= last_page, row=row)
        return back_page_10, back_page, this_page, next_page, next_page_10

    def add_button_page(self, callback, page: int = 0, max_page: int = 0, row: int = 1):
        self.page = page
        self.max_page = max_page
        if max_page > 1:
            page_buttons = self.create_button_page(page, max_page, row)
            for page_button in page_buttons:
                page_button.callback = callback
                self.add_item(page_button)

    def parse_page(self, custom_id: str):
        return int(custom_id.split(':')[1])

    async def answer(self, interaction: Interaction, result: Answer | Coroutine[Any, Any, Answer]):
        answer = result if isinstance(result, Answer) else await result
        edit_message = (
            interaction.edit_original_response
            if interaction.response.is_done()
            else interaction.response.edit_message
        )
        ttl = answer.delete_after
        message = getattr(interaction, 'message', None)
        if ttl is None and message and not message.flags.ephemeral:
            ttl = await public_answer_ttl(interaction.guild.id if interaction.guild else None)
        await edit_message(
            content=answer.content,
            embed=answer.embed,
            view=answer.view,
            **({'attachments': []} if self.clear_attachments_on_answer else {}),
            delete_after=ttl
            )
        return interaction
