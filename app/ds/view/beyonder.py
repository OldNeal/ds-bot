from __future__ import annotations

from functools import partial

from asyncio import Lock
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING

from discord import ButtonStyle, Interaction, SelectOption
from discord.ui import Button, Select

from app.ds.modal.beyonder import BeyonderModal
from app.ds.view.base import BaseView
from app.exception.base import ALienCallbackError
from app.validate.ds import Answer

if TYPE_CHECKING:
    from app.service.beyonder import BeyonderService


class BeyonderView(BaseView):
    servise: BeyonderService

    def __init__(self, service_cls: type[BeyonderService], ds_id: int, **kwargs):
        self.lock = Lock()
        super().__init__(service_cls, ds_id, **kwargs)
        self.timeout = 900

    def add_button(self, label, custom_id, callback, *, row=0, style=ButtonStyle.secondary):
        button = Button(label=label, custom_id=f'beyonder:{custom_id}', row=row, style=style)
        button.callback = callback
        self.add_item(button)

    def add_select(self, placeholder, custom_id, options, callback):
        select = Select(
            placeholder=placeholder, custom_id=f'beyonder:{custom_id}', row=0,
            options=[SelectOption(label=label[:100], value=str(value)) for label, value in options],
        )
        select.callback = callback
        self.add_item(select)

    async def interaction_check(self, interaction: Interaction) -> bool:
        if interaction.user.id != self.ds_id:
            raise ALienCallbackError()
        return True

    async def update(self, interaction: Interaction, action: Callable[[], Awaitable[Answer]]):
        await interaction.response.defer()
        async with self.lock:
            if self.is_finished():
                await interaction.followup.send(
                    'Это меню уже обновилось.', ephemeral=self.response_ephemeral(interaction),
                )
                return
            await super().interaction_check(interaction)
            await self.answer(interaction, self.complete(action))

    async def complete(self, action: Callable[[], Awaitable[Answer]]) -> Answer:
        answer = await action()
        self.stop()
        return answer


class BeyonderCardLinkView(BeyonderView):
    def add_items(self, user_id: int, list_context=None, label='↩️ К карточке потустороннего', row=2):
        self.user_id = user_id
        self.list_context = list_context
        self.add_button(label, 'open_card', self.open_card, row=row)

    async def open_card(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.info(self.user_id, self.list_context))


class BeyonderCardView(BeyonderView):
    def add_items(self, data, user_id: int, own_card: bool, list_context=None):
        self.user_id = user_id
        self.list_context = list_context
        beyonder = data.beyonder
        can_advance = beyonder is not None and beyonder.seq is not None and beyonder.seq >= 0
        if own_card and beyonder is None:
            self.add_button('🧪 Выпить зелье', 'drink_form', self.open_drink_form)
        elif own_card and can_advance:
            self.add_button('🚀 Продвинуться', 'prepare_upseq', self.prepare_upseq)

        self.add_button('⏱ Дата продвижения', 'time', self.open_time, row=1)
        self.add_button('📜 История продвижения', 'history', self.open_history, row=1)

        if own_card and beyonder is not None:
            if can_advance and data.points and data.points.study_method_action < 1:
                self.add_button('📖 Изучить метод действия', 'study_form', self.open_study_form, row=2)
            self.add_button('☠️ Потерять контроль', 'prepare_kill', self.prepare_kill, row=2, style=ButtonStyle.danger)

        if own_card and data.madness:
            self.add_button('🧘 Медитировать', 'meditate', self.meditate, row=3)
        self.add_button('🪪 Главная карточка', 'main_info', self.open_main_info, row=3)
        if list_context:
            self.add_button('↩️ Назад', 'return_to_list', self.return_to_list, row=3)

    async def prepare_upseq(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.prepare_upseq(self.user_id, None, False))

    async def open_time(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.time_info(self.user_id, self.list_context))

    async def open_history(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.history(self.user_id, self.list_context, True, 0))

    async def prepare_kill(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.prepare_kill(self.user_id, False))

    async def open_main_info(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.main_info(self.user_id, self.list_context))

    async def return_to_list(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.list(*self.list_context))

    async def meditate(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.meditation_menu(self.user_id))

    async def open_drink_form(self, interaction: Interaction):
        await self.open_form(interaction, '🧪 Выпить зелье', 'Название пути', 'drink_from_card')

    async def open_study_form(self, interaction: Interaction):
        await self.open_form(interaction, '📖 Изучить метод действия', 'Очки активности', 'study')

    async def open_form(self, interaction: Interaction, title: str, field: str, action: str):
        if self.is_finished():
            await interaction.respond(
                'Это меню уже обновилось.', ephemeral=self.response_ephemeral(interaction),
            )
            return
        await interaction.response.send_modal(
            BeyonderModal(title, field, self.service_cls, self.ds_id, action, (self.user_id,)),
        )


