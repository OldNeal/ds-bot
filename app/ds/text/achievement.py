from discord import Embed

from app.ds.text.base import BaseText
from app.validate.achievement import AchievementTemplate


RARITY = {'common': 'Обычное', 'uncommon': 'Необычное', 'rare': 'Редкое',
          'epic': 'Эпическое', 'legendary': 'Легендарное', 'mythical': 'Мифическое',
          'transcendent': 'Трансцендентное'}


class AchievementText(BaseText):
    unavailable = 'Это достижение больше недоступно.'
    showcase_changed = 'Витрина изменилась. Выберите действие ещё раз.'
    showcase_unavailable = 'Достижение недоступно для добавления.'

    @classmethod
    def collection(cls, page, count, show_all):
        title = '🏆 Все достижения' if show_all else '🏆 Полученные достижения'
        if not count:
            return title + ('\nДостижения пока недоступны.' if show_all else '\nУ вас пока нет полученных достижений.')
        return f'{title}\nСтраница {page + 1} из {count}' if count > 1 else title

    @classmethod
    def card(cls, series):
        entry = series.levels[0]
        name = cls.md(series.name).escape()
        if series.template:
            description = ('За каждый путь награду получает игрок, первым достигший на нём нулевой последовательности.'
                           if series.template == AchievementTemplate.PATH else
                           'За каждого Великого Древнего награду получает игрок, первым ставший им.')
            return Embed(title=f'{series.template.emoji} {name}'[:256], description=description,
                         color=cls.old_neal_color())
        title = f'{entry.emodzi or "🏅"} {name}'[:256]
        lines = []
        next_level = next((level for level in series.levels if level.earned_at is None), None)
        for number, level in enumerate(series.levels, 1):
            if level.earned_at is None and level is not next_level:
                continue
            rarity = RARITY.get(level.rarity.value, level.rarity.value)
            status = '✅ Получено' if level.earned_at else 'Не получено'
            heading = f'Уровень {number} · {rarity}' if len(series.levels) > 1 else rarity
            lines.append(f'\n**{heading} · {status}**\n{cls.md(level.description).escape()}')
            if not level.earned_at and level.threshold > 1:
                percent = series.progress_percent
                label = '<1%' if 0 < percent < 1 else f'{int(percent)}%'
                lines.append(f'📊 Прогресс: {level.current_value} / {level.threshold} ({label})')
            points = level.earned_points if level.earned_points is not None else level.points
            currency = level.points_item
            lines.append(f'🎁 Награда: {(currency.emodzi if currency else None) or "🏅"} '
                         f'{cls.md(currency.name if currency else "Очки достижений").escape()} × {points}')
            resources = ([level.resource_reward] if level.resource_reward else []) + level.additional_rewards
            for resource in resources:
                item = resource.item
                emoji = (item.emodzi if item else None) or '📦'
                lines.append(f'{emoji} {cls.md(item.name if item else resource.item_tag).escape()} × {resource.quantity}')
        if next_level is None and len(series.levels) > 1:
            lines.append('\nВсе уровни получены.')
        return Embed(title=title, description='\n'.join(lines).strip()[:4096],
                     color=cls.old_neal_color())

    @classmethod
    def showcase(cls, codes, earned, maximum, notice=None, selected=None):
        title = '🏆 Витрина достижений'
        if maximum is not None:
            title += f' ({len(codes)}/{maximum})'
        lines = []
        for number, code in enumerate(codes, 1):
            entry = earned.get(code)
            name = entry.name if entry else code
            marker = ' **← выбрано**' if code == selected else ''
            lines.append(f'{number}. {(entry.emodzi if entry else None) or "🏅"} {cls.md(name).escape()}{marker}')
        if not codes:
            lines.append('Витрина пуста. Выберите полученное достижение для добавления.')
        if notice:
            lines.insert(0, notice)
        return Embed(title=title, description='\n'.join(lines)[:4096], color=cls.old_neal_color())
