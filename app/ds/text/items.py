from discord import Embed

from app.core.schemas import AnswerUserBody, ItemInfo
from app.ds.text.base import BaseText

ACTIONS = {'transfer': 'Передать', 'give': 'Выдать', 'take': 'Изъять'}
RESULTS = {'transfer': 'Передано', 'give': 'Выдано', 'take': 'Изъято'}


class ItemText(BaseText):
    @classmethod
    def item_list(cls, items: list[ItemInfo], *, inventory: bool, transfer: bool) -> Embed:
        title = '🎒 Инвентарь' if inventory else '📦 Предметы'
        if transfer:
            title = '📤 Выберите предмет для передачи'
        lines = []
        for item in items:
            name = cls.md(item.name[:120]).escape()
            item_id = cls.md(str(item.item_id)).code()
            line = f'• {name} · ID {item_id}'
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
        item_name = cls.md(item.name[:150]).escape()
        recipient_name = cls.md((recipient.name or 'Аккаунт')[:100]).escape()
        return (
            f'**{ACTIONS[action]} {quantity} × {item_name}**\n'
            f'Аккаунт: {recipient_name} · OldNeal ID {recipient.user_id}'
        )

    @classmethod
    def changed(cls, action: str, quantity: int, item: ItemInfo) -> str:
        name = cls.md(item.name[:150]).escape()
        return f'{RESULTS[action]} {quantity} × {name}.'
