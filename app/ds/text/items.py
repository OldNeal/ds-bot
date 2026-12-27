from discord import Embed

from app.core.schemas import AnswerUserBody, ItemInfo
from app.ds.text.base import BaseText

ACTIONS = {'transfer': 'Передать', 'give': 'Выдать', 'take': 'Изъять'}
RESULTS = {'transfer': 'Передано', 'give': 'Выдано', 'take': 'Изъято'}


class ItemText(BaseText):
    @classmethod
    def action_description(cls, action):
        lines = [cls.md(action.description or '').escape()]
        if action.price is not None:
            unit = 'за каждое введённое очко' if action.min_points is not None else 'за применение'
            lines.append(f'Стоимость: {action.price} очков активности {unit}.')
        if not action.available:
            reason = cls.md(action.reason or 'причина не указана').escape()
            lines.append(f'⛔ Недоступно: {reason}')
        return '\n'.join(filter(None, lines))

    @classmethod
    def action_catalog(cls, entries, notice):
        lines = [notice, cls.menu_title('✨ Действия', 'Выберите действие или откройте предметы.')]
        for action in entries:
            lines.append(f'**{cls.md(action.name).escape()}**\n{cls.action_description(action)}')
        return '\n\n'.join(filter(None, lines))[:2000]

    @classmethod
    def confirm_action(cls, action):
        if action.min_points is None:
            prompt = 'Подтвердите выполнение действия.'
        elif action.min_points == 0:
            prompt = 'Укажите расход очков активности. Введите 0, чтобы посмотреть прогресс.'
        else:
            prompt = 'Укажите, сколько очков безумия снять.'
        return cls.panel(f'✨ {action.name}', f'{cls.action_description(action)}\n\n{prompt}')

    @staticmethod
    def action_result(result):
        if hasattr(result, 'removed'):
            return (f'🧘 Снято очков безумия: {result.removed}. Потрачено очков активности: {result.spent}.\n'
                    f'Осталось очков безумия: {result.madness.points}. Очков активности: {result.activity_points}.')
        if hasattr(result, 'buff'):
            return (f'✅ Способность применена. Эффект: {result.buff.definition}.\n'
                    f'Потрачено очков активности: {result.spent}. Осталось: {result.activity_points}.')
        from app.ds.text.beyonder import BeyonderText
        return BeyonderText.study(result)

    @staticmethod
    def use_selection(has_items: bool) -> str:
        return 'Выберите предмет для использования.' if has_items else 'На этой странице нет предметов для использования.'

    @classmethod
    def use_actions(cls, name: str) -> str:
        return f'Выберите действие для предмета {cls.md(name[:150]).escape()}.'

    @classmethod
    def use_step(cls, draft, maximum=1) -> str:
        if maximum > 1:
            return f'Укажите количество предметов для применения (от 1 до {maximum}).'
        argument = draft.next_argument
        if argument:
            key, parameter = argument
            prompt = parameter.prompt or f'Укажите «{parameter.name or key}».'
            content = f'**{cls.md(draft.metadata.button_text).escape()}**\n{cls.md(prompt).escape()}'
        else:
            values = '\n'.join(f'• {cls.md(key).escape()}: {cls.md(str(value)[:500]).escape()}'
                               for key, value in draft.values.items())
            content = f'Подтвердите действие **{cls.md(draft.metadata.button_text).escape()}**.'
            if values:
                content += '\n' + values
        return (f'Количество: {draft.quantity}\n' + content)[:2000]

    @classmethod
    def used(cls, action: str, item_name: str, quantity: int = 1) -> str:
        return f'✅ Выполнено действие «{cls.md(action).escape()}» для {cls.md(item_name).escape()} × {quantity}.'

    @classmethod
    def item_list(cls, items: list[ItemInfo], *, inventory: bool, transfer: bool) -> Embed:
        title = '🎒 Инвентарь' if inventory else '📦 Предметы'
        if transfer:
            title = '📤 Выберите предмет для передачи'
        lines = []
        for item in items:
            name = cls.md(item.name[:120]).escape()
            item_id = cls.md(str(item.item_id)).code()
            line = f'{item.emodzi or "📦"} {name} · ID {item_id}'
            if item.quantity is not None:
                line += f' · {item.quantity} шт.'
            lines.append(line)
        return Embed(
            title=title,
            description=cls.md.joined(lines) or 'Предметов нет',
            color=cls.old_neal_color(),
        )

    @classmethod
    def card(cls, item: ItemInfo, *, inventory: bool) -> Embed:
        icon = item.emodzi or '📦'
        embed = Embed(
            title=f'{icon} {item.name}'[:256],
            description=item.description[:4096] if item.description else None,
            color=cls.old_neal_color(),
        )
        embed.add_field(name='🏷 ID', value=cls.md(str(item.item_id)).code())
        embed.add_field(name='🔖 Тег', value=cls.md(item.tag[:1024]).escape()[:1024] or '—')
        if inventory:
            embed.add_field(name='🎒 В наличии', value=f'{item.quantity or 0} шт.')
        return embed

    @staticmethod
    def action(action: str, item_id: int) -> str:
        return f'**{ACTIONS[action]} предмет #{item_id}**\nВыберите получателя и укажите количество.'

    @classmethod
    def confirmation(cls, action: str, quantity: int, item: ItemInfo, recipient: AnswerUserBody) -> str:
        item_name = f'{item.emodzi or "📦"} {cls.md(item.name[:150]).escape()}'
        recipient_name = cls.md((recipient.name or 'Аккаунт')[:100]).escape()
        return (
            f'**{ACTIONS[action]} {quantity} × {item_name}**\n'
            f'Аккаунт: {recipient_name} · OldNeal ID {recipient.user_id}'
        )

    @classmethod
    def changed(cls, action: str, quantity: int, item: ItemInfo) -> str:
        name = cls.md(item.name[:150]).escape()
        return f'{RESULTS[action]} {quantity} × {item.emodzi or "📦"} {name}.'
