from app.service.main import BotService
from app.logic.organ import OrganLogic
from app.ds.text.organ import OrganText
from app.ds.text.buff import BuffText
from app.ds.buttons.organ import OrganIKB
from app.exception.base import CoreError
from app.validate.ds import Answer


class OrganService(BotService):
    logic_class = OrganLogic
    text = OrganText
    ikb_cls = OrganIKB

    def screen(self, content, mode, *, embed=None, **kwargs):
        return Answer(content=content, embed=embed, view=self.IKB.screen(mode, **kwargs), ephemeral=True)

    async def recruitment(self, kind, scope, page=0):
        data = await getattr(self.logic, f'{kind}_list')(scope, page)
        entries = data.invitations if kind == 'invitation' else data.applications
        can_create = False
        if (kind, scope) in (('application', 'outgoing'), ('invitation', 'organization')):
            permissions = await self.logic.organ_permissions()
            if kind == 'application':
                can_create = not permissions or not permissions.is_member
            else:
                can_create = bool(permissions and permissions.is_invite and permissions.is_organ_invitation_list)
        return self.screen(None, 'recruitment', embed=self.text.recruitment_list(kind, scope, entries),
                           kind=kind, scope=scope, entries=entries, page=data.page.number, max_page=data.page.max,
                           can_create=can_create)

    async def recruitment_choices(self, kind, page=0, criteria=None):
        from app.service.user import UserService

        criteria = criteria or {}
        permissions = await self.logic.organ_permissions()
        if kind == 'invitation':
            if not permissions or not permissions.is_invite or not permissions.is_organ_invitation_list:
                raise CoreError('У вас нет права приглашать в организацию.')
            users = UserService(self.user, self.guild, user_id=self.logic.user_id)
            data = await users.users(page, criteria, without_organ=True)
            return self.screen(None, 'recruitment_choices', embed=users.text.users(data, bool(criteria)),
                               kind=kind, entries=data.users, page=data.page.number,
                               max_page=data.page.max, criteria=criteria)
        if permissions and permissions.is_member:
            raise CoreError('Вы уже состоите в организации.')
        value = criteria.get('name')
        if value:
            data = await self.logic.search(value, page, applications_only=True)
        else:
            data = await self.logic.list(page, applications_only=True)
        page = data.page.number
        max_page = data.page.max
        return self.screen(None, 'recruitment_choices',
                           embed=self.text.organs(data, 'search' if value else 'applications', value, page, max_page),
                           kind=kind, entries=data.organs, page=page, max_page=max_page, criteria=criteria)

    async def recruitment_search_organs(self, value):
        if not value:
            raise CoreError('Введите название организации.')
        return await self.recruitment_choices('application', criteria={'name': value})

    async def recruitment_create(self, kind, target, *, choice_context=None, organ_back=None):
        try:
            target = int(target)
        except ValueError:
            raise CoreError('Введите числовой ID.')
        if not 1 <= target <= 2_147_483_647:
            raise CoreError('Проверьте ID.')
        text = f'📨 Пригласить игрока ID {target}?' if kind == 'invitation' else f'📝 Подать заявку в организацию №{target}?'
        return self.screen(text, 'recruitment_create', kind=kind, target=target,
                           choice_context=choice_context, organ_back=organ_back)

    async def recruitment_send(self, kind, target, *, choice_context=None, organ_back=None):
        await getattr(self.logic, f'{kind}_create')(target)
        text = '✅ Приглашение отправлено.' if kind == 'invitation' else '✅ Заявка отправлена.'
        if choice_context is not None:
            answer = await self.recruitment(kind, 'organization' if kind == 'invitation' else 'outgoing')
            answer.content = text
            return answer
        if organ_back is not None:
            organ_id, back = organ_back
            answer = await self.info(organ_id, back=back)
            answer.content = text
            return answer
        return self.screen(text, 'recruitment_back')

    async def recruitment_action(self, kind, scope, token, action):
        await getattr(self.logic, f'{kind}_{action}')(token)
        if action == 'accept' and scope == 'incoming':
            return await self.my_organ()
        text = {'accept': '✅ Заявка принята.', 'decline': '✅ Отклонено.', 'revoke': '✅ Отозвано.'}[action]
        return self.screen(text, 'recruitment_back')

    async def menu(self):
        return self.screen(self.text.menu(), 'menu')

    async def my_organ(self):
        try:
            return await self.info()
        except CoreError as error:
            if error.code != 458:
                raise
            return self.screen(self.text.no_organ, 'menu')

    async def info(self, organ_id=None, *, back=None):
        data = await self.logic.info(organ_id)
        return self.screen(None, 'info', embed=self.text.info(data), data=data, back=back)

    async def search(self, value, page=0):
        data = await self.logic.search(value, page)
        return self._organs(data, 'search', value)

    async def list(self, page=0):
        return self._organs(await self.logic.list(page), 'list')

    async def top(self, page=0):
        return self._organs(await self.logic.top_members(page), 'top')

    async def top_days(self, page=0):
        return self._organs(await self.logic.top_days(page), 'top_days')

    def _organs(self, data, kind, value=None):
        page = data.page.number if data.page else 0
        max_page = data.page.max if data.page else 1
        embed = self.text.organs(data, kind, value, page, max_page)
        return self.screen(None, 'organs', embed=embed, organs=data.organs, page=page,
                           max_page=max_page, kind=kind, value=value)

    async def info_members(self, organ_id, page=0):
        data = await self.logic.info_members(organ_id, page)
        page_obj = data.page
        page = page_obj.number if page_obj else 0
        max_page = page_obj.max if page_obj else 1
        return self.screen(None, 'members', embed=self.text.members(data, page, max_page),
                           organ_id=data.id, members=data.members, page=page, max_page=max_page)

    async def info_description(self, organ_id):
        data = await self.logic.info_description(organ_id)
        return self.screen(None, 'back_info', embed=self.text.description(data), organ_id=data.id)

    async def buffs(self, organ_id, page=0, selected=None, detail_page=0):
        if (await self.logic.info()).organ.id != organ_id:
            raise CoreError(self.text.changed)
        result = await self.logic.buffs(page)
        if result.pages and page >= result.pages:
            result = await self.logic.buffs(result.pages - 1)
        entry = next((item for item in result.items if item.definition == selected), None)
        if entry:
            pages = BuffText.card_pages(entry)
            detail_page = min(max(detail_page, 0), len(pages) - 1)
            return self.screen(None, 'buff_detail', embed=BuffText.card(entry, pages, detail_page),
                               organ_id=organ_id, page=result.page, selected=selected,
                               detail_page=detail_page, detail_pages=len(pages))
        embed = BuffText.collection(result, False)
        embed.title = '✨ Эффекты организации'
        if not result.items:
            embed.description = 'У организации пока нет активных эффектов.'
        return self.screen('Список изменился. Выберите эффект ещё раз.' if selected else None,
                           'buffs', embed=embed, organ_id=organ_id, entries=result.items,
                           page=result.page, max_page=result.pages)

    async def member(self, user_id=None, organ_id=None, page=0, *, profile_context=None):
        data = await self.logic.member(user_id)
        return self.screen(None, 'member', embed=self.text.member(data), data=data, organ_id=organ_id, page=page,
                           profile_context=profile_context)

    async def create(self, name):
        data = await self.logic.create(name)
        answer = await self.info(data.organ.id)
        answer.content = self.text.results['create']
        return answer

    async def login(self, organ_id):
        data = await self.logic.login(organ_id)
        answer = await self.info(data.organ.id)
        answer.content = self.text.results['login']
        return answer

    async def confirm(self, action, organ_id=None, user_id=None):
        return self.screen(self.text.confirmation[action], 'confirm', action=action,
                           organ_id=organ_id, user_id=user_id)

    async def perform(self, action, organ_id=None, user_id=None, rank=None):
        if action == 'restore':
            info = await self.logic.info(organ_id)
            permissions = info.for_buttons
            if not permissions or not permissions.is_give or permissions.organ_id != organ_id:
                raise CoreError(self.text.restore_denied)
            result = await self.logic.restore_chronicle()
            answer = await self.chronicle(organ_id)
            answer.content = self.text.restored(result.restored)
            return answer
        if action == 'delete':
            await self.logic.delete(organ_id)
            answer = await self.menu()
            answer.content = self.text.results['delete'] + '\n\n' + answer.content
            return answer
        if action == 'exit':
            if (await self.logic.info()).organ.id != organ_id:
                raise CoreError(self.text.changed)
            await self.logic.exit()
            answer = await self.menu()
            answer.content = self.text.results['exit'] + '\n\n' + answer.content
            return answer
        if action in ('kick', 'give', 'uprank', 'downrank', 'titul_delete'):
            if action in ('uprank', 'downrank'):
                result = await getattr(self.logic, action)(user_id, rank)
            else:
                result = await getattr(self.logic, action)(user_id)
            if action == 'kick':
                answer = await self.info(organ_id) if organ_id else await self.menu()
            elif action == 'give':
                answer = await self.info(organ_id) if organ_id else await self.menu()
            else:
                answer = await self.member(user_id, organ_id)
            answer.content = (self.text.rank_result(action, getattr(result, 'new_rank', '—'))
                              if action in ('uprank', 'downrank') else self.text.results[action])
            return answer
        if action == 'capture':
            await self.logic.capture()
            answer = await self.info(organ_id)
            answer.content = self.text.results['capture']
            return answer
        raise ValueError('Неизвестное действие')

    async def titul_redact(self, user_id, organ_id, value):
        await self.logic.titul_redact(user_id, value)
        answer = await self.member(user_id, organ_id)
        answer.content = self.text.results['titul_redact']
        return answer

    async def quest(self, organ_id):
        data = await self.logic.quest()
        if data.organ_id != organ_id:
            raise CoreError(self.text.changed)
        return self.screen(None, 'quest', embed=self.text.quest(data), organ_id=organ_id)

    async def warehouses(self, organ_id, page=0):
        data = await self.logic.info(organ_id)
        if not data.for_buttons or not data.for_buttons.is_member or data.for_buttons.organ_id != organ_id:
            raise CoreError(self.text.changed)
        warehouses = list(await self.logic.warehouses())
        pages = max(1, (len(warehouses) + 24) // 25)
        page = min(max(page, 0), pages - 1)
        return self.screen(None, 'warehouses', embed=self.text.panel('📦 Склады', 'Выберите склад.' if warehouses else 'Складов пока нет.'),
                           organ_id=organ_id, warehouses=warehouses[page * 25:(page + 1) * 25],
                           page=page, max_page=pages, can_manage=data.for_buttons.is_manage_warehouse)

    async def warehouse_context(self, organ_id, warehouse_id):
        data = await self.logic.info(organ_id)
        permissions = data.for_buttons
        if not permissions or not permissions.is_member or permissions.organ_id != organ_id:
            raise CoreError(self.text.changed)
        warehouses = await self.logic.warehouses()
        warehouse = next((w for w in warehouses if w.id == warehouse_id), None)
        if not warehouse:
            raise CoreError('Склад недоступен.')
        return warehouse, permissions, warehouses

    async def warehouse(self, organ_id, warehouse_id, page=0):
        warehouse, permissions, _ = await self.warehouse_context(organ_id, warehouse_id)
        contents = await self.logic.warehouse_contents(warehouse_id, page) if warehouse.permissions.view else None
        return self.screen(None, 'warehouse', embed=self.text.warehouse(warehouse, contents),
                           organ_id=organ_id, warehouse=warehouse, page=page,
                           max_page=contents.page.max if contents else 0,
                           items=contents.items if contents else [], can_access=permissions.is_manage_warehouse_access)

    async def warehouse_inventory(self, organ_id, warehouse_id, page=0):
        warehouse, _, _ = await self.warehouse_context(organ_id, warehouse_id)
        if not warehouse.permissions.deposit:
            raise CoreError('У вас нет права пополнять склад.')
        data = await self.logic.warehouse_inventory(page)
        items = [i for i in data.items if i.parameters.transferable and i.parameters.warehouse_deposit_allowed]
        text = 'Выберите предмет для переноса.' if items else 'На этой странице нет предметов для переноса.'
        return self.screen(None, 'warehouse_inventory', embed=self.text.panel('🎒 Инвентарь', text),
                           organ_id=organ_id, warehouse_id=warehouse_id, items=items,
                           page=page, max_page=data.page.max if data.page else 0)

    async def warehouse_destinations(self, organ_id, warehouse_id, item, page=0):
        warehouse, _, warehouses = await self.warehouse_context(organ_id, warehouse_id)
        if not warehouse.permissions.withdraw:
            raise CoreError('У вас нет права забирать предметы.')
        targets = []
        if item.parameters.transferable and item.parameters.warehouse_deposit_allowed:
            targets = [w for w in warehouses if w.id != warehouse_id and w.permissions.deposit]
        pages = max(1, (len(targets) + 23) // 24)
        page = min(page, pages - 1)
        return self.screen(None, 'warehouse_destinations', embed=self.text.panel('📦 Перенос предметов',
                           f'{self.text.item_label(item)}\n\nКуда перенести предмет?'),
                           organ_id=organ_id, warehouse_id=warehouse_id, item=item, page=page, max_page=pages,
                           targets=targets[page * 24:(page + 1) * 24])

    async def warehouse_create(self, organ_id, name):
        data = await self.logic.info(organ_id)
        if not data.for_buttons or data.for_buttons.organ_id != organ_id or not data.for_buttons.is_manage_warehouse:
            raise CoreError(self.text.changed)
        warehouse = await self.logic.warehouse_create(name)
        return await self.warehouse(organ_id, warehouse.id)

    async def warehouse_rename(self, organ_id, warehouse_id, name):
        await self.logic.warehouse_rename(warehouse_id, name)
        return await self.warehouse(organ_id, warehouse_id)

    async def warehouse_delete(self, organ_id, warehouse_id):
        await self.logic.warehouse_delete(warehouse_id)
        return await self.warehouses(organ_id)

    async def warehouse_transfer_review(self, organ_id, warehouse_id, item_id, quantity, source, target):
        _, _, warehouses = await self.warehouse_context(organ_id, warehouse_id)
        if warehouse_id not in (source, target):
            raise CoreError('Выберите текущий склад для отправки или получения предметов.')
        names = {None: 'Инвентарь'}
        for w in warehouses:
            names[w.id] = w.name
        if source not in names or target not in names:
            raise CoreError('Склад недоступен.')
        if any((w.id == source and not w.permissions.withdraw) or (w.id == target and not w.permissions.deposit)
               for w in warehouses):
            raise CoreError('У вас нет права на этот перенос.')
        return self.screen(None, 'warehouse_transfer', embed=self.text.transfer(item_id, quantity, names[source], names[target]),
                           organ_id=organ_id, warehouse_id=warehouse_id, transfer=(item_id, quantity, source, target))

    async def warehouse_transfer(self, organ_id, warehouse_id, item_id, quantity, source, target):
        await self.logic.warehouse_transfer(item_id, quantity, source, target)
        return self.screen('✅ Предметы перенесены.', 'warehouse_done',
                           organ_id=organ_id, warehouse_id=warehouse_id)

    async def warehouse_settings(self, organ_id, warehouse_id, changes=None, reset=False):
        warehouse, permissions, _ = await self.warehouse_context(organ_id, warehouse_id)
        if not permissions.is_manage_warehouse_access:
            raise CoreError('У вас нет права изменять настройки склада.')
        if reset:
            await self.logic.warehouse_reset(warehouse_id)
        elif changes:
            await self.logic.warehouse_settings_redact(warehouse_id, changes)
        values = (await self.logic.warehouse_settings_values(warehouse_id)).values
        return self.screen(None, 'warehouse_settings', embed=self.text.warehouse_settings(warehouse, values),
                           organ_id=organ_id, warehouse_id=warehouse_id, values=values)

    async def warehouse_description(self, organ_id, warehouse_id, description):
        return await self.warehouse_settings(organ_id, warehouse_id, {'description': description or None})

    async def warehouse_members(self, organ_id, warehouse_id, page=0):
        data = await self.logic.info_members(organ_id, page)
        users = [entry.purpose or entry.user for entry in data.members]
        users = [user for user in users if user.user_id != self.logic.user_id]
        return self.screen(None, 'warehouse_members', embed=self.text.panel('👥 Права участников', 'Выберите участника.'),
                           organ_id=organ_id, warehouse_id=warehouse_id, users=users,
                           page=data.page.number, max_page=data.page.max)

    async def warehouse_access(self, organ_id, warehouse_id, user_id, key=None):
        warehouse, permissions, _ = await self.warehouse_context(organ_id, warehouse_id)
        if not permissions.is_manage_warehouse_access:
            raise CoreError('У вас нет права изменять доступ к складу.')
        member = await self.logic.member(user_id)
        user = member.purpose or member.user
        values = (await self.logic.warehouse_access(warehouse_id, user_id)).model_dump()
        if key:
            values[key] = {None: True, True: False, False: None}[values[key]]
            await self.logic.warehouse_access_replace(warehouse_id, user_id, values)
        return self.screen(None, 'warehouse_access', embed=self.text.warehouse_access(warehouse, user, values),
                           organ_id=organ_id, warehouse_id=warehouse_id, user_id=user_id)

    async def quest_ranking(self, organ_id, weeks_ago=0, page=0):
        current = await self.logic.quest()
        if current.organ_id != organ_id:
            raise CoreError(self.text.changed)
        data = await self.logic.quest_ranking(weeks_ago, page)
        return self.screen(None, 'quest_ranking', embed=self.text.quest_ranking(data),
                           organ_id=organ_id, weeks_ago=weeks_ago, page=page,
                           max_page=data.page.max if data else 0)

    async def chronicle(self, organ_id, page=0, event_type=None):
        data = await self.logic.chronicle(organ_id, page, event_type)
        own = await self.logic.info(organ_id)
        permissions = own.for_buttons
        can_restore = bool(permissions and permissions.is_give and permissions.organ_id == organ_id)
        return self.screen(None, 'chronicle', embed=self.text.chronicle(data),
                           organ_id=organ_id, events=data.events, page=data.page.number,
                           max_page=data.page.max, event_type=event_type, can_restore=can_restore)

    async def chronicle_event(self, organ_id, event_id, page=0, event_type=None):
        data = await self.logic.chronicle_event(organ_id, event_id)
        return self.screen(None, 'event', embed=self.text.chronicle_event(data),
                           organ_id=organ_id, page=page, event_type=event_type)

    async def announcement(self, organ_id, value):
        current = await self.logic.info()
        if current.organ.id != organ_id:
            raise CoreError(self.text.announcement_changed)
        access = await self.logic.announcement_access()
        if not access.can_send:
            raise CoreError(self.text.announcement_denied)
        if not value.strip() or len(value) > 700:
            raise CoreError(self.text.announcement_invalid)
        return self.screen(None, 'announcement_confirm', embed=self.text.announcement_preview(value),
                           organ_id=organ_id, value=value)

    async def send_announcement(self, organ_id, value):
        current = await self.logic.info()
        if current.organ.id != organ_id:
            raise CoreError(self.text.announcement_changed)
        if not (await self.logic.announcement_access()).can_send:
            raise CoreError(self.text.announcement_denied)
        result = await self.logic.announcement_send(value)
        return self.screen(self.text.announcement_sent(result.queued_recipients), 'back_info', organ_id=organ_id)
