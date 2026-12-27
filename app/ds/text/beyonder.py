from datetime import datetime, timedelta, timezone
from math import ceil

from discord import Embed

from app.core.schemas import (
    AdvancementHistory,
    AnswerBeyonderInfo,
    AnswerBeyonderList,
    AnswerRedactSeq,
    AnswerStudyMethodAction,
    AnswerTimeInfo,
    AnswerTimeRedact,
    AnswerTimeReplace,
    AnswerUserBody,
    Sequence,
)
from app.ds.text.base import BaseText

MOSCOW = timezone(timedelta(hours=3))
ADVANCEMENT_LABELS = {
    'add': '🧪 Приём зелья',
    'up': '🚀 Продвижение',
    'down': '⬇️ Понижение последовательности',
    'kill': '☠️ Потеря контроля',
}


class BeyonderText(BaseText):
    @classmethod
    def meditation(cls, price, maximum):
        return cls.panel('🧘 Медитация', (
            f'Сколько очков безумия снять? За каждое нужно **{price}** очков активности.\n'
            f'Введите число от 1 до {maximum} или выберите «Снять максимум».'
        ))

    @classmethod
    def meditation_confirm(cls, points, cost):
        return cls.panel('🧘 Медитация', f'Снять **{points}** очков безумия за **{cost}** очков активности?')

    @classmethod
    def promotion_paths(cls, count, query):
        if not count:
            return cls.panel('⚗️ Выбор пути', 'Пути не найдены. Нажмите «Поиск» и измените запрос.')
        description = f'Найдено путей: **{count}**.' if query else 'Выберите группу и путь для продвижения.'
        return cls.panel('⚗️ Выбор пути', description)

    @staticmethod
    def user_name(user: AnswerUserBody) -> str:
        discord = user.discord
        telegram = user.telegram
        return (
            user.name
            or (discord.global_name or discord.username if discord else None)
            or (telegram.fullname or telegram.username if telegram else None)
            or f'Игрок {user.user_id}'
        )[:150]

    @classmethod
    def sequence(cls, sequence: Sequence | None) -> str:
        if sequence is None:
            return 'Обычный смертный'
        number = f'{sequence.number} — ' if sequence.number >= 0 else ''
        return cls.md(f'{sequence.path} · {number}{sequence.seq}').escape()

    @staticmethod
    def duration(seconds: float) -> str:
        remaining = max(0, ceil(seconds))
        parts = []
        for unit, label in ((86400, 'дн.'), (3600, 'ч.'), (60, 'мин.'), (1, 'сек.')):
            value, remaining = divmod(remaining, unit)
            if value:
                parts.append(f'{value} {label}')
        return ' '.join(parts) or '0 сек.'

    @staticmethod
    def date(value: str | None) -> str:
        if value is None:
            return '—'
        date = datetime.fromisoformat(value)
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
        return date.astimezone(MOSCOW).strftime('%d.%m.%Y %H:%M МСК')

    @classmethod
    def card(cls, data: AnswerBeyonderInfo, own_card: bool = False) -> Embed:
        user = data.purpose or data.user
        oldneal_id = cls.md(str(user.user_id)).code()
        if user.discord:
            discord_id = cls.md(str(user.discord.ds_id)).code()
            username = cls.md(user.discord.username or '❌').escape()
            lines = [f'🏷 ID: {discord_id} ({oldneal_id})', f'🔗 Юз: {username}']
        else:
            lines = [f'🏷 ID OldNeal: {oldneal_id}']

        beyonder = data.beyonder
        if beyonder is None or beyonder.seq is None:
            lines.append('🔮 Обычный смертный')
        else:
            seq_name = cls.md(beyonder.seq_name or '—').escape()
            if beyonder.seq > 0:
                path = cls.md(beyonder.path_name or '—').escape()
                lines.extend([f'🔮 Путь: {path}', f'🧪 Последовательность: {beyonder.seq} — {seq_name}'])
            elif beyonder.seq == 0:
                lines.append(f'🎗 {seq_name}')
            else:
                lines.append(f'🏵 {seq_name}')
            if data.points and beyonder.seq >= 0:
                progress = data.points.study_method_action
                if 0 < progress < 1:
                    lines.append(f'📚 Очков изучения: {data.points.study_points.new}')
                    lines.append(f'📖 Метод действия изучен на {progress:.2%}')
                elif progress == 0:
                    lines.append('📖 Метод действия не изучен')
                else:
                    lines.append('📖 Метод действия изучен полностью')
        state = data.madness if own_card else None
        if state:
            threshold = state.threshold if state.threshold is not None else '—'
            lines.append(f'🧠 Безумие: {state.points} / {threshold}')
            lines.extend(cls.madness_details(state))
            if state.threshold is not None and state.points >= state.threshold and state.protected_until:
                end = datetime.fromisoformat(state.protected_until)
                if end.tzinfo is None:
                    end = end.replace(tzinfo=timezone.utc)
                if end > datetime.now(timezone.utc):
                    lines.append(f'🛡 Защита до: {cls.date(state.protected_until)}')
        return Embed(title=cls.user_name(user), description=cls.md.joined(lines), color=cls.old_neal_color())

    @classmethod
    def madness_details(cls, state):
        lines = [f'Стадия: {cls.md(state.stage).escape()}'] if state.stage else []
        lines.extend(f'• {cls.md(effect).escape()}' for effect in state.effects)
        return lines

    @classmethod
    def history(cls, data: AdvancementHistory) -> Embed:
        embed = Embed(title='📜 История продвижения', color=cls.old_neal_color())
        for entry in data.entries:
            label = ADVANCEMENT_LABELS.get(entry.operation, 'Запись')
            lines = []
            if entry.old or entry.new:
                lines.append(f'> {cls.sequence(entry.old)} → {cls.sequence(entry.new)}')
            if entry.note:
                lines.append(cls.md(entry.note[:450]).escape())
            embed.add_field(
                name=f'{cls.date(entry.occurred_at)} · {label}',
                value=cls.md.joined(lines)[:1000] or '—', inline=False,
            )
        if not data.entries:
            embed.description = 'Записей пока нет.'
        return embed

    @classmethod
    def time_info(cls, data: AnswerTimeInfo) -> Embed:
        lines = [f'📅 Последнее продвижение: {cls.date(data.last_upseq)}']
        if (data.total_seconds or 0) > 0:
            lines.append(f'⚡ Следующее продвижение: {cls.date(data.next_upseq)}')
            lines.append(f'⏳ Осталось {cls.duration(data.total_seconds)}')
        elif data.is_upseq:
            lines.append('🚀 Может продвинуться')
        else:
            lines.append('⚗️ Переварил зелье')
        return Embed(
            title=cls.user_name(data.purpose or data.user),
            description=cls.md.joined(lines), color=cls.old_neal_color(),
        )

    @classmethod
    def time_changed(cls, data: AnswerTimeReplace | AnswerTimeRedact) -> Embed:
        lines = [
            f'📅 Старая дата: {cls.date(data.old_time)}',
            f'⚡ Новая дата: {cls.date(data.new_time)}',
        ]
        if isinstance(data, AnswerTimeRedact):
            operation = '➕ Добавлено' if data.operator == '+' else '➖ Убрано'
            lines.append(f'{operation} {cls.duration(data.seconds)}')
        return Embed(
            title=cls.user_name(data.purpose or data.user),
            description=cls.md.joined(lines),
            color=cls.old_neal_color(),
        )
    @classmethod
    def study(cls, data: AnswerStudyMethodAction) -> str:
        progress = data.points.study_method_action
        if progress == 0:
            text = '📖 Метод действия не изучен'
        elif progress < 1:
            text = f'📖 Метод действия изучен на {progress:.2%}'
        else:
            text = '📖 Метод действия изучен полностью'
        if data.time.seconds > 0:
            text += f'. ⏳ Время продвижения сокращено на {cls.duration(data.time.seconds)}'
        return text

    @classmethod
    def progression(cls, data: AnswerRedactSeq, title: str) -> Embed:
        return Embed(title=title, description=cls.sequence(data.new), color=cls.old_neal_color())

    @classmethod
    def upseq_confirmation(cls, data: AnswerTimeInfo, path_name: str, preview) -> Embed:
        name = cls.user_name(data.purpose or data.user)
        return Embed(
            title='🚀 Подтвердите продвижение',
            description=cls.md(f'{name} · {path_name}').escape() + '\n\n' + cls.promotion_changes(preview),
            color=cls.old_neal_color(),
        )

    @classmethod
    def kill_confirmation(cls, data: AnswerBeyonderInfo, own_card: bool) -> Embed:
        question = 'Хотите потерять контроль?'
        if not own_card:
            name = cls.md(cls.user_name(data.purpose or data.user)).escape()
            question = f'Хотите, чтобы потусторонний {name} потерял контроль?'
        return Embed(
            title='☠️ Потеря контроля',
            description=question,
            color=cls.old_neal_color(),
        )

    @classmethod
    def path_list(cls, data: AnswerBeyonderList) -> Embed:
        ga_name = cls.md(cls.user_name(data.ga.purpose or data.ga.user)).escape() if data.ga else '❌'
        embed = Embed(
            title=f'📊 Статистика пути «{data.path.emodzi or "🎗️"} {data.path.name}»',
            description=f'🏵 ВД: {ga_name}\n🧪 Потусторонних: {data.count}',
            color=cls.old_neal_color(),
        )
        return embed

    @staticmethod
    def promotion_changes(preview):
        changes = [
            ('⚗️ Последовательность', preview.old_seq, preview.new_seq),
            ('🌀 Безумие', preview.points_before, preview.points_after),
            ('📈 Ежедневный рост', preview.growth_before, preview.growth_after),
            ('📉 Успокоение', preview.calming_before, preview.calming_after),
            ('🚨 Порог безумия', preview.threshold_before, preview.threshold_after),
        ]
        lines = [f'{label} · {before} → {after}' for label, before, after in changes if before != after]
        if preview.path_changed:
            lines.append('Смена пути добавляет безумие и повышает ежедневный рост.')
        return '\n'.join([*lines, '🛡 Защита от потери контроля на 24 часа.'])
