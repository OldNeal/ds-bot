import json

from app.ds.text.base import BaseText


class MessageText(BaseText):
    BATCH_HEADER = '📬 Уведомления'

    @classmethod
    def madness(cls, action: str, payload: dict[str, str]) -> str:
        labels = {
            'warning': '⚠️ Безумие достигло 80% порога.',
            'threshold': '🚨 Достигнут порог безумия.',
            'protection_end': '🛡 Защита от безумия закончилась.',
            'loss': '☠️ Вы потеряли контроль из-за безумия.',
        }
        text = f"{labels[action]}\nБезумие: {int(payload['points'])} / {int(payload['threshold'])}."
        if payload.get('stage'):
            text += f"\nСтадия: {cls.md(payload['stage']).escape()}"
        try:
            effects = json.loads(payload.get('effects') or '[]')
        except (ValueError, TypeError):
            effects = []
        if isinstance(effects, list):
            text += ''.join(f'\n• {cls.md(effect).escape()}' for effect in effects if isinstance(effect, str))
        if action == 'loss':
            text += '\n' + cls.md(payload['result']).escape()
        return text

    @classmethod
    def achievement(cls, payload: dict[str, str]) -> str:
        emodzi = cls.md(payload['emodzi']).escape()
        name = cls.md(payload['name']).escape()
        rewards = cls.md(payload['rewards']).escape()
        text = f'🏆 Получено достижение: {emodzi} {name}'
        return f'{text}\n\nНаграды:\n{rewards}' if rewards else text

    @classmethod
    def limit_exhausted(cls, payload: dict[str, str]) -> str:
        label = {
            'activity_points': 'очков активности за сообщения и голосовую активность',
            'questions': 'вопросов',
        }[payload['limit_kind']]
        return f'⏳ Лимиты закончились\n\nДневной лимит {label} исчерпан ({int(payload["limit"])}).'

    @classmethod
    def item_letter(cls, payload: dict[str, str]) -> str:
        sender = cls.md(payload.get('sender_name') or f"#{payload['sender_id']}").escape()
        text = cls.md(payload['text']).escape()
        return f'✉️ Письмо от {sender}\n\n{text}'

    @staticmethod
    def chunks(text: str):
        while len(text) > 2000:
            end = 2000
            # Keep a Markdown escape together with the escaped character.
            while end > 0 and text[end - 1] == '\\':
                end -= 1
            if (2000 - end) % 2 == 0:
                end = 2000
            else:
                end = 1999
            yield text[:end]
            text = text[end:]
        if text:
            yield text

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
        if action == 'announcement':
            text = cls.md(payload['text']).escape()
            return f'📣 Оповещение организации «{organ}» от {actor}\n\n{text}'
        old = cls.md(payload.get('old_value') or 'не задан').escape()
        new = cls.md(payload.get('new_value') or 'не задан').escape()
        changes = {
            'rank': f'изменил ваш ранг: {old} → {new}',
            'titul': f'изменил ваш титул: {old} → {new}',
            'kick': 'исключил вас из организации',
            'give': 'передал вам владение организацией',
            'invite': 'приглашает вас вступить в организацию',
            'application_created': 'подал заявку на вступление',
            'application_accepted': 'одобрил вашу заявку на вступление',
            'application_declined': 'отклонил вашу заявку на вступление',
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
