import json
import math

from pydantic import ValidationError

from app.core.schemas import QueryPromoCodeCreate, PromoCodeReward, PromoCodeBuff
from app.exception.base import CoreError, PermissionError
from app.logic.promocode_admin import PromoCodeAdminLogic
from app.service.base import BaseService
from app.validate.ds import Answer


class PromoCodeAdminService(BaseService):
    logic_class = PromoCodeAdminLogic

    def guard(self, admin=False):
        if self.guild is not None or (admin and not self.ds_id_in_admins):
            raise PermissionError()
        if self.logic.user_id is None:
            raise CoreError('Не удалось определить аккаунт OldNeal.')

    async def listing(self, page):
        self.guard()
        data = await self.logic.listing(page)
        entries = [f'{p.code} · активаций {p.total_activation_count}/{p.total_activation_limit or "∞"}' for p in data.items]
        return Answer(content=(f'Промокоды · страница {page + 1}\n' + ('\n'.join(entries) or 'Нет промокодов.'))[:2000], ephemeral=True)

    async def prepare(self, code, total, user, cooldown, rewards):
        self.guard(admin=True)
        try:
            parsed = json.loads(rewards)
            if not isinstance(parsed, dict) or set(parsed) - {'items', 'buffs'}:
                raise ValueError('Ожидается объект с полями items и buffs.')
            data = QueryPromoCodeCreate(code=code.strip(), total_activation_limit=int(total),
                user_activation_limit=None if user.strip() == '-' else int(user),
                activation_cooldown_seconds=int(cooldown), **parsed)
            if (not data.code or any(c.isspace() for c in data.code) or len(data.code) > 100 or not 0 < data.total_activation_limit <= 2147483647
                or (data.user_activation_limit is not None and not 0 < data.user_activation_limit <= 2147483647)
                or not 0 <= data.activation_cooldown_seconds <= 2147483647 or not (data.items or data.buffs)):
                raise ValueError('Проверьте код, лимиты и награды.')
            if any(not 0 < item.item_id <= 2147483647 or not 0 < item.quantity <= 2147483647 for item in data.items):
                raise ValueError('Проверьте ID и количество предметов.')
            if any(not b.definition or (b.magnitude is not None and (not math.isfinite(b.magnitude) or not 0 < b.magnitude <= 1000000))
                   or (b.duration_seconds is not None and not 0 < b.duration_seconds <= 2147483647)
                   or (b.uses is not None and not 0 < b.uses <= 2147483647) for b in data.buffs):
                raise ValueError('Проверьте параметры эффектов.')
        except (ValueError, TypeError, ValidationError) as error:
            raise CoreError(f'Некорректные данные промокода: {error}') from None
        from app.ds.view.buff_admin import AdminConfirmView
        item_lines = [f'Предмет #{i.item_id}: {i.quantity} шт.' for i in data.items]
        buff_lines = [f'Эффект {b.definition}: величина {b.magnitude}, срок {b.duration_seconds or "по умолчанию"}, применения {b.uses or "по умолчанию"}' for b in data.buffs]
        summary = (f'Код: {data.code}\nОбщий лимит: {data.total_activation_limit}\n'
                   f'Лимит на игрока: {data.user_activation_limit}\nИнтервал: {data.activation_cooldown_seconds} с\n'
                   + '\n'.join(item_lines + buff_lines)).replace('`', 'ˋ').replace('@', '@\u200b')
        if len(summary) > 1800:
            raise CoreError('Слишком много наград для подтверждения.')
        return Answer(content=f'Подтвердите создание промокода:\n```\n{summary}\n```',
            view=AdminConfirmView(self.__class__, self.ds_id, action='create', data=data, actor_id=self.logic.user_id), ephemeral=True)

    async def start(self, code, total, user, cooldown):
        self.guard(admin=True)
        code = code.strip()
        try:
            total, user, cooldown = int(total), int(user), int(cooldown)
            if (not code or len(code) > 100 or any(c.isspace() for c in code)
                or not 0 < total <= 2147483647 or not 0 < user <= 2147483647
                or not 0 <= cooldown <= 2147483647):
                raise ValueError
        except ValueError:
            raise CoreError('Проверьте код без пробелов, положительные лимиты и интервал в секундах.') from None
        if await self.logic.exists(code):
            raise CoreError('Такой промокод уже существует.')
        return await self.wizard(QueryPromoCodeCreate(code=code, total_activation_limit=total,
            user_activation_limit=user, activation_cooldown_seconds=cooldown))

    async def wizard(self, draft, mode='summary', page=0):
        from app.ds.view.promocode_admin import PromoRewardView
        self.guard(admin=True)
        entries, pages = [], 1
        if mode == 'items':
            result = await self.logic.inventory(page)
            entries = [item for item in result.items if item.quantity and item.quantity > 0]
            page = result.page.number if result.page else 0
            pages = max(1, result.page.max if result.page else 1)
        elif mode == 'buffs':
            catalog = [e for e in await self.logic.catalog() if not e.scopes or 'personal' in e.scopes]
            pages = max(1, (len(catalog) + 9) // 10)
            page = max(0, min(page, pages - 1))
            entries = catalog[page * 10:(page + 1) * 10]
        items = ', '.join(f'#{i.item_id} × {i.quantity}' for i in draft.items) or 'нет'
        buffs = ', '.join(f'{b.definition} × {b.magnitude or "по умолчанию"}' for b in draft.buffs) or 'нет'
        content = (f'🎟 Промокод {draft.code}\nЛимит: {draft.total_activation_limit}, '
                   f'на игрока: {draft.user_activation_limit}, пауза: {draft.activation_cooldown_seconds} с.\n'
                   f'Предметы: {items}\nЭффекты: {buffs}\n'
                   + ({'items': 'Выберите предмет из инвентаря.', 'buffs': 'Выберите эффект.', 'summary': 'Добавьте награды и продолжите.'}[mode]))
        return Answer(content=content[:2000], view=PromoRewardView(self.__class__, self.ds_id,
            draft=draft, actor_id=self.logic.user_id, mode=mode, entries=entries, page=page, pages=pages), ephemeral=True)

    async def add_item(self, draft, actor_id, item_id, raw):
        self.guard(admin=True)
        if actor_id != self.logic.user_id:
            raise CoreError('Аккаунт изменился. Повторите команду.')
        try:
            quantity = int(raw)
            if not 0 < quantity <= 2147483647:
                raise ValueError
        except ValueError:
            raise CoreError('Введите положительное количество.') from None
        item = await self.logic.item(item_id)
        if not item.quantity or quantity > item.quantity:
            raise CoreError('Такого количества предметов нет в инвентаре.')
        items = [i for i in draft.items if i.item_id != item_id] + [PromoCodeReward(item_id=item_id, quantity=quantity)]
        return await self.wizard(draft.model_copy(update={'items': items}))

    async def add_buff(self, draft, actor_id, definition, magnitude, duration, uses):
        self.guard(admin=True)
        if actor_id != self.logic.user_id:
            raise CoreError('Аккаунт изменился. Повторите команду.')
        entries = await self.logic.catalog()
        if not any(e.definition == definition and (not e.scopes or 'personal' in e.scopes) for e in entries):
            raise CoreError('Эффект больше недоступен.')
        try:
            magnitude = int(magnitude)
            duration = None if duration.strip() == '-' else int(duration)
            uses = None if uses.strip() == '-' else int(uses)
            if not 0 < magnitude <= 1000000 or any(v is not None and not 0 < v <= 2147483647 for v in (duration, uses)):
                raise ValueError
        except ValueError:
            raise CoreError('Укажите величину от 1 до 1000000, срок и применения в секундах или -.') from None
        buffs = [b for b in draft.buffs if b.definition != definition] + [PromoCodeBuff(definition=definition, magnitude=magnitude, duration_seconds=duration, uses=uses)]
        return await self.wizard(draft.model_copy(update={'buffs': buffs}))

    async def confirm_draft(self, draft, actor_id):
        self.guard(admin=True)
        if actor_id != self.logic.user_id:
            raise CoreError('Аккаунт изменился. Повторите команду.')
        return await self.prepare(draft.code, str(draft.total_activation_limit), str(draft.user_activation_limit),
            str(draft.activation_cooldown_seconds), json.dumps({'items': [i.model_dump() for i in draft.items], 'buffs': [b.model_dump() for b in draft.buffs]}))

    async def execute(self, action, data, actor_id):
        self.guard(admin=True)
        if action != 'create' or self.logic.user_id != actor_id:
            raise CoreError('Аккаунт изменился. Повторите команду.')
        result = await self.logic.create(data)
        return Answer(content=f'✅ Промокод создан: {result.code}.', ephemeral=True)
