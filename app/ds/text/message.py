from app.ds.text.base import BaseText


class MessageText(BaseText):
    @classmethod
    def item_transfer(cls, payload: dict[str, str]):
        sender = cls.md(payload.get('sender_name') or f"#{int(payload['sender_id'])}").escape()
        name = cls.md(payload.get('item_name') or f"#{int(payload['item_id'])}").escape()
        emodzi = cls.md(payload.get('item_emodzi') or '📦').escape()
        quantity = int(payload['quantity'])
        remaining = int(payload['remaining'])
        return (
            f'🎁 {sender} передал вам {quantity} шт. предмета {emodzi} {name}. '
            f'В инвентаре: {remaining}'
        )

    @classmethod
    def organ(cls, action: str, payload: dict[str, str]):
        organ = cls.md(payload['organ_name']).escape()
        actor = cls.md(payload.get('actor_name') or f"#{payload['actor_id']}").escape()
        old = cls.md(payload.get('old_value') or 'не задан').escape()
        new = cls.md(payload.get('new_value') or 'не задан').escape()
        changes = {
            'rank': f'изменил ваш ранг: {old} → {new}',
            'titul': f'изменил ваш титул: {old} → {new}',
            'kick': 'исключил вас из организации',
            'give': 'передал вам владение организацией',
        }
        return f'🏛 Организация «{organ}»: {actor} {changes[action]}.'

    @classmethod
    def activity_points(cls, points: int, reason: str):
        return f'⚡ Получены очки активности: {points} ({cls.md(reason).escape()})'

    @classmethod
    def item(
        cls,
        action: str,
        item_id: int,
        quantity: int,
        remaining: int,
        item_name: str | None = None,
        item_emodzi: str | None = None,
    ):
        verb = 'Выдано' if action == 'give' else 'Изъято'
        name = cls.md(item_name).escape() if item_name else f'#{item_id}'
        item_label = f'{cls.md(item_emodzi).escape()} {name}' if item_emodzi else name
        return (
            f'📦 {verb} {quantity} шт. предмета {item_label}. '
            f'Осталось в инвентаре: {remaining}'
        )
