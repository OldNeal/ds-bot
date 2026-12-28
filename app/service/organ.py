from app.service.main import BotService
from app.logic.organ import OrganLogic
from app.ds.text.organ import OrganText
from app.ds.buttons.organ import OrganIKB
from app.exception.base import CoreError
from app.validate.ds import Answer


class OrganService(BotService):
    logic_class = OrganLogic
    text = OrganText
    ikb_cls = OrganIKB

    def screen(self, content, mode, *, embed=None, **kwargs):
        return Answer(content=content, embed=embed, view=self.IKB.screen(mode, **kwargs), ephemeral=True)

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