class BeyonderMeditationView(BeyonderCardLinkView):
    def add_items(self, user_id: int):
        self.user_id = user_id
        self.add_button('✏️ Ввести количество', 'meditation_form', self.form)
        self.add_button('⏫ Снять максимум', 'meditation_max', self.maximum)
        super().add_items(user_id, row=1)

    async def form(self, interaction: Interaction):
        await interaction.response.send_modal(BeyonderModal(
            '🧘 Медитация', 'Очки безумия', self.service_cls, self.ds_id,
            'prepare_meditation', (self.user_id,),
        ))

    async def maximum(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.prepare_meditation(self.user_id, 'max'))


class BeyonderMeditationConfirmView(BeyonderCardLinkView):
    def add_items(self, user_id: int, points: int):
        self.user_id, self.points = user_id, points
        self.add_button('✅ Подтвердить', 'meditation_confirm', self.confirm, style=ButtonStyle.success)
        super().add_items(user_id, row=1)

    async def confirm(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.confirm_meditation(self.user_id, self.points))


class BeyonderHistoryView(BeyonderCardLinkView):
    def add_items(self, user_id: int, list_context, show_restore: bool, page: int, max_page: int):
        self.show_restore = show_restore
        self.add_button_page(self.to_page, page, max_page)
        if show_restore:
            self.add_button('📥 Импортировать историю', 'restore_history', self.restore_history, row=2)
        super().add_items(user_id, list_context)

    async def to_page(self, interaction: Interaction):
        page = self.parse_page(interaction.custom_id)
        await self.update(
            interaction, lambda: self.servise.history(self.user_id, self.list_context, self.show_restore, page),
        )

    async def restore_history(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.restore_history(self.list_context))


