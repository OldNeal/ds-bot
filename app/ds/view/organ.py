import asyncio

from discord import ButtonStyle, SelectOption
from discord.ui import Select

from app.ds.modal.organ import OrganModal, WarehouseTransferModal
from app.ds.text.organ import EVENTS, OrganText
from app.ds.text.user import UserText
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
            self.button('Входящие приглашения', self.invitations, 3, emoji='📨')
            self.button('Мои заявки', self.applications, 3, emoji='📝')
            self.button('Отправленные приглашения', self.sent_invitations, 4, emoji='📤')
            self.button('В главное меню', self.main_menu, 4, emoji='↩️')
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
                self.button('Квест недели', self.quest, 0, emoji='🎯')
                self.button('Эффекты', self.buffs, 0, emoji='✨')
                if permissions.is_send_announcement:
                    self.button('Объявление', self.announcement_modal, 1, emoji='📣')
                if permissions.is_redact_setting:
                    self.button('Настройки', self.settings, 1, emoji='⚙️')
                if permissions.is_capture:
                    self.button('Захватить власть', self.capture, 1, emoji='👑')
                if getattr(permissions, 'is_invite', False):
                    self.button('Пригласить', self.invite_modal, 2, emoji='📨')
                if getattr(permissions, 'is_organ_invitation_list', False):
                    self.button('Приглашения организации', self.organ_invitations, 2, emoji='📨')
                if getattr(permissions, 'is_review_application', False):
                    self.button('Заявки в организацию', self.organ_applications, 2, emoji='📝')
                self.button('Выйти', self.exit_confirm, 3, emoji='🚪')
                self.button('Склады', self.warehouses, 3, emoji='📦')
                if permissions.is_delete and organ.member_counts == 1:
                    self.button('Удалить', self.delete_confirm, 3, emoji='🗑️', style=ButtonStyle.danger)
            elif permissions and not permissions.is_member:
                if getattr(permissions, 'is_join_organ', False):
                    self.button('Вступить', self.login, 1, emoji='🚪')
                if getattr(permissions, 'is_apply', False):
                    self.button('Подать заявку', self.apply, 1, emoji='📝')
            self.button('Назад', self.back_from_info, 4, emoji='↩️')
        elif mode == 'recruitment':
            entries = kwargs['entries']
            kind = kwargs['kind']
            options = []
            for entry in entries:
                token = entry.invitation_id if kind == 'invitation' else entry.application_id
                user = OrganText.recruitment_user(entry, kwargs['scope'])
                options.append(SelectOption(label=f'{entry.organ_name} · ID {user}'[:100], value=token))
            self.select('Выберите запись', options, self.recruitment_selected, 0)
            self.add_button_page(self.recruitment_page, kwargs['page'], kwargs['max_page'], 1)
            if kwargs.get('can_create'):
                self.button('Создать заявку' if kind == 'application' else 'Пригласить игрока',
                            self.recruitment_choose, 2, emoji='➕')
            self.button('Назад', self.menu, 2, emoji='↩️')
        elif mode == 'recruitment_choices':
            kind = kwargs['kind']
            if kind == 'invitation':
                options = [SelectOption(label=f'{u.emodzi or "👤"} {UserText.name(u)[:90]}',
                                        value=str(u.user_id), description=f'ID {u.user_id}') for u in kwargs['entries']]
            else:
                options = [SelectOption(label=o.name[:100], value=str(o.id),
                                        description=f'Участников: {o.member_counts}') for o in kwargs['entries']]
            self.select('Выберите игрока' if kind == 'invitation' else 'Выберите организацию',
                        options, self.recruitment_choice_selected, 0)
            self.add_button_page(self.recruitment_choices_page, kwargs['page'], kwargs['max_page'], 1)
            self.button('Поиск', self.recruitment_choices_search, 2, emoji='🔍')
            if kwargs['criteria']:
                self.button('Сбросить поиск', self.recruitment_choices_reset, 2, emoji='🔄')
            self.button('Назад', self.recruitment_choices_back, 2, emoji='↩️')
        elif mode == 'recruitment_detail':
            kind, scope = kwargs['kind'], kwargs['scope']
            if scope == 'incoming' or (kind == 'application' and scope == 'organization'):
                self.button('Принять', self.recruitment_accept, 0, emoji='✅')
                self.button('Отклонить', self.recruitment_decline, 0, emoji='❌')
            elif kwargs['can_revoke']:
                self.button('Отозвать', self.recruitment_revoke, 0, emoji='🗑️')
            self.button('Назад', self.recruitment_back, 1, emoji='↩️')
        elif mode == 'recruitment_create':
            self.add_confirmation('organ:send', self.recruitment_send, self.recruitment_create_cancel)
        elif mode == 'recruitment_confirm':
            self.add_confirmation('organ:recruitment', self.recruitment_confirm, self.recruitment_back)
        elif mode == 'recruitment_back':
            self.button('В меню организаций', self.menu, 0, emoji='↩️')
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
            if not data.member and getattr(perms, 'is_invite', False) and self.user_id != self.serving_actor_id(data):
                self.button('Пригласить', self.invite_member, 0, emoji='📨')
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
        elif mode == 'buffs':
            options = [SelectOption(label=e.name[:100], value=e.definition,
                                    emoji='✨' if e.kind == 'buff' else '🔻') for e in kwargs['entries']]
            self.select('Выберите эффект', options, self.buff_selected, 0)
            self.add_button_page(self.buff_page, kwargs['page'], kwargs['max_page'], 1)
            self.button('Назад', self.back_info, 2, emoji='↩️')
        elif mode == 'buff_detail':
            self.add_button_page(self.buff_detail_page, kwargs['detail_page'], kwargs['detail_pages'], 1)
            self.button('К эффектам', self.buff_back, 2, emoji='↩️')
        elif mode == 'warehouses':
            options = [SelectOption(label=w.name[:100], value=str(w.id), description=f'ID: {w.id}') for w in kwargs['warehouses']]
            self.select('Выберите склад', options, self.warehouse_selected, 0)
            self.add_button_page(self.warehouses_page, kwargs['page'], kwargs['max_page'], 1)
            if kwargs['can_manage']:
                self.button('Создать склад', self.warehouse_create_modal, 2, emoji='➕')
            self.button('Назад', self.back_info, 2, emoji='↩️')
        elif mode == 'warehouse':
            warehouse = kwargs['warehouse']
            self.add_button_page(self.warehouse_page, kwargs['page'], kwargs['max_page'], 1)
            if warehouse.permissions.deposit:
                self.button('Положить', self.warehouse_inventory, 2, emoji='📥')
            if warehouse.permissions.withdraw:
                if warehouse.permissions.view:
                    self.warehouse_item_select('Выберите предмет для выдачи', self.warehouse_item, 0)
                else:
                    self.button('Забрать', self.warehouse_transfer_modal, 2, emoji='📤')
            if warehouse.permissions.manage:
                self.button('Удалить', self.warehouse_delete_confirm, 2, emoji='🗑️', style=ButtonStyle.danger)
            if kwargs['can_access']:
                self.button('Настройки', self.warehouse_settings, 3, emoji='⚙️')
                self.button('Права участников', self.warehouse_members, 3, emoji='👥')
            self.button('К складам', self.warehouses_back, 4, emoji='↩️')
        elif mode == 'warehouse_inventory':
            self.warehouse_item_select('Выберите предмет', self.warehouse_deposit, 0)
            self.add_button_page(self.warehouse_inventory_page, kwargs['page'], kwargs['max_page'], 1)
            self.button('Назад', self.warehouse_back, 2, emoji='↩️')
        elif mode == 'warehouse_destinations':
            options = [SelectOption(label='Инвентарь', value='0', emoji='🎒')]
            options.extend(SelectOption(label=w.name[:100], value=str(w.id), description=f'ID: {w.id}')
                           for w in kwargs['targets'])
            self.select('Выберите место назначения', options, self.warehouse_destination, 0)
            self.add_button_page(self.warehouse_destination_page, kwargs['page'], kwargs['max_page'], 1)
            self.button('Назад', self.warehouse_back, 2, emoji='↩️')
        elif mode == 'warehouse_done':
            self.button('К складу', self.warehouse_back, 0, emoji='↩️')
        elif mode == 'warehouse_transfer':
            self.add_confirmation('organ:transfer', self.warehouse_transfer, self.warehouse_back)
        elif mode == 'warehouse_settings':
            self.select('Выберите право', [SelectOption(label=label, value=key)
                        for key, label in OrganText.warehouse_rights.items()], self.warehouse_rank, 0)
            self.button('Название', self.warehouse_settings_name, 1, emoji='🏷️')
            self.button('Описание', self.warehouse_description, 1, emoji='✏️')
            self.button('Сбросить настройки', self.warehouse_reset, 1, emoji='🔄')
            self.button('Назад', self.warehouse_back, 2, emoji='↩️')
        elif mode == 'warehouse_rank':
            options = [SelectOption(label=f'До ранга {i}', value=str(i)) for i in range(10)]
            options.append(SelectOption(label='По настройкам организации', value='default'))
            self.select('Выберите ранг', options, self.warehouse_save_rank, 0)
            self.button('Назад', self.warehouse_settings, 1, emoji='↩️')
        elif mode == 'warehouse_reset':
            self.add_confirmation('organ:reset', self.warehouse_reset_confirm, self.warehouse_settings)
        elif mode == 'warehouse_members':
            options = [SelectOption(label=(u.name or str(u.user_id))[:100], value=str(u.user_id))
                       for u in kwargs['users']]
            self.select('Выберите участника', options, self.warehouse_member, 0)
            self.add_button_page(self.warehouse_members_page, kwargs['page'], kwargs['max_page'], 1)
            self.button('Назад', self.warehouse_back, 2, emoji='↩️')
        elif mode == 'warehouse_access':
            for key, label in OrganText.warehouse_rights.items():
                self.add_control(f'organ:access:{key}', label, self.warehouse_access, row=0, emoji='⚙️')
            self.button('Назад', self.warehouse_members, 1, emoji='↩️')
        elif mode == 'warehouse_delete':
            self.button('Удалить', self.warehouse_delete, 0, emoji='🗑️', style=ButtonStyle.danger)
            self.button('Отмена', self.warehouse_back, 0, emoji='↩️')
        elif mode == 'quest':
            self.button('Рейтинг', self.quest_ranking, 0, emoji='🏆')
            self.button('Назад', self.back_info, 1, emoji='↩️')
        elif mode == 'quest_ranking':
            self.add_button_page(self.quest_ranking_page, kwargs['page'], kwargs['max_page'], 0)
            if kwargs['weeks_ago'] < 5200:
                self.button('Предыдущая неделя', self.quest_previous_week, 1, emoji='⬅️')
            if kwargs['weeks_ago'] > 0:
                self.button('Следующая неделя', self.quest_next_week, 1, emoji='➡️')
            self.button('К квесту', self.quest_back, 2, emoji='↩️')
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

    async def invitations(self, interaction):
        await self.answer(interaction, self.servise.recruitment('invitation', 'incoming'))

    async def sent_invitations(self, interaction):
        await self.answer(interaction, self.servise.recruitment('invitation', 'outgoing'))

    async def applications(self, interaction):
        await self.answer(interaction, self.servise.recruitment('application', 'outgoing'))

    async def organ_invitations(self, interaction):
        await self.answer(interaction, self.servise.recruitment('invitation', 'organization'))

    async def organ_applications(self, interaction):
        await self.answer(interaction, self.servise.recruitment('application', 'organization'))

    async def invite_modal(self, interaction):
        await interaction.response.send_modal(OrganModal(self, 'recruitment_create', 'ID игрока', ('invitation',)))

    async def apply(self, interaction):
        await self.answer(interaction, self.servise.recruitment_create(
            'application', self.organ_id, organ_back=(self.organ_id, self.state.get('back')),
        ))

    async def invite_member(self, interaction):
        await self.answer(interaction, self.servise.recruitment_create('invitation', self.user_id))

    async def recruitment_send(self, interaction):
        async with self._send_lock:
            if self._sent:
                return
            answer = await self.servise.recruitment_send(
                self.state['kind'], self.state['target'], choice_context=self.state.get('choice_context'),
                organ_back=self.state.get('organ_back'),
            )
            self._sent = True
            await self.answer(interaction, answer)

    async def recruitment_create_cancel(self, interaction):
        context = self.state.get('choice_context')
        if context is not None:
            return await self.answer(interaction, self.servise.recruitment_choices(self.state['kind'], **context))
        if self.state.get('organ_back') is not None:
            organ_id, back = self.state['organ_back']
            return await self.answer(interaction, self.servise.info(organ_id, back=back))
        await self.answer(interaction, self.servise.menu())

    async def recruitment_choose(self, interaction):
        await self.answer(interaction, self.servise.recruitment_choices(self.state['kind']))

    async def recruitment_choice_selected(self, interaction):
        state = self.state
        context = {'page': state['page'], 'criteria': state['criteria']}
        await self.answer(interaction, self.servise.recruitment_create(
            state['kind'], interaction.data['values'][0], choice_context=context))

    async def recruitment_choices_page(self, interaction):
        await self.answer(interaction, self.servise.recruitment_choices(
            self.state['kind'], self.parse_page(interaction.custom_id), self.state['criteria']))

    async def recruitment_choices_search(self, interaction):
        if self.state['kind'] == 'invitation':
            from app.ds.modal.user import RecruitmentUserSearchModal

            await interaction.response.send_modal(RecruitmentUserSearchModal(self))
        else:
            await interaction.response.send_modal(OrganModal(self, 'recruitment_search_organs', 'Название организации'))

    async def recruitment_choices_reset(self, interaction):
        await self.answer(interaction, self.servise.recruitment_choices(self.state['kind']))

    async def recruitment_choices_back(self, interaction):
        kind = self.state['kind']
        await self.answer(interaction, self.servise.recruitment(kind, 'organization' if kind == 'invitation' else 'outgoing'))

    async def recruitment_page(self, interaction):
        await self.answer(interaction, self.servise.recruitment(self.state['kind'], self.state['scope'], self.parse_page(interaction.custom_id)))

    async def recruitment_selected(self, interaction):
        token = interaction.data['values'][0]
        state = self.state
        entry = next(item for item in state['entries'] if getattr(item, state['kind'] + '_id') == token)
        can_revoke = state['scope'] != 'organization' or getattr(entry, 'inviter_user_id', None) == self.servise.logic.user_id
        answer = self.servise.screen(None, 'recruitment_detail', embed=self.servise.text.recruitment_detail(entry, state['scope']),
                                     kind=state['kind'], scope=state['scope'], token=token,
                                     can_revoke=can_revoke, page=state['page'])
        await self.answer(interaction, answer)

    async def recruitment_back(self, interaction):
        await self.answer(interaction, self.servise.recruitment(self.state['kind'], self.state['scope'], self.state['page']))

    async def recruitment_ask(self, interaction, action):
        state = self.state
        answer = self.servise.screen(self.servise.text.recruitment_confirmation(action, state['kind']), 'recruitment_confirm',
                                     kind=state['kind'], scope=state['scope'], token=state['token'], action=action,
                                     page=state['page'])
        await self.answer(interaction, answer)

    async def recruitment_accept(self, interaction):
        await self.recruitment_ask(interaction, 'accept')

    async def recruitment_decline(self, interaction):
        await self.recruitment_ask(interaction, 'decline')

    async def recruitment_revoke(self, interaction):
        await self.recruitment_ask(interaction, 'revoke')

    async def recruitment_confirm(self, interaction):
        state = self.state
        await self.answer(interaction, self.servise.recruitment_action(state['kind'], state['scope'], state['token'], state['action']))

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

    async def warehouses(self, interaction):
        await self.answer(interaction, self.servise.warehouses(self.organ_id))

    async def warehouses_back(self, interaction):
        await self.answer(interaction, self.servise.warehouses(self.state['organ_id']))

    async def warehouses_page(self, interaction):
        await self.answer(interaction, self.servise.warehouses(self.state['organ_id'], self.parse_page(interaction.custom_id)))

    async def warehouse_selected(self, interaction):
        await self.answer(interaction, self.servise.warehouse(self.state['organ_id'], int(interaction.data['values'][0])))

    async def warehouse_page(self, interaction):
        await self.answer(interaction, self.servise.warehouse(self.state['organ_id'], self.state['warehouse'].id,
                                                              self.parse_page(interaction.custom_id)))

    async def warehouse_back(self, interaction):
        await self.answer(interaction, self.servise.warehouse(self.state['organ_id'], self.state['warehouse_id']))

    def warehouse_ids(self):
        state = self.state
        return state['organ_id'], state['warehouse'].id if 'warehouse' in state else state['warehouse_id']

    async def warehouse_transfer(self, interaction):
        async with self._send_lock:
            if self._sent:
                await interaction.response.send_message('Предметы уже перенесены.', ephemeral=True)
                return
            await interaction.response.defer(invisible=True)
            result = await self.servise.warehouse_transfer(*self.warehouse_ids(), *self.state['transfer'])
            self._sent = True
            await self.answer(interaction, result)

    async def warehouse_settings(self, interaction):
        await self.answer(interaction, self.servise.warehouse_settings(*self.warehouse_ids()))

    async def warehouse_rank(self, interaction):
        key = interaction.data['values'][0]
        await self.answer(interaction, self.servise.screen(
            f'⚙️ {OrganText.warehouse_rights[key]}', 'warehouse_rank', key=key,
            organ_id=self.state['organ_id'], warehouse_id=self.state['warehouse_id']))

    async def warehouse_save_rank(self, interaction):
        value = interaction.data['values'][0]
        changes = {self.state['key']: None if value == 'default' else int(value)}
        await self.answer(interaction, self.servise.warehouse_settings(*self.warehouse_ids(), changes))

    async def warehouse_description(self, interaction):
        await interaction.response.send_modal(OrganModal(self, 'warehouse_description', 'Описание склада',
                                                         self.warehouse_ids(), limit=1000))

    async def warehouse_settings_name(self, interaction):
        await interaction.response.send_modal(OrganModal(self, 'warehouse_rename', 'Название склада',
                                                         self.warehouse_ids(), limit=50))

    async def warehouse_reset(self, interaction):
        await self.answer(interaction, self.servise.screen('⚙️ Сбросить настройки склада?', 'warehouse_reset',
                          organ_id=self.state['organ_id'], warehouse_id=self.state['warehouse_id']))

    async def warehouse_reset_confirm(self, interaction):
        await self.answer(interaction, self.servise.warehouse_settings(*self.warehouse_ids(), reset=True))

    async def warehouse_members(self, interaction):
        await self.answer(interaction, self.servise.warehouse_members(*self.warehouse_ids()))

    async def warehouse_members_page(self, interaction):
        await self.answer(interaction, self.servise.warehouse_members(*self.warehouse_ids(),
                                                                       self.parse_page(interaction.custom_id)))

    async def warehouse_member(self, interaction):
        await self.answer(interaction, self.servise.warehouse_access(*self.warehouse_ids(),
                                                                      int(interaction.data['values'][0])))

    async def warehouse_access(self, interaction):
        await self.answer(interaction, self.servise.warehouse_access(*self.warehouse_ids(), self.state['user_id'],
                                                                      interaction.custom_id.rsplit(':', 1)[-1]))

    async def warehouse_create_modal(self, interaction):
        await interaction.response.send_modal(OrganModal(self, 'warehouse_create', 'Название склада',
                                                         (self.state['organ_id'],), limit=50))

    async def warehouse_rename_modal(self, interaction):
        await interaction.response.send_modal(OrganModal(self, 'warehouse_rename', 'Название склада',
                                                         (self.state['organ_id'], self.state['warehouse'].id), limit=50))

    def warehouse_item_select(self, placeholder, callback, row):
        options = [SelectOption(label=item.name[:100], value=str(item.item_id), description=f'× {item.quantity}')
                   for item in self.state['items']]
        self.select(placeholder, options, callback, row)

    def selected_item(self, interaction):
        item_id = int(interaction.data['values'][0])
        return next(item for item in self.state['items'] if item.item_id == item_id)

    async def warehouse_inventory(self, interaction):
        await self.answer(interaction, self.servise.warehouse_inventory(*self.warehouse_ids()))

    async def warehouse_inventory_page(self, interaction):
        await self.answer(interaction, self.servise.warehouse_inventory(*self.warehouse_ids(),
                                                                         self.parse_page(interaction.custom_id)))

    async def warehouse_deposit(self, interaction):
        await interaction.response.send_modal(WarehouseTransferModal(
            self, self.selected_item(interaction), None, self.state['warehouse_id']))

    async def warehouse_item(self, interaction):
        await self.answer(interaction, self.servise.warehouse_destinations(
            *self.warehouse_ids(), self.selected_item(interaction)))

    async def warehouse_destination_page(self, interaction):
        await self.answer(interaction, self.servise.warehouse_destinations(
            *self.warehouse_ids(), self.state['item'], self.parse_page(interaction.custom_id)))

    async def warehouse_destination(self, interaction):
        target = int(interaction.data['values'][0]) or None
        await interaction.response.send_modal(WarehouseTransferModal(
            self, self.state['item'], self.state['warehouse_id'], target))

    async def warehouse_transfer_modal(self, interaction):
        await interaction.response.send_modal(WarehouseTransferModal(self, None, self.state['warehouse'].id, None))

    async def warehouse_delete_confirm(self, interaction):
        warehouse = self.state['warehouse']
        answer = self.servise.screen(f'🗑️ Удалить склад «{warehouse.name}»?', 'warehouse_delete',
                                     organ_id=self.state['organ_id'], warehouse_id=warehouse.id)
        await self.answer(interaction, answer)

    async def warehouse_delete(self, interaction):
        await self.answer(interaction, self.servise.warehouse_delete(self.state['organ_id'], self.state['warehouse_id']))

    async def quest(self, interaction):
        await self.answer(interaction, self.servise.quest(self.organ_id))

    async def quest_ranking(self, interaction):
        await self.answer(interaction, self.servise.quest_ranking(self.state['organ_id']))

    async def quest_ranking_page(self, interaction):
        await self.answer(interaction, self.servise.quest_ranking(
            self.state['organ_id'], self.state['weeks_ago'], self.parse_page(interaction.custom_id)))

    async def quest_previous_week(self, interaction):
        await self.answer(interaction, self.servise.quest_ranking(self.state['organ_id'], self.state['weeks_ago'] + 1))

    async def quest_next_week(self, interaction):
        await self.answer(interaction, self.servise.quest_ranking(self.state['organ_id'], self.state['weeks_ago'] - 1))

    async def quest_back(self, interaction):
        await self.answer(interaction, self.servise.quest(self.state['organ_id']))

    async def chronicle(self, interaction):
        await self.answer(interaction, self.servise.chronicle(self.organ_id))

    async def buffs(self, interaction):
        await self.answer(interaction, self.servise.buffs(self.organ_id))

    async def buff_selected(self, interaction):
        await self.answer(interaction, self.servise.buffs(
            self.state['organ_id'], self.state['page'], interaction.data['values'][0]))

    async def buff_page(self, interaction):
        await self.answer(interaction, self.servise.buffs(self.state['organ_id'], self.parse_page(interaction.custom_id)))

    async def buff_detail_page(self, interaction):
        s = self.state
        await self.answer(interaction, self.servise.buffs(
            s['organ_id'], s['page'], s['selected'], self.parse_page(interaction.custom_id)))

    async def buff_back(self, interaction):
        await self.answer(interaction, self.servise.buffs(self.state['organ_id'], self.state['page']))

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
