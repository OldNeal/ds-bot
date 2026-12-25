from dataclasses import dataclass
import json
from uuid import uuid4

from app.core.schemas import AnswerUserBody, ItemInfo
from app.ds.buttons.items import ItemIKB
from app.ds.text.items import ItemText
from app.exception.base import BotError, CoreError, PermissionError
from app.logic.items import ItemLogic
from app.service.main import BotService
from app.validate.ds import Answer
from app.validate.item_action import ItemActionDraft, action_token, instance_options, item_actions
from app.validate.item_input import coerce_setting_input
from app.validate.item_quantity import MAX_ITEM_VALUE, parse_number


@dataclass(frozen=True)
class ItemRequest:
    action: str
    item_id: int
    quantity: int
    recipient_id: int
    source: str


@dataclass(frozen=True)
class ItemPreview:
    item: ItemInfo
    recipient: AnswerUserBody
    available: int


class ItemService(BotService):
    logic_class: type[ItemLogic] = ItemLogic
    logic: ItemLogic
    text: type[ItemText] = ItemText
    ikb_cls = ItemIKB
    IKB: ItemIKB

    async def action_catalog(self, page: int = 0, notice: str | None = None) -> Answer:
        from app.ds.view.action_use import ActionCatalogView
        self.actor_id()
        actions = [action for action in await self.logic.actions() if action.source != 'item']
        pages = max(1, (len(actions) + 24) // 25)
        page = max(0, min(page, pages - 1))
        entries = actions[page * 25:(page + 1) * 25]
        lines = []
        for action in entries:
            details = action.description or ''
            if action.price is not None:
                details += f' Стоимость: {action.price} очков активности' + (' за каждое введённое очко.' if action.min_points is not None else ' за применение.')
            if not action.available:
                details += f' Недоступно: {action.reason or "причина не указана"}.'
            lines.append(f'**{action.name}** — {details}')
        content = '\n'.join(filter(None, [notice, '✨ **Действия**\nВыберите действие или откройте предметы.', *lines]))
        return Answer(content=content[:2000], view=ActionCatalogView(
            self.__class__, self.ds_id, actions=entries, page=page, pages=pages), ephemeral=True)

    async def prepare_catalog_action(self, code: str, page: int = 0) -> Answer:
        from app.ds.view.action_use import ActionConfirmView
        action = next((a for a in await self.logic.actions() if a.source != 'item' and a.code == code), None)
        if action is None:
            raise CoreError('Действие больше недоступно')
        if not action.available:
            raise CoreError(action.reason or 'Действие недоступно')
        prompt = f'✨ **{action.name}**\n{action.description}'
        if action.price is not None:
            prompt += f'\nСтоимость: {action.price} очков активности' + (' за каждое введённое очко.' if action.min_points is not None else ' за применение.')
        if action.min_points is not None:
            if action.min_points == 0:
                prompt += '\nУкажите расход очков активности. Введите 0 для просмотра прогресса.'
            else:
                prompt += '\nУкажите, сколько очков безумия снять.'
        else:
            prompt += '\nПодтвердите выполнение.'
        return Answer(content=prompt, view=ActionConfirmView(
            self.__class__, self.ds_id, action=action, page=page, actor_id=self.actor_id()), ephemeral=True)

    async def confirm_catalog_action(self, action, page, actor_id, points, request_id) -> Answer:
        if self.actor_id() != actor_id:
            raise CoreError('Действие устарело. Откройте /use заново.')
        if action.min_points is not None and (points is None or points < action.min_points):
            raise CoreError(f'Введите целое число не меньше {action.min_points}.')
        result = (await self.logic.execute(action.code, points, request_id)).result
        if hasattr(result, 'removed'):
            notice = (f'Снято безумия: {result.removed}. Потрачено активности: {result.spent}. '
                      f'Осталось безумия: {result.madness.points}; активности: {result.activity_points}.')
        elif hasattr(result, 'buff'):
            notice = (f'Способность применена. Потрачено активности: {result.spent}; '
                      f'осталось: {result.activity_points}. Эффект: {result.buff.definition}.')
        else:
            from app.ds.text.beyonder import BeyonderText
            notice = BeyonderText.study(result)
        try:
            return await self.action_catalog(page, notice=notice)
        except BotError:
            return Answer(content=notice, ephemeral=True)

    async def use_selection(self, page: int = 0, notice: str | None = None) -> Answer:
        self.actor_id()
        data = await self.logic.items('inventory', max(page, 0))
        page = data.page.number if data.page else 0
        pages = max(1, data.page.max if data.page else 1)
        items = [item for item in data.items
                 if item.parameters.usable and (item.quantity or 0) > 0 and item_actions(item.actions)]
        return Answer(
            content=notice or self.text.use_selection(bool(items)),
            view=self.IKB.use_selection(items=items, page=page, pages=pages), ephemeral=True,
        )

    async def start_item_use(self, item_id: int, page: int = 0, token: str | None = None, action_page: int = 0) -> Answer:
        item = await self.logic.item(item_id, 'inventory')
        stacks = [stack for stack in item.stacks or [] if stack.quantity > 0]
        stack = max(stacks, key=lambda stack: stack.quantity, default=None)
        actions = item_actions(item.actions)
        if not item.parameters.usable or not stack or not actions:
            raise CoreError('Предмет или действие больше недоступны')
        if token is None and len(actions) > 1:
            return Answer(content=self.text.use_actions(item.name),
                          view=self.IKB.use_actions(item_id=item_id, page=page, actions=actions, action_page=action_page), ephemeral=True)
        matches = [tag for tag in actions if token is None or action_token(tag) == token]
        if not item.parameters.stackable and len(stacks) > 1:
            if len(matches) == 1:
                options = instance_options(stacks, actions, matches[0])
                return Answer(
                    content='Выберите экземпляр предмета.',
                    view=self.IKB.use_actions(item_id=item_id, page=page, actions=options,
                                              action_page=action_page, parent_token=token),
                    ephemeral=True,
                )
            selected = [(tag, candidate) for tag in actions for candidate in stacks
                        if action_token(f'{tag}:{candidate.id}') == token]
            if len(selected) != 1:
                raise CoreError('Экземпляр больше недоступен')
            tag, stack = selected[0]
            matches = [tag]
        if len(matches) != 1:
            raise CoreError('Действие больше недоступно')
        tag = matches[0]
        draft = ItemActionDraft(id=uuid4().hex, action=tag, stack_id=stack.id, metadata=actions[tag])
        return self.use_step(item_id, page, draft, self.actor_id(), maximum=min(MAX_ITEM_VALUE, stack.quantity))

    def use_step(self, item_id, page, draft, actor_id, maximum=1) -> Answer:
        return Answer(content=self.text.use_step(draft, maximum), view=self.IKB.use_step(
            item_id=item_id, page=page, draft=draft, actor_id=actor_id, maximum=maximum,
        ), ephemeral=True)

    async def use_quantity(self, item_id, page, draft, actor_id, raw):
        if self.actor_id() != actor_id:
            raise CoreError('Действие устарело. Откройте предмет заново.')
        item = await self.logic.item(item_id, 'inventory')
        if item_actions(item.actions).get(draft.action) != draft.metadata:
            raise CoreError('Действие больше недоступно')
        stack = max((stack for stack in item.stacks or [] if stack.quantity > 0), key=lambda stack: stack.quantity, default=None)
        if stack is None:
            raise CoreError('Предмет больше недоступен')
        quantity = parse_number(raw, min(MAX_ITEM_VALUE, stack.quantity))
        updated = draft.model_copy(update={'stack_id': stack.id, 'quantity': quantity})
        return self.use_step(item_id, page, updated, actor_id)

    async def use_value(self, item_id, page, draft, actor_id, raw: str | None = None, member=None, option_index=None) -> Answer:
        if self.actor_id() != actor_id or draft.next_argument is None:
            raise CoreError('Действие устарело. Откройте предмет заново.')
        key, parameter = draft.next_argument
        if raw is None and member is None and option_index is None:
            if parameter.required:
                raise CoreError('Этот параметр обязателен')
            updated = draft.model_copy(update={'skipped': [*draft.skipped, key]})
        else:
            try:
                if parameter.is_user:
                    value = await self.recipient_id(member=member, oldneal_id=raw if member is None else None)
                    if value is None or await self.logic.account(value) is None:
                        raise CoreError('Аккаунт пользователя не найден')
                else:
                    options = parameter.options()
                    if option_index is not None:
                        if not 0 <= option_index < len(options):
                            raise ValueError('Недопустимый вариант.')
                        value = options[option_index][1]
                    else:
                        value = coerce_setting_input(raw, parameter)
                    if parameter.required and isinstance(value, str) and not value.strip():
                        raise ValueError('Введите значение.')
                    if (options or parameter.allowed_values is not None) and not any(
                        type(value) is type(option) and value == option for _, option in options
                    ):
                        raise ValueError('Выберите одно из допустимых значений.')
                    json.dumps(value, allow_nan=False)
            except (ValueError, TypeError) as error:
                raise CoreError(str(error) or 'Введите корректное значение') from None
            updated = draft.model_copy(update={'values': draft.values | {key: value}})
        return self.use_step(item_id, page, updated, actor_id)

    async def confirm_use(self, item_id, page, draft, actor_id) -> Answer:
        if self.actor_id() != actor_id or draft.next_argument is not None:
            raise CoreError('Действие устарело. Откройте предмет заново.', status_code=400)
        item = await self.logic.item(item_id, 'inventory')
        current = item_actions(item.actions).get(draft.action)
        if not item.parameters.usable or current != draft.metadata or not any(
            s.id == draft.stack_id and s.quantity >= draft.quantity for s in item.stacks or []
        ):
            raise CoreError('Предмет или действие изменились. Откройте предмет заново.', status_code=400)
        arguments = {key: value for key, value in draft.values.items()
                     if draft.metadata.arguments[key].location == 'arguments'}
        recipient = next((value for key, value in draft.values.items()
                          if draft.metadata.arguments[key].location == 'body'), None)
        result = await self.logic.use(item_id, draft.stack_id, draft.action, arguments, recipient, draft.quantity, request_id=draft.id)
        notice = self.text.used(draft.metadata.button_text, result.item.name, draft.quantity)
        try:
            return await self.use_selection(page, notice=notice)
        except BotError:
            return Answer(content=notice, ephemeral=True)

    def actor_id(self):
        if self.logic.user_id is None:
            raise CoreError('Не удалось определить аккаунт OldNeal')
        return self.logic.user_id

    async def can_manage(self):
        return self.actor_id() in self.settings.item_admin_user_ids

    async def check_action(self, action: str):
        if action != 'transfer' and not await self.can_manage():
            raise PermissionError()

    async def recipient_id(self, member=None, discord_id=None, oldneal_id=None):
        if member is not None or discord_id:
            value = member.id if member is not None else parse_number(discord_id, 2**64 - 1)
            user_id = await self.logic.store.user.get_user_id_by_ds_id(value)
            account = await self.logic.account(user_id) if user_id else None
            if account is None or account.discord is None or account.discord.ds_id != value:
                raise CoreError('У пользователя Discord нет привязанного аккаунта OldNeal')
            return user_id
        if oldneal_id:
            return parse_number(oldneal_id, MAX_ITEM_VALUE)
        return None

    async def preview(self, request: ItemRequest):
        await self.check_action(request.action)
        actor_id = self.actor_id()
        if request.action == 'transfer' and request.recipient_id == actor_id:
            raise CoreError('Нельзя передать предмет себе')
        recipient = await self.logic.account(request.recipient_id)
        if recipient is None:
            raise CoreError('Аккаунт получателя не найден')
        item = await self.logic.item(request.item_id, 'items')
        owner = actor_id if request.action == 'transfer' else recipient.user_id
        if owner == actor_id:
            owned = await self.logic.item(request.item_id, 'inventory')
            available = owned.quantity or 0
        else:
            inventory = await self.logic.items('inventory', None, owner)
            available = next((entry.quantity or 0 for entry in inventory.items
                              if entry.item_id == request.item_id), 0)
        return ItemPreview(item, recipient, available)
    async def show_list(
        self, source: str, page: int = 0, *, query: str = '', transfer: bool = False,
        notice: str | None = None, profile=None,
    ) -> Answer:
        self.actor_id()
        try:
            data = await self.logic.items(source, page, search=query or None)
        except CoreError as error:
            if not page or error.code != 475:
                raise
            data = await self.logic.items(source, 0, search=query or None)
        pages = data.page.max if data.page else int(bool(data.items))
        page = data.page.number if data.page else 0
        if page and page >= pages:
            return await self.show_list(
                source, max(0, pages - 1), query=query, transfer=transfer, notice=notice, profile=profile,
            )
        items = data.items
        return Answer(
            content=notice,
            embed=self.text.item_list(items, inventory=source == 'inventory', transfer=transfer),
            view=self.IKB.item_list(
                source=source, page=page, pages=pages, items=items,
                query=query, transfer=transfer, profile=profile,
            ),
            ephemeral=True,
        )

    async def show_card(
        self, source: str, item_id: int, page: int, query: str, profile=None,
    ) -> Answer:
        item = await self.logic.item(item_id, source)
        return Answer(
            embed=self.text.card(item, inventory=source == 'inventory'),
            view=self.IKB.card(
                source=source, item=item, page=page, query=query,
                admin=await self.can_manage(), profile=profile,
            ),
            ephemeral=True,
        )

    async def prepare_transfer(self, item_id: int, quantity: str, discord_id: str, oldneal_id: str) -> Answer:
        if not (discord_id or oldneal_id) or (discord_id and oldneal_id):
            raise CoreError('Укажите только один ID получателя')
        amount = parse_number(quantity, MAX_ITEM_VALUE)
        recipient = await self.recipient_id(discord_id=discord_id, oldneal_id=oldneal_id)
        return await self.start_action('transfer', item_id, 'inventory', quantity=amount, recipient=recipient)

    async def start_action(self, action, item_id, source, *, quantity=None, recipient=None):
        await self.check_action(action)
        if quantity is None or recipient is None:
            return Answer(
                content=self.text.action(action, item_id),
                ephemeral=True,
                view=self.IKB.action(
                    action=action, item_id=item_id, source=source,
                    quantity=quantity, recipient=recipient,
                ),
            )
        request = ItemRequest(action, item_id, quantity, recipient, source)
        return await self.preview_action(request)

    async def preview_action(self, request, preview=None):
        preview = preview or await self.preview(request)
        if request.action != 'give' and preview.available < request.quantity:
            raise CoreError(f'Недостаточно предметов. В наличии {preview.available} шт.')
        return Answer(
            content=self.text.confirmation(request.action, request.quantity, preview.item, preview.recipient),
            view=self.IKB.confirm(actor_id=self.actor_id(), request=request, preview=preview),
            ephemeral=True,
        )