class BeyonderUpseqView(BeyonderView):
    def add_items(self, user_id: int, choices: list[str], admin: bool, neighbors: list[str], seq=None):
        self.user_id = user_id
        self.seq = seq
        self.choices = choices
        self.admin = admin
        self.selected = choices[0]
        for index, name in enumerate(neighbors[:15]):
            button = Button(label=name[:80], row=index // 4, style=ButtonStyle.primary if name == self.selected else ButtonStyle.secondary)
            button.callback = partial(self.choose_neighbor, name)
            self.add_item(button)
        if self.selected not in neighbors:
            self.add_button(f'✅ {self.selected}'[:80], 'selected_path', self.noop, row=3)
        self.add_button('🌐 Все пути', 'all_paths', self.all_paths, row=4)
        self.add_button('🔍 Поиск', 'other_path', self.other_path, row=4)
        self.add_button('✅ Продвинуться', 'confirm_upseq', self.confirm, row=4, style=ButtonStyle.success)
        self.add_button('❌ Отмена', 'cancel_upseq', self.cancel, row=4)

    async def noop(self, interaction: Interaction):
        await interaction.response.defer()

    async def choose_neighbor(self, name, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.prepare_upseq(self.user_id, name, self.admin, self.seq))

    async def all_paths(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.promotion_paths(self.user_id, self.admin, selected=self.selected, seq=self.seq))

    async def other_path(self, interaction: Interaction):
        from app.ds.modal.beyonder import OtherPathModal
        await interaction.response.send_modal(OtherPathModal(self))

    async def select_path(self, interaction: Interaction):
        path = self.choices[int(interaction.data['values'][0])]
        await self.update(interaction, lambda: self.servise.prepare_upseq(self.user_id, path, self.admin, self.seq))

    async def confirm(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.confirm_upseq(self.user_id, self.choices[0], self.admin, self.seq))

    async def cancel(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.cancel_upseq(self.user_id))


class BeyonderKillView(BeyonderView):
    def add_items(self, user_id: int, admin: bool):
        self.user_id = user_id
        self.admin = admin
        self.add_button('✅ Да', 'confirm_kill', self.confirm, style=ButtonStyle.danger)
        self.add_button('❌ Нет', 'cancel_kill', self.cancel)

    async def confirm(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.confirm_kill(self.user_id, self.admin))

    async def cancel(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.cancel_kill(self.user_id))


class BeyonderTimeView(BeyonderCardLinkView):
    def add_items(self, user_id: int, list_context, can_advance: bool):
        if can_advance:
            self.add_button('🚀 Продвинуться', 'prepare_upseq', self.prepare_upseq)
        super().add_items(user_id, list_context, label='↩️ Назад', row=1)

    async def prepare_upseq(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.prepare_upseq(self.user_id, None, False))


class BeyonderListView(BeyonderView):
    def add_items(self, options, path_id: int, source_user_id: int | None, wiki_context, page: int, max_page: int):
        self.path_id = path_id
        self.source_user_id = source_user_id
        self.wiki_context = wiki_context
        self.list_context = (path_id, source_user_id, wiki_context, page)
        if options:
            self.add_select('👤 Открыть карточку потустороннего', 'list_card', options, self.open_card)
        self.add_button_page(self.to_page, page, max_page)
        if source_user_id is not None:
            self.add_button('↩️ К карточке потустороннего', 'source_card', self.return_to_card, row=2)
        if wiki_context is not None:
            self.add_button('↩️ Назад', 'wiki_path', self.return_to_wiki, row=2)

    async def open_card(self, interaction: Interaction):
        user_id = int(interaction.data['values'][0])
        await self.update(interaction, lambda: self.servise.info(user_id, self.list_context))

    async def to_page(self, interaction: Interaction):
        page = self.parse_page(interaction.custom_id)
        await self.update(
            interaction, lambda: self.servise.list(self.path_id, self.source_user_id, self.wiki_context, page),
        )

    async def return_to_card(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.info(self.source_user_id))

    async def return_to_wiki(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.wiki_path(self.path_id, self.wiki_context))


class PromotionPathsView(BeyonderView):
    def add_items(self, user_id, admin, paths, query=None, page=0, group=None, selected=None, seq=None):
        from app.ds.view.wiki import WikiView

        self.user_id = user_id
        self.seq = seq
        self.admin = admin
        self.query = query
        self.paths = paths
        self.page = page
        self.group = group
        self.selected = selected
        groups = WikiView.sorted_groups({p.group for p in paths}) if not query else []
        if groups and group not in groups:
            self.group = group = groups[0]
        visible = [p for p in paths if not group or p.group == group]
        shown = visible[page*20:(page+1)*20] if query else visible
        options = [SelectOption(label=p.name[:100], value=p.name) for p in shown]
        if options:
            select = WikiView.create_path_select(self, shown)
            select.row = 0
            select.callback = self.select_path
            self.add_item(select)
        if groups:
            selector = WikiView.create_group_select(self, groups, group)
            selector.row = 1
            selector.callback = self.select_group
            self.add_item(selector)
        if query and page:
            self.add_button('⬅️', 'prev', self.previous, row=2)
        if query and (page+1)*20 < len(visible):
            self.add_button('➡️', 'next', self.next, row=2)
        self.add_button('↩️ Назад', 'back', self.back, row=3)

    async def select_path(self, interaction: Interaction):
        path_id = int(interaction.data['values'][0])
        name = next(p.name for p in self.paths if p.path_id == path_id)
        await self.update(interaction, lambda: self.servise.prepare_upseq(self.user_id, name, self.admin, self.seq))

    async def select_group(self, interaction: Interaction):
        group = interaction.data['values'][0]
        await self.update(interaction, lambda: self.servise.promotion_paths(self.user_id, self.admin, group=group, selected=self.selected, seq=self.seq))

    async def previous(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.promotion_paths(self.user_id, self.admin, self.query, self.page-1, self.group, self.selected, self.seq))

    async def next(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.promotion_paths(self.user_id, self.admin, self.query, self.page+1, self.group, self.selected, self.seq))

    async def search(self, interaction: Interaction):
        from app.ds.modal.beyonder import OtherPathModal
        await interaction.response.send_modal(OtherPathModal(self))

    async def back(self, interaction: Interaction):
        await self.update(interaction, lambda: self.servise.prepare_upseq(self.user_id, self.selected, self.admin, self.seq))
