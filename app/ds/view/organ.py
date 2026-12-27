import asyncio

from discord import Interaction, SelectOption
from discord.ui import Button, Select, InputText

from app.ds.modal.base import BaseModal
from app.ds.text.organ import EVENTS
from app.ds.view.base import BaseView


class OrganModal(BaseModal):
    update_message = True

    def __init__(self, view, action, label, args=(), limit=100):
        super().__init__(title=label, service_cls=view.service_cls, ds_id=view.ds_id)
        self.action, self.args = action, args
        if action == 'announcement':
            self.update_message = False
            self.ephemeral = True
        self.value = InputText(label=label, max_length=limit)
        self.add_item(self.value)

    async def submit(self, interaction, service):
        await self.answer(interaction, await getattr(service, self.action)(*self.args, self.value.value.strip()))


class OrganView(BaseView):
    def button(self, label, callback, row=None, style=None):
        kwargs = {'label': label, 'row': row}
        if style is not None:
            kwargs['style'] = style
        item = Button(**kwargs)
        item.callback = callback
        self.add_item(item)

    def select(self, placeholder, options, callback, row=None):
        if not options:
            return
        item = Select(placeholder=placeholder, options=options[:25], row=row)
        item.callback = callback
        self.add_item(item)

    def add_items(self, mode, **kwargs):
        self.mode, self.state = mode, kwargs
        self._send_lock = asyncio.Lock()
        self._sent = False
        if mode == 'menu':
            self.button('🏛️ Моя организация', self.my_organ, 0)
            self.button('📜 Все организации', self.list, 0)
            self.button('🏆 Топ', self.top, 0)
            self.button('🔎 Поиск', self.search_modal, 1)
            self.button('➕ Создать', self.create_modal, 1)
            self.button('🎎 Мой участник', self.my_member, 1)
            self.button('🏆 Топ по возрасту', self.top_days, 2)
            self.button('↩️ В главное меню', self.main_menu, 2)
        elif mode == 'info':
            data = kwargs['data']
            organ = data.organ
            self.organ_id = organ.id
            permissions = data.for_buttons
            own = permissions and permissions.is_member and permissions.organ_id == organ.id
            self.button('🪶 Описание', self.description, 0)
            self.button('👥 Участники', self.members, 0)
            if own:
                self.button('📜 Летопись', self.chronicle, 0)
                if permissions.is_send_announcement:
                    self.button('📣 Объявление', self.announcement_modal, 1)
                if permissions.is_redact_setting:
                    self.button('⚙️ Настройки', self.settings, 1)
                if permissions.is_capture:
                    self.button('👑 Захватить власть', self.capture, 1)
                self.button('🚪 Выйти', self.exit_confirm, 2)
                if permissions.is_delete and organ.member_counts == 1:
                    self.button('🗑️ Удалить', self.delete_confirm, 2)
            elif permissions and not permissions.is_member:
                self.button('🚪 Вступить', self.login, 1)
            self.button('↩️ Назад', self.back_from_info, 3)
        elif mode == 'organs':
            options = [SelectOption(label=o.name[:100], value=str(o.id), description=f'Участников: {o.member_counts}') for o in kwargs['organs']]
            self.select('Выберите организацию', options, self.organ_selected, 0)
            self.add_button_page(self.organ_page, kwargs['page'], kwargs['max_page'], 1)
            self.button('🔎 Поиск', self.search_modal, 2)
            self.button('↩️ Меню', self.menu, 2)
        elif mode == 'members':
            options = []
            for m in kwargs['members']:
                u = m.purpose or m.user
                label = u.name or f'Участник #{u.user_id}'
                options.append(SelectOption(label=label[:100], value=str(u.user_id), description=(f'Ранг: {m.member.rank_name}' if m.member else None)))
            self.select('Выберите участника', options, self.member_selected, 0)
            self.add_button_page(self.member_page, kwargs['page'], kwargs['max_page'], 1)
            self.button('↩️ К организации', self.back_info, 2)
        elif mode == 'member':
            data = kwargs['data']
            user = data.purpose or data.user
            self.user_id = user.user_id
            perms = data.for_buttons
            same = data.member and perms and data.member.organ_id == perms.organ_id
            if same:
                if perms.is_redact_rank and self.user_id != self.serving_actor_id(data):
                    self.button('➕ Повысить', self.uprank, 0)
                    self.button('➖ Понизить', self.downrank, 0)
                if perms.is_redact_titul:
                    self.button('🎖️ Изменить титул', self.titul_modal, 1)
                    if data.member.titul:
                        self.button('🗑️ Удалить титул', self.titul_delete, 1)
                if perms.is_give and self.user_id != self.serving_actor_id(data):
                    self.button('👑 Передать', self.give_confirm, 2)
                if perms.is_kick and self.user_id != self.serving_actor_id(data):
                    self.button('🥊 Выгнать', self.kick_confirm, 2)
            if data.member and data.member.organ_id:
                self.button('🏛️ Организация', self.member_organ, 3)
            self.button('↩️ Назад', self.member_back, 3)
        elif mode == 'confirm':
            self.button('✅ Подтвердить', self.confirm, 0)
            self.button('❌ Отмена', self.cancel, 0)
        elif mode == 'back_info':
            self.button('↩️ К организации', self.back_info, 0)
        elif mode == 'chronicle':
            self.select('Тип события', [SelectOption(label='Все события', value='all')] + [SelectOption(label=v[:100], value=k) for k, v in EVENTS.items()], self.event_filter, 0)
            self.select('Открыть запись', [SelectOption(label=f'{EVENTS.get(e.event_type, "Событие")} · {e.occurred_at[:10]}'[:100], value=str(e.id)) for e in kwargs['events']], self.event_selected, 1)
            self.add_button_page(self.chronicle_page, kwargs['page'], kwargs['max_page'], 2)
            if kwargs.get('can_restore'):
                self.button('📥 Восстановить', self.restore_confirm, 3)
            self.button('↩️ К организации', self.back_info, 3)
        elif mode == 'event':
            self.button('↩️ К летописи', self.back_chronicle, 0)
        elif mode == 'announcement_confirm':
            self.button('📣 Отправить', self.send_announcement, 0)
            self.button('❌ Отмена', self.back_info, 0)

    @staticmethod
    def serving_actor_id(data):
        return data.user.user_id

    async def menu(self, i): await self.answer(i, self.servise.menu())
    async def my_organ(self, i): await self.answer(i, self.servise.my_organ())
    async def my_member(self, i): await self.answer(i, self.servise.member())
    async def list(self, i): await self.answer(i, self.servise.list())
    async def top(self, i): await self.answer(i, self.servise.top())
    async def top_days(self, i): await self.answer(i, self.servise.top_days())
    async def main_menu(self, i):
        from app.service.menu import MenuService
        service = await MenuService.from_discord(i.user, i.guild)
        await self.answer(i, service.menu())
    async def search_modal(self, i): await i.response.send_modal(OrganModal(self, 'search', 'Поиск организации'))
    async def create_modal(self, i): await i.response.send_modal(OrganModal(self, 'create', 'Название организации'))
    async def announcement_modal(self, i): await i.response.send_modal(OrganModal(self, 'announcement', 'Текст объявления', (self.organ_id,), 700))
    async def titul_modal(self, i): await i.response.send_modal(OrganModal(self, 'titul_redact', 'Новый титул', (self.user_id, self.state.get('organ_id'))))
    async def description(self, i): await self.answer(i, self.servise.info_description(self.organ_id))
    async def members(self, i): await self.answer(i, self.servise.info_members(self.organ_id))
    async def chronicle(self, i): await self.answer(i, self.servise.chronicle(self.organ_id))
    async def login(self, i): await self.answer(i, self.servise.login(self.organ_id))
    async def capture(self, i): await self.answer(i, self.servise.perform('capture', self.organ_id))
    async def exit_confirm(self, i): await self.answer(i, self.servise.confirm('exit', self.organ_id))
    async def delete_confirm(self, i): await self.answer(i, self.servise.confirm('delete', self.organ_id))
    async def kick_confirm(self, i): await self.answer(i, self.servise.confirm('kick', self.state.get('organ_id'), self.user_id))
    async def give_confirm(self, i): await self.answer(i, self.servise.confirm('give', self.state.get('organ_id'), self.user_id))
    async def restore_confirm(self, i): await self.answer(i, self.servise.confirm('restore', self.state['organ_id']))
    async def uprank(self, i): await self.answer(i, self.servise.perform('uprank', self.state.get('organ_id'), self.user_id))
    async def downrank(self, i): await self.answer(i, self.servise.perform('downrank', self.state.get('organ_id'), self.user_id))
    async def titul_delete(self, i): await self.answer(i, self.servise.perform('titul_delete', self.state.get('organ_id'), self.user_id))
    async def confirm(self, i):
        await i.response.defer(invisible=True)
        async with self._send_lock:
            if self._sent:
                return
            result = await self.servise.perform(
                self.state['action'], self.state.get('organ_id'), self.state.get('user_id'))
            self._sent = True
            await self.answer(i, result)
    async def cancel(self, i):
        if self.state.get('user_id') is not None:
            await self.answer(i, self.servise.member(self.state['user_id'], self.state.get('organ_id')))
        elif self.state.get('organ_id') is not None:
            await self.answer(i, self.servise.info(self.state['organ_id']))
        else:
            await self.answer(i, self.servise.menu())
    async def back_info(self, i): await self.answer(i, self.servise.info(self.state['organ_id']))
    async def back_from_info(self, i):
        back = self.state.get('back')
        if back:
            kind, value, page = back
            await self.answer(i, self.servise.search(value, page) if kind == 'search' else getattr(self.servise, kind)(page))
        else:
            await self.answer(i, self.servise.menu())
    async def organ_selected(self, i):
        s = self.state
        await self.answer(i, self.servise.info(int(i.data['values'][0]), back=(s['kind'], s['value'], s['page'])))
    async def organ_page(self, i):
        s = self.state
        page = self.parse_page(i.custom_id)
        await self.answer(i, self.servise.search(s['value'], page) if s['kind'] == 'search' else getattr(self.servise, s['kind'])(page))
    async def member_selected(self, i): await self.answer(i, self.servise.member(int(i.data['values'][0]), self.state['organ_id'], self.state['page']))
    async def member_page(self, i): await self.answer(i, self.servise.info_members(self.state['organ_id'], self.parse_page(i.custom_id)))
    async def member_organ(self, i): await self.answer(i, self.servise.info(self.state['data'].member.organ_id))
    async def member_back(self, i):
        if self.state.get('organ_id'):
            await self.answer(i, self.servise.info_members(self.state['organ_id'], self.state['page']))
        else:
            await self.answer(i, self.servise.menu())
    async def event_filter(self, i):
        value = i.data['values'][0]
        await self.answer(i, self.servise.chronicle(self.state['organ_id'], event_type=None if value == 'all' else value))
    async def event_selected(self, i):
        s = self.state
        await self.answer(i, self.servise.chronicle_event(s['organ_id'], int(i.data['values'][0]), s['page'], s['event_type']))
    async def chronicle_page(self, i):
        s = self.state
        await self.answer(i, self.servise.chronicle(s['organ_id'], self.parse_page(i.custom_id), s['event_type']))
    async def back_chronicle(self, i):
        s = self.state
        await self.answer(i, self.servise.chronicle(s['organ_id'], s['page'], s['event_type']))
    async def send_announcement(self, i):
        async with self._send_lock:
            if self._sent:
                await i.response.send_message('Объявление уже отправлено.', ephemeral=True)
                return
            await i.response.defer()
            answer = await self.servise.send_announcement(self.state['organ_id'], self.state['value'])
            self._sent = True
            await self.answer(i, answer)
    async def settings(self, i):
        from app.service.settings import SettingsService
        service = await SettingsService.from_discord(i.user, i.guild)
        await self.answer(i, service.show('organ', self.organ_id))
