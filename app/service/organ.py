from app.service.main import BotService
from app.logic.organ import OrganLogic
from app.ds.text import organ as text
from app.ds.view.organ import OrganView
from app.exception.base import CoreError
from app.validate.ds import Answer


class OrganService(BotService):
    logic_class = OrganLogic

    def screen(self, content, mode, **kwargs):
        return Answer(content=content, view=OrganView(type(self), self.ds_id, mode=mode, **kwargs), ephemeral=True)

    async def menu(self):
        return self.screen('🏛️ Меню организаций', 'menu')

    async def my_organ(self):
        try:
            return await self.info()
        except CoreError as error:
            if error.code != 458:
                raise
            return self.screen('❌ Вы не состоите в организации.', 'menu')

    async def info(self, organ_id=None, *, back=None):
        data = await self.logic.info(organ_id)
        return self.screen(text.info(data), 'info', data=data, back=back)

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
        title = {'search': f'🔎 По запросу «{text.safe(value)}» найдено организаций: {data.count}',
                 'list': '📜 Все организации', 'top': '🏆 Топ организаций по количеству участников',
                 'top_days': '🏆 Топ организаций по возрасту'}[kind]
        if not data.organs:
            title += '\n❌ Организаций не найдено'
        return self.screen(title, 'organs', organs=data.organs, page=page, max_page=max_page, kind=kind, value=value)

    async def info_members(self, organ_id, page=0):
        data = await self.logic.info_members(organ_id, page)
        page_obj = data.page
        return self.screen(f'👥 Участники организации «{text.safe(data.name)}»' if data.members else '❌ Участников нет',
                           'members', organ_id=data.id, members=data.members,
                           page=page_obj.number if page_obj else 0, max_page=page_obj.max if page_obj else 1)

    async def info_description(self, organ_id):
        data = await self.logic.info_description(organ_id)
        return self.screen('🪶 ' + (text.safe(data.description) if data.description else 'Описание отсутствует'), 'back_info', organ_id=data.id)

    async def member(self, user_id=None, organ_id=None, page=0):
        data = await self.logic.member(user_id)
        return self.screen(text.member(data), 'member', data=data, organ_id=organ_id, page=page)

    async def create(self, name):
        data = await self.logic.create(name)
        answer = await self.info(data.organ.id)
        answer.content = '➕ Организация создана.\n\n' + answer.content
        return answer

    async def login(self, organ_id):
        data = await self.logic.login(organ_id)
        answer = await self.info(data.organ.id)
        answer.content = '🎎 Вы вступили в организацию.\n\n' + answer.content
        return answer

    async def confirm(self, action, organ_id=None, user_id=None):
        labels = {'exit': '🚪 Выйти из организации?', 'delete': '🗑️ Удалить организацию? Это действие нельзя отменить.',
                  'kick': '🥊 Выгнать участника?', 'give': '👑 Передать организацию участнику?',
                  'restore': '📜 Восстановить летопись?'}
        return self.screen(labels[action], 'confirm', action=action, organ_id=organ_id, user_id=user_id)

    async def perform(self, action, organ_id=None, user_id=None, rank=None):
        if action == 'restore':
            info = await self.logic.info(organ_id)
            permissions = info.for_buttons
            if not permissions or not permissions.is_give or permissions.organ_id != organ_id:
                raise CoreError('Нет права восстанавливать летопись')
            result = await self.logic.restore_chronicle()
            answer = await self.chronicle(organ_id)
            answer.content = f'Восстановлено записей: {result.restored}\n\n' + answer.content
            return answer
        if action == 'delete':
            await self.logic.delete(organ_id)
            answer = await self.menu()
            answer.content = '🗑️ Организация удалена.\n\n' + answer.content
            return answer
        if action == 'exit':
            if (await self.logic.info()).organ.id != organ_id:
                raise CoreError('Организация изменилась. Откройте карточку заново.')
            await self.logic.exit()
            answer = await self.menu()
            answer.content = '🚪 Вы вышли из организации.\n\n' + answer.content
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
            messages = {'kick': '🥊 Участник исключён.', 'give': '👑 Организация передана.',
                        'uprank': f'🔼 Новый ранг: {getattr(result, "new_rank", "—")}.',
                        'downrank': f'🔽 Новый ранг: {getattr(result, "new_rank", "—")}.',
                        'titul_delete': '🎖️ Титул удалён.'}
            answer.content = messages[action] + '\n\n' + answer.content
            return answer
        if action == 'capture':
            await self.logic.capture()
            answer = await self.info(organ_id)
            answer.content = '👑 Вы возглавили организацию.\n\n' + answer.content
            return answer
        raise ValueError('Неизвестное действие')

    async def titul_redact(self, user_id, organ_id, value):
        await self.logic.titul_redact(user_id, value)
        answer = await self.member(user_id, organ_id)
        answer.content = '🎖️ Титул изменён.\n\n' + answer.content
        return answer

    async def chronicle(self, organ_id, page=0, event_type=None):
        data = await self.logic.chronicle(organ_id, page, event_type)
        own = await self.logic.info(organ_id)
        permissions = own.for_buttons
        can_restore = bool(permissions and permissions.is_give and permissions.organ_id == organ_id)
        content = '📜 **Летопись**\n' + ('\n\n'.join(text.event(e) for e in data.events) or 'Записей пока нет.')
        return self.screen(content[:1900], 'chronicle', organ_id=organ_id, events=data.events,
                           page=data.page.number, max_page=data.page.max, event_type=event_type, can_restore=can_restore)

    async def chronicle_event(self, organ_id, event_id, page=0, event_type=None):
        data = await self.logic.chronicle_event(organ_id, event_id)
        return self.screen('📜 **Летопись**\n' + text.event(data, True), 'event', organ_id=organ_id, page=page, event_type=event_type)

    async def announcement(self, organ_id, value):
        current = await self.logic.info()
        if current.organ.id != organ_id:
            raise CoreError('Организация изменилась. Откройте объявление заново')
        access = await self.logic.announcement_access()
        if not access.can_send:
            raise CoreError('Нет права отправлять объявления')
        if not value.strip() or len(value) > 700:
            raise CoreError('Введите текст объявления длиной до 700 символов')
        return self.screen('📣 Предпросмотр объявления:\n\n' + text.safe(value), 'announcement_confirm', organ_id=organ_id, value=value)

    async def send_announcement(self, organ_id, value):
        current = await self.logic.info()
        if current.organ.id != organ_id:
            raise CoreError('Организация изменилась. Откройте объявление заново')
        if not (await self.logic.announcement_access()).can_send:
            raise CoreError('Нет права отправлять объявления')
        result = await self.logic.announcement_send(value)
        return self.screen(f'📣 Объявление поставлено в очередь для {result.queued_recipients} участников.', 'back_info', organ_id=organ_id)
