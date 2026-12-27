from datetime import datetime, timedelta, timezone
import re

from discord import User

from app.core.schemas import AnswerRedactSeq
from app.ds.buttons.beyonder import BeyonderIKB

from app.ds.text.beyonder import BeyonderText, MOSCOW
from app.exception.base import PermissionError
from app.exception.beyonder import (
    BeyonderDurationOverflowError,
    BeyonderInvalidDateError,
    BeyonderInvalidDurationError,
    BeyonderInvalidPointsError,
    BeyonderInvalidTargetError,
    BeyonderMultipleTargetsError,
    BeyonderNoPathError,
    BeyonderPathNotFoundError,
)
from app.logic.beyonder import BeyonderLogic
from app.service.main import BotService
from app.validate.ds import Answer


class BeyonderService(BotService):
    logic_class: type[BeyonderLogic] = BeyonderLogic
    logic: BeyonderLogic
    text: type[BeyonderText] = BeyonderText
    ikb_cls = BeyonderIKB
    IKB: BeyonderIKB

    def admin(self, requested: bool) -> bool:
        if requested and not self.ds_id_in_admins:
            raise PermissionError()
        return requested

    async def target(self, user: User | None, discord_id: str | None, oldneal_id: int | None) -> int:
        if sum(value is not None for value in (user, discord_id, oldneal_id)) > 1:
            raise BeyonderMultipleTargetsError()
        if user is not None:
            discord_id = str(user.id)
        ds_id = None
        try:
            if discord_id is not None:
                ds_id = int(discord_id.strip())
                if not 0 < ds_id < 2**64:
                    raise ValueError
            if oldneal_id is not None and not 0 < oldneal_id <= 2_147_483_647:
                raise ValueError
        except ValueError:
            raise BeyonderInvalidTargetError() from None

        if user is not None and not user.bot:
            await self.logic.register_discord(user, None, request_id=self.request_id)
        return await self.logic.resolve_target(ds_id, oldneal_id)

    async def info(self, user_id, list_context=None) -> Answer:
        data = await self.logic.info(user_id)
        own_card = user_id == self.logic.actor_id()
        view = self.IKB.card(data, user_id, own_card, list_context)
        return Answer(embed=self.text.card(data, own_card), view=view, ephemeral=True)

    async def meditation_menu(self, user_id) -> Answer:
        if user_id != self.logic.actor_id():
            raise PermissionError()
        from app.ds.view.beyonder import BeyonderMeditationView
        data = await self.logic.info(user_id)
        state = data.madness
        if not state or not state.points or not state.meditation_price:
            return Answer(content='Сейчас медитация недоступна.', view=self.IKB.card_return(user_id), ephemeral=True)
        price = state.meditation_price
        maximum = min(state.points, (data.activity_points or 0) // price)
        if not maximum:
            return Answer(
                content=f'Для медитации нужно хотя бы {price} очков активности.',
                view=self.IKB.card_return(user_id), ephemeral=True,
            )
        view = BeyonderMeditationView(service_cls=self.__class__, ds_id=self.ds_id, user_id=user_id)
        return Answer(
            content=f'🧘 Сколько очков безумия снять? За каждое нужно {price} очков активности. '
                    f'Введите число от 1 до {maximum} или выберите «Снять максимум».',
            view=view, ephemeral=True,
        )

    async def prepare_meditation(self, user_id, value) -> Answer:
        if user_id != self.logic.actor_id():
            raise PermissionError()
        data = await self.logic.info(user_id)
        state = data.madness
        if not state or state.meditation_price <= 0 or data.activity_points is None:
            raise BeyonderInvalidPointsError()
        maximum = min(state.points, data.activity_points // state.meditation_price)
        try:
            points = maximum if str(value).strip().lower() == 'max' else int(str(value).strip())
            if not 0 < points <= maximum:
                raise ValueError
        except ValueError:
            raise BeyonderInvalidPointsError() from None
        from app.ds.view.beyonder import BeyonderMeditationConfirmView
        view = BeyonderMeditationConfirmView(service_cls=self.__class__, ds_id=self.ds_id, user_id=user_id, points=points)
        return Answer(content=f'🧘 Снять {points} очков безумия за {points * state.meditation_price} очков активности?', view=view, ephemeral=True)

    async def confirm_meditation(self, user_id, points) -> Answer:
        if user_id != self.logic.actor_id():
            raise PermissionError()
        data = await self.logic.meditate(points)
        content = (f'🧘 Снято безумия: {data.removed}. Потрачено активности: {data.spent}. '
                   f'Осталось безумия: {data.madness.points}; активности: {data.activity_points}.')
        content += ''.join(f'\n{line}' for line in self.text.madness_details(data.madness))
        return Answer(content=content, view=self.IKB.card_return(user_id), ephemeral=True)

    async def main_info(self, user_id, list_context) -> Answer:
        from app.service.info import InfoService

        service = InfoService(self.user, self.guild, user_id=self.logic.user_id, request_id=self.request_id)
        return await service.info_by_user_id(user_id, beyonder_list_context=list_context)

    async def history(self, user_id, list_context, show_restore, page, restored=None) -> Answer:
        per_page = 5
        data = await self.logic.history(user_id, page, per_page)
        max_page = max(1, (data.total + per_page - 1) // per_page)
        if page >= max_page:
            page = max_page - 1
            data = await self.logic.history(user_id, page, per_page)
        can_restore = show_restore and user_id == self.logic.actor_id()
        view = self.IKB.history(user_id, list_context, can_restore, page, max_page)
        content = f'📥 Импортировано записей: {restored}.' if restored is not None else None
        return Answer(content=content, embed=self.text.history(data), view=view, ephemeral=True)

    async def restore_history(self, list_context) -> Answer:
        result = await self.logic.restore_history()
        return await self.history(self.logic.actor_id(), list_context, False, 0, result.restored)

    async def study(self, user_id, value) -> Answer:
        if user_id != self.logic.actor_id():
            raise PermissionError()
        try:
            points = int(value.strip())
            if not 0 < points <= 2_147_483_647:
                raise ValueError
        except ValueError:
            raise BeyonderInvalidPointsError() from None
        data = await self.logic.study(points)
        view = self.IKB.card_return(user_id)
        return Answer(
            content=self.text.study(data),
            view=view, ephemeral=True,
        )

    def progression_result(self, data: AnswerRedactSeq, title: str) -> Answer:
        user = data.purpose or data.user
        view = self.IKB.card_return(user.user_id)
        return Answer(
            embed=self.text.progression(data, title),
            view=view, ephemeral=True,
        )

    async def drink_from_card(self, user_id, path_name) -> Answer:
        return await self.drink(user_id, path_name, False)

    async def drink(self, user_id, path_name, admin, seq=None) -> Answer:
        admin = self.admin(admin)
        if seq is not None and not admin:
            raise PermissionError()
        data = await self.logic.drink(user_id, path_name.strip(), admin, **({'seq': seq} if seq is not None else {}))
        return self.progression_result(data, '🧪 Зелье выпито')

    async def prepare_upseq(self, user_id, path_name, admin, seq=None) -> Answer:
        admin = self.admin(admin)
        if seq is not None and not admin:
            raise PermissionError()
        if user_id != self.logic.actor_id() and not admin:
            raise PermissionError()
        info = await self.logic.time_info(user_id, to_raise=not admin)
        current_path = path_name or (info.beyonder.path_name if info.beyonder else None)
        if not current_path:
            raise BeyonderPathNotFoundError()
        path = await self.logic.path(current_path.strip())
        current = await self.logic.path(info.beyonder.path_name)
        ga = await self.logic.ga(current.ga.ga_id)
        preview = await self.logic.promotion_preview(user_id, path.name, admin=admin, **({'seq': seq} if seq is not None else {}))
        view = self.IKB.upseq(user_id, path, ga, admin, **({'seq': seq} if seq is not None else {}))
        return Answer(
            embed=self.text.upseq_confirmation(info, path.name, preview),
            view=view, ephemeral=True,
        )

    async def confirm_upseq(self, user_id, path_name, admin, seq=None) -> Answer:
        admin = self.admin(admin)
        if seq is not None and not admin:
            raise PermissionError()
        if user_id != self.logic.actor_id() and not admin:
            raise PermissionError()
        data = await self.logic.upseq(user_id, path_name, admin, **({'seq': seq} if seq is not None else {}))
        return self.progression_result(data, '🚀 Продвижение завершено')

    async def cancel_upseq(self, user_id) -> Answer:
        answer = await self.info(user_id)
        answer.content = '❌ Продвижение отменено.'
        return answer

    async def downseq(self, user_id, path_name, admin, seq=None) -> Answer:
        admin = self.admin(admin)
        if seq is not None and not admin:
            raise PermissionError()
        data = await self.logic.downseq(user_id, path_name.strip() if path_name else None, admin, **({'seq': seq} if seq is not None else {}))
        return self.progression_result(data, '⬇️ Последовательность понижена')

    async def prepare_kill(self, user_id, admin) -> Answer:
        admin = self.admin(admin)
        if user_id != self.logic.actor_id() and not admin:
            raise PermissionError()
        data = await self.logic.info(user_id)
        if data.beyonder is None:
            raise BeyonderNoPathError()
        view = self.IKB.kill(user_id, admin)
        return Answer(
            embed=self.text.kill_confirmation(data, user_id == self.logic.actor_id()),
            view=view, ephemeral=True,
        )

    async def confirm_kill(self, user_id, admin) -> Answer:
        await self.logic.kill(user_id, self.admin(admin))
        return Answer(content='☠️ Потусторонний потерял контроль.', ephemeral=True)

    async def cancel_kill(self, user_id) -> Answer:
        answer = await self.info(user_id)
        answer.content = 'Потусторонний смог успокоиться и не потерять контроль.'
        return answer

    async def time_info(self, user_id, list_context=None) -> Answer:
        data = await self.logic.time_info(user_id)
        can_advance = user_id == self.logic.actor_id() and data.is_upseq and (data.total_seconds or 0) <= 0
        view = self.IKB.time(user_id, list_context, can_advance)
        return Answer(embed=self.text.time_info(data), view=view, ephemeral=True)

    async def time_redact(self, user_id, value, admin) -> Answer:
        scales = {'y': 31536000, 'w': 604800, 'd': 86400, 'h': 3600, 'm': 60, 's': 1}
        match = re.fullmatch(r'([+-]?)((?:[0-9]+[ywdhms])+)', value.strip())
        if not match:
            raise BeyonderInvalidDurationError()
        sign, units = match.groups()
        try:
            seconds = sum(int(number) * scales[unit] for number, unit in re.findall(r'([0-9]+)([ywdhms])', units))
            duration = timedelta(seconds=seconds if sign == '+' else -seconds)
        except (OverflowError, ValueError):
            raise BeyonderDurationOverflowError() from None
        data = await self.logic.time_redact(user_id, duration, self.admin(admin))
        return Answer(embed=self.text.time_changed(data), ephemeral=True)

    async def time_replace(self, user_id, value, admin) -> Answer:
        try:
            date = datetime.strptime(value.strip(), '%d.%m.%Y %H:%M').replace(tzinfo=MOSCOW)
            date = date.astimezone(timezone.utc).replace(tzinfo=None)
        except (ValueError, OverflowError):
            raise BeyonderInvalidDateError() from None
        data = await self.logic.time_replace(user_id, date, self.admin(admin))
        return Answer(embed=self.text.time_changed(data), ephemeral=True)

    async def list_for_card(self, user_id, path_name) -> Answer:
        path = await self.logic.path(path_name)
        return await self.list(path.path_id, user_id, None, 0)

    async def list(self, path_id, source_user_id, wiki_context, page) -> Answer:
        data = await self.logic.list(path_id, page)
        max_page = max(1, data.page.max if data.page else 1)
        page = data.page.number if data.page else 0
        view = self.IKB.list(data, path_id, source_user_id, wiki_context, page, max_page)
        return Answer(embed=self.text.path_list(data), view=view, ephemeral=True)

    async def wiki_path(self, path_id, wiki_context) -> Answer:
        from app.service.wiki import WikiService

        method, kwargs = wiki_context
        if method == 'stats_paths':
            from app.service.stats import StatsService

            service = StatsService(self.user, self.guild, user_id=self.logic.user_id, request_id=self.request_id)
            return await service.paths(**kwargs)
        service = await WikiService.from_discord(self.user, self.guild)
        return await getattr(service, method)(path_id=path_id, **kwargs)

    async def promotion_paths(self, user_id, admin, query=None, page=0, group=None, selected=None, seq=None):
        from discord import Embed
        from app.ds.view.beyonder import PromotionPathsView
        from app.validate.ds import Answer
        if user_id != self.logic.actor_id() and not self.admin(admin):
            raise PermissionError()
        if query:
            data = await self.logic.client.search_path(query, page=0, per_page=100)
        else:
            data = await self.logic.client.get_paths()
        paths = sorted(data.paths or [], key=lambda p: p.path_id)
        description = f'Найдено: {len(paths)}' + (f' · стр. {page+1}' if query else '')
        return Answer(embed=Embed(title='⚗️ Выберите путь', description=description),
            view=PromotionPathsView(service_cls=type(self), ds_id=self.ds_id, user_id=user_id,
                                    admin=admin, paths=paths, query=query, page=page, group=group, selected=selected, seq=seq), ephemeral=True)
