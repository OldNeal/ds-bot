import json
import math

from pydantic import ValidationError

from app.core.schemas import QueryPromoCodeCreate, PromoCodeReward, PromoCodeBuff
from app.ds.buttons.promocode_admin import PromoCodeAdminIKB
from app.ds.text.promocode_admin import PromoCodeAdminText
from app.exception.base import BotError, CoreError, PermissionError
from app.logic.promocode_admin import PromoCodeAdminLogic
from app.service.main import BotService
from app.validate.ds import Answer


class PromoCodeAdminService(BotService):
    logic_class = PromoCodeAdminLogic
    text = PromoCodeAdminText
    ikb_cls = PromoCodeAdminIKB

    def guard(self, admin=False):
        if self.guild is not None or (admin and not self.ds_id_in_admins):
            raise PermissionError()
        if self.logic.user_id is None:
            raise CoreError(self.text.account_missing)

    async def listing(self, page):
        self.guard()
        data = await self.logic.listing(page)
        return Answer(embed=self.text.listing(data, page), ephemeral=True)

    async def prepare(self, code, total, user, cooldown, rewards):
        self.guard(admin=True)
        try:
            parsed = json.loads(rewards)
            if not isinstance(parsed, dict) or set(parsed) - {'items', 'buffs'}:
                raise ValueError(self.text.invalid_rewards)
            data = QueryPromoCodeCreate(code=code.strip(), total_activation_limit=int(total),
                user_activation_limit=None if user.strip() == '-' else int(user),
                activation_cooldown_seconds=int(cooldown), **parsed)
            if (not data.code or any(c.isspace() for c in data.code) or len(data.code) > 100 or not 0 < data.total_activation_limit <= 2147483647
                or (data.user_activation_limit is not None and not 0 < data.user_activation_limit <= 2147483647)
                or not 0 <= data.activation_cooldown_seconds <= 2147483647 or not (data.items or data.buffs)):
                raise ValueError(self.text.invalid_values)
            if any(not 0 < item.item_id <= 2147483647 or not 0 < item.quantity <= 2147483647 for item in data.items):
                raise ValueError(self.text.invalid_items)
            if any(not b.definition or (b.magnitude is not None and (not math.isfinite(b.magnitude) or not 0 < b.magnitude <= 1000000))
                   or (b.duration_seconds is not None and not 0 < b.duration_seconds <= 2147483647)
                   or (b.uses is not None and not 0 < b.uses <= 2147483647) for b in data.buffs):
                raise ValueError(self.text.invalid_buffs)
        except (ValueError, TypeError, ValidationError) as error:
            raise CoreError(self.text.invalid_input(error)) from None
        buff_names = await self.buff_names() if data.buffs else {}
        embed = self.text.confirmation(data, buff_names)
        if len(embed.description) > 4000:
            raise CoreError(self.text.too_many_rewards)
        return Answer(
            embed=embed,
            view=self.IKB.confirmation(data, self.logic.user_id),
            ephemeral=True,
        )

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
            raise CoreError(self.text.invalid_start) from None
        if await self.logic.exists(code):
            raise CoreError(self.text.already_exists)
        return await self.wizard(QueryPromoCodeCreate(code=code, total_activation_limit=total,
            user_activation_limit=user, activation_cooldown_seconds=cooldown))

    async def wizard(self, draft, mode='summary', page=0):
        self.guard(admin=True)
        entries, pages = [], 1
        catalog = None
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
        buff_names = {}
        if draft.buffs:
            buff_names = (
                {entry.definition: entry.name for entry in catalog}
                if catalog is not None else await self.buff_names()
            )
        content, embed = self.text.wizard(draft, mode, buff_names)
        return Answer(
            content=content,
            embed=embed,
            view=self.IKB.wizard(draft, self.logic.user_id, mode, entries, page, pages, buff_names),
            ephemeral=True,
        )

    async def buff_names(self):
        try:
            catalog = await self.logic.catalog()
        except BotError:
            return {}
        return {entry.definition: entry.name for entry in catalog}

    async def add_item(self, draft, actor_id, item_id, raw):
        self.guard(admin=True)
        if actor_id != self.logic.user_id:
            raise CoreError(self.text.account_changed)
        try:
            quantity = int(raw)
            if not 0 < quantity <= 2147483647:
                raise ValueError
        except ValueError:
            raise CoreError(self.text.invalid_quantity) from None
        item = await self.logic.item(item_id)
        if not item.quantity or quantity > item.quantity:
            raise CoreError(self.text.unavailable_quantity)
        items = [i for i in draft.items if i.item_id != item_id] + [PromoCodeReward(item_id=item_id, quantity=quantity)]
        return await self.wizard(draft.model_copy(update={'items': items}))

    async def add_buff(self, draft, actor_id, definition, magnitude, duration, uses):
        self.guard(admin=True)
        if actor_id != self.logic.user_id:
            raise CoreError(self.text.account_changed)
        entries = await self.logic.catalog()
        if not any(e.definition == definition and (not e.scopes or 'personal' in e.scopes) for e in entries):
            raise CoreError(self.text.unavailable_buff)
        try:
            magnitude = int(magnitude)
            duration = None if duration.strip() == '-' else int(duration)
            uses = None if uses.strip() == '-' else int(uses)
            if not 0 < magnitude <= 1000000 or any(v is not None and not 0 < v <= 2147483647 for v in (duration, uses)):
                raise ValueError
        except ValueError:
            raise CoreError(self.text.invalid_buff_input) from None
        buffs = [b for b in draft.buffs if b.definition != definition] + [PromoCodeBuff(definition=definition, magnitude=magnitude, duration_seconds=duration, uses=uses)]
        return await self.wizard(draft.model_copy(update={'buffs': buffs}))

    async def confirm_draft(self, draft, actor_id):
        self.guard(admin=True)
        if actor_id != self.logic.user_id:
            raise CoreError(self.text.account_changed)
        return await self.prepare(draft.code, str(draft.total_activation_limit), str(draft.user_activation_limit),
            str(draft.activation_cooldown_seconds), json.dumps({'items': [i.model_dump() for i in draft.items], 'buffs': [b.model_dump() for b in draft.buffs]}))

    async def execute(self, action, data, actor_id):
        self.guard(admin=True)
        if action != 'create' or self.logic.user_id != actor_id:
            raise CoreError(self.text.account_changed)
        result = await self.logic.create(data)
        return Answer(content=self.text.created(result.code), ephemeral=True)
