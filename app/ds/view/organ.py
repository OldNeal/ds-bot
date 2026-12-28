import asyncio

from discord import ButtonStyle, SelectOption
from discord.ui import Select

from app.ds.modal.organ import OrganModal
from app.ds.text.organ import EVENTS
from app.ds.view.base import BaseView


class OrganView(BaseView):
    def button(self, label, callback, row=None, *, emoji=None, style=ButtonStyle.secondary):
        self.add_control(f'organ:{self.mode}:{callback.__name__}', label, callback,
                         emoji=emoji, row=row, style=style)

    def select(self, placeholder, options, callback, row=None):
        if not options:
            return
        item = Select(placeholder=placeholder, options=options[:25], row=row,
                      custom_id=f'organ:{self.mode}:{callback.__name__}')
        item.callback = callback
        self.add_item(item)

    def add_items(self, mode, **kwargs):
        self.mode, self.state = mode, kwargs
        self._send_lock = asyncio.Lock()
        self._sent = False
        if mode == 'menu':
            self.button('Моя организация', self.my_organ, 0, emoji='🏛️')
            self.button('Моя карточка', self.my_member, 0, emoji='🪪')
            self.button('Все организации', self.list, 1, emoji='📜')
            self.button('Поиск', self.search_modal, 1, emoji='🔍')
            self.button('Создать организацию', self.create_modal, 1, emoji='➕')
            self.button('Топ по участникам', self.top, 2, emoji='🏆')
            self.button('В главное меню', self.main_menu, 3, emoji='↩️')
        elif mode == 'info':
            data = kwargs['data']
            organ = data.organ
            self.organ_id = organ.id
            permissions = data.for_buttons
            own = permissions and permissions.is_member and permissions.organ_id == organ.id
            self.button('Описание', self.description, 0, emoji='🪶')
            self.button('Участники', self.members, 0, emoji='👥')
            if own:
                self.button('Летопись', self.chronicle, 0, emoji='📜')
                if permissions.is_send_announcement:
                    self.button('Объявление', self.announcement_modal, 1, emoji='📣')
                if permissions.is_redact_setting:
                    self.button('Настройки', self.settings, 1, emoji='⚙️')
                if permissions.is_capture:
                    self.button('Захватить власть', self.capture, 1, emoji='👑')
                self.button('Выйти', self.exit_confirm, 2, emoji='🚪')
                if permissions.is_delete and organ.member_counts == 1:
                    self.button('Удалить', self.delete_confirm, 2, emoji='🗑️', style=ButtonStyle.danger)
            elif permissions and not permissions.is_member:
                self.button('Вступить', self.login, 1, emoji='🚪')
            self.button('Назад', self.back_from_info, 3, emoji='↩️')
        elif mode == 'organs':
            options = [SelectOption(label=o.name[:100], value=str(o.id), description=f'Участников: {o.member_counts}') for o in kwargs['organs']]
            self.select('Выберите организацию', options, self.organ_selected, 0)
            self.add_button_page(self.organ_page, kwargs['page'], kwargs['max_page'], 1)
            self.button('Поиск', self.search_modal, 2, emoji='🔍')
            self.button('Назад', self.menu, 2, emoji='↩️')
        elif mode == 'members':
            options = []
            for m in kwargs['members']:
                u = m.purpose or m.user
                label = u.name or f'Участник #{u.user_id}'
                options.append(SelectOption(label=label[:100], value=str(u.user_id), description=(f'Ранг: {m.member.rank_name}' if m.member else None)))
            self.select('Выберите участника', options, self.member_selected, 0)
            self.add_button_page(self.member_page, kwargs['page'], kwargs['max_page'], 1)
            self.button('Назад', self.back_info, 2, emoji='↩️')
        elif mode == 'member':
            data = kwargs['data']
            user = data.purpose or data.user
            self.user_id = user.user_id
            perms = data.for_buttons
            same = data.member and perms and data.member.organ_id == perms.organ_id
            if same:
                if perms.is_redact_rank and self.user_id != self.serving_actor_id(data):
                    self.button('Повысить', self.uprank, 0, emoji='➕')
                    self.button('Понизить', self.downrank, 0, emoji='➖')
                if perms.is_redact_titul:
                    self.button('Изменить титул', self.titul_modal, 1, emoji='🎖️')
                    if data.member.titul:
                        self.button('Удалить титул', self.titul_delete, 1, emoji='🗑️')
                if perms.is_give and self.user_id != self.serving_actor_id(data):
                    self.button('Передать', self.give_confirm, 2, emoji='👑')
                if perms.is_kick and self.user_id != self.serving_actor_id(data):
                    self.button('Исключить', self.kick_confirm, 2, emoji='🚪', style=ButtonStyle.danger)
            if data.member and data.member.organ_id:
                self.button('Организация', self.member_organ, 3, emoji='🏛️')
            self.button('Главная карточка', self.member_profile, 3, emoji='🪪')
            self.button('Назад', self.member_back, 3, emoji='↩️')
        elif mode == 'confirm':
            self.add_confirmation(
                'organ:confirm', self.confirm, self.cancel,
                danger=kwargs['action'] in ('delete', 'exit', 'kick', 'give'),
            )
        elif mode == 'back_info':
            self.button('Назад', self.back_info, 0, emoji='↩️')
        elif mode == 'chronicle':
            filters = [SelectOption(label='Все события', value='all')]
            for key, title in EVENTS.items():
                icon, label = title.split(' ', 1)
                filters.append(SelectOption(label=label[:100], emoji=icon, value=key))
            events = []
            for event in kwargs['events']:
                icon, label = EVENTS.get(event.event_type, '📌 Событие').split(' ', 1)
                events.append(SelectOption(
                    label=f'{label} · {event.occurred_at[:10]}'[:100], emoji=icon, value=str(event.id),
                ))
            self.select('Тип события', filters, self.event_filter, 0)
            self.select('Открыть запись', events, self.event_selected, 1)
            self.add_button_page(self.chronicle_page, kwargs['page'], kwargs['max_page'], 2)
            if kwargs.get('can_restore'):
                self.button('Восстановить', self.restore_confirm, 3, emoji='📥')
            self.button('Назад', self.back_info, 3, emoji='↩️')
        elif mode == 'event':
            self.button('Назад', self.back_chronicle, 0, emoji='↩️')
        elif mode == 'announcement_confirm':
            self.button('Отправить', self.send_announcement, 0, emoji='📣', style=ButtonStyle.success)
            self.button('Отмена', self.back_info, 0, emoji='❌')

    @staticmethod
    def serving_actor_id(data):
        return data.user.user_id

    async def menu(self, interaction):
        await self.answer(interaction, self.servise.menu())

    async def my_organ(self, interaction):
        await self.answer(interaction, self.servise.my_organ())

    async def my_member(self, interaction):
        await self.answer(interaction, self.servise.member())

    async def list(self, interaction):
        await self.answer(interaction, self.servise.list())

    async def top(self, interaction):
        await self.answer(interaction, self.servise.top())

    async def top_days(self, interaction):
        await self.answer(interaction, self.servise.top_days())

    async def main_menu(self, interaction):
        from app.service.menu import MenuService
        service = await MenuService.from_discord(interaction.user, interaction.guild)
        await self.answer(interaction, service.menu())

    async def search_modal(self, interaction):
        await interaction.response.send_modal(OrganModal(self, 'search', 'Поиск организации'))

    async def create_modal(self, interaction):
        await interaction.response.send_modal(OrganModal(self, 'create', 'Название организации'))

    async def announcement_modal(self, interaction):
        await interaction.response.send_modal(OrganModal(self, 'announcement', 'Текст объявления', (self.organ_id,), 700))

    async def titul_modal(self, interaction):
        await interaction.response.send_modal(OrganModal(self, 'titul_redact', 'Новый титул', (self.user_id, self.state.get('organ_id'))))

    async def description(self, interaction):
        await self.answer(interaction, self.servise.info_description(self.organ_id))

    async def members(self, interaction):
        await self.answer(interaction, self.servise.info_members(self.organ_id))

    async def chronicle(self, interaction):
        await self.answer(interaction, self.servise.chronicle(self.organ_id))

    async def login(self, interaction):
        await self.answer(interaction, self.servise.login(self.organ_id))

    async def capture(self, interaction):
        await self.answer(interaction, self.servise.perform('capture', self.organ_id))

    async def exit_confirm(self, interaction):
        await self.answer(interaction, self.servise.confirm('exit', self.organ_id))

    async def delete_confirm(self, interaction):
        await self.answer(interaction, self.servise.confirm('delete', self.organ_id))

    async def kick_confirm(self, interaction):
        await self.answer(interaction, self.servise.confirm('kick', self.state.get('organ_id'), self.user_id))

    async def give_confirm(self, interaction):
        await self.answer(interaction, self.servise.confirm('give', self.state.get('organ_id'), self.user_id))

    async def restore_confirm(self, interaction):
        await self.answer(interaction, self.servise.confirm('restore', self.state['organ_id']))

    async def uprank(self, interaction):
        await self.answer(interaction, self.servise.perform('uprank', self.state.get('organ_id'), self.user_id))

    async def downrank(self, interaction):
        await self.answer(interaction, self.servise.perform('downrank', self.state.get('organ_id'), self.user_id))

    async def titul_delete(self, interaction):
        await self.answer(interaction, self.servise.perform('titul_delete', self.state.get('organ_id'), self.user_id))

    async def confirm(self, interaction):
        await interaction.response.defer(invisible=True)
        async with self._send_lock:
            if self._sent:
                return
            result = await self.servise.perform(
                self.state['action'], self.state.get('organ_id'), self.state.get('user_id'))
            self._sent = True
            await self.answer(interaction, result)

    async def cancel(self, interaction):
        if self.state.get('user_id') is not None:
            await self.answer(interaction, self.servise.member(self.state['user_id'], self.state.get('organ_id')))
        elif self.state.get('organ_id') is not None:
            await self.answer(interaction, self.servise.info(self.state['organ_id']))
        else:
            await self.answer(interaction, self.servise.menu())

    async def back_info(self, interaction):
        await self.answer(interaction, self.servise.info(self.state['organ_id']))

    async def back_from_info(self, interaction):
        back = self.state.get('back')
        if back:
            kind, value, page = back
            await self.answer(interaction, self.servise.search(value, page) if kind == 'search' else getattr(self.servise, kind)(page))
        else:
            await self.answer(interaction, self.servise.menu())

    async def organ_selected(self, interaction):
        s = self.state
        await self.answer(interaction, self.servise.info(int(interaction.data['values'][0]), back=(s['kind'], s['value'], s['page'])))

    async def organ_page(self, interaction):
        s = self.state
        page = self.parse_page(interaction.custom_id)
        await self.answer(interaction, self.servise.search(s['value'], page) if s['kind'] == 'search' else getattr(self.servise, s['kind'])(page))

    async def member_selected(self, interaction):
        await self.answer(interaction, self.servise.member(int(interaction.data['values'][0]), self.state['organ_id'], self.state['page']))

    async def member_page(self, interaction):
        await self.answer(interaction, self.servise.info_members(self.state['organ_id'], self.parse_page(interaction.custom_id)))

    async def member_organ(self, interaction):
        await self.answer(interaction, self.servise.info(self.state['data'].member.organ_id))

    async def member_profile(self, interaction):
        from app.service.info import InfoService

        context = self.state.get('profile_context') or (None, None, None)
        service = await InfoService.from_discord(interaction.user, interaction.guild)
        await self.answer(interaction, service.info_by_user_id(
            self.user_id, context[0], context[1], beyonder_list_context=context[2],
        ))

    async def member_back(self, interaction):
        if self.state.get('profile_context') is not None:
            await self.member_profile(interaction)
        elif self.state.get('organ_id'):
            await self.answer(interaction, self.servise.info_members(self.state['organ_id'], self.state['page']))
        else:
            await self.answer(interaction, self.servise.menu())

    async def event_filter(self, interaction):
        value = interaction.data['values'][0]
        await self.answer(interaction, self.servise.chronicle(self.state['organ_id'], event_type=None if value == 'all' else value))

    async def event_selected(self, interaction):
        s = self.state
        await self.answer(interaction, self.servise.chronicle_event(s['organ_id'], int(interaction.data['values'][0]), s['page'], s['event_type']))

    async def chronicle_page(self, interaction):
        s = self.state
        await self.answer(interaction, self.servise.chronicle(s['organ_id'], self.parse_page(interaction.custom_id), s['event_type']))

    async def back_chronicle(self, interaction):
        s = self.state
        await self.answer(interaction, self.servise.chronicle(s['organ_id'], s['page'], s['event_type']))

    async def send_announcement(self, interaction):
        async with self._send_lock:
            if self._sent:
                await interaction.response.send_message('Объявление уже отправлено.', ephemeral=True)
                return
            await interaction.response.defer()
            answer = await self.servise.send_announcement(self.state['organ_id'], self.state['value'])
            self._sent = True
            await self.answer(interaction, answer)

    async def settings(self, interaction):
        from app.service.settings import SettingsService
        service = await SettingsService.from_discord(interaction.user, interaction.guild)
        await self.answer(interaction, service.show('organ', self.organ_id))
