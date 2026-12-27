from discord import Embed

from app.ds.text.base import BaseText


class PromoCodeAdminText(BaseText):
    cancelled = 'Создание промокода отменено.'
    account_missing = 'Не удалось определить аккаунт OldNeal.'
    account_changed = 'Аккаунт изменился. Повторите команду.'
    invalid_rewards = 'Ожидается объект с полями items и buffs.'
    invalid_values = 'Проверьте код, лимиты и награды.'
    invalid_items = 'Проверьте ID и количество предметов.'
    invalid_buffs = 'Проверьте параметры эффектов.'
    too_many_rewards = 'Слишком много наград для подтверждения.'
    invalid_start = 'Проверьте код без пробелов, положительные лимиты и интервал в секундах.'
    already_exists = 'Такой промокод уже существует.'
    invalid_quantity = 'Введите положительное количество.'
    unavailable_quantity = 'Такого количества предметов нет в инвентаре.'
    unavailable_buff = 'Эффект больше недоступен.'
    invalid_buff_input = 'Укажите величину от 1 до 1 000 000, срок в секундах и число применений. Для пропуска введите «-».'
    stale_menu = 'Это меню уже обновилось.'

    @classmethod
    def invalid_input(cls, error):
        return f'Некорректные данные промокода: {error}'

    @classmethod
    def listing(cls, data, page):
        entries = [
            f'🎟️ **{cls.md(p.code).escape()}** · активаций '
            f'{p.total_activation_count}/{p.total_activation_limit if p.total_activation_limit is not None else "∞"}'
            for p in data.items
        ]
        embed = Embed(
            title='🎟️ Промокоды',
            description=('\n'.join(entries) or 'Промокодов пока нет.')[:4096],
            color=cls.old_neal_color(),
        )
        embed.set_footer(text=f'Страница {page + 1}')
        return embed

    @classmethod
    def wizard(cls, draft, mode, buff_names=None):
        buff_names = buff_names or {}
        items = ', '.join(f'#{i.item_id} × {i.quantity}' for i in draft.items) or 'нет'
        buffs = ', '.join(
            str(cls.md(buff_names.get(b.definition, b.definition)).escape()) for b in draft.buffs
        ) or 'нет'
        prompt = {
            'items': 'Выберите предмет из инвентаря.',
            'buffs': 'Выберите эффект.',
            'summary': 'Добавьте награды и продолжите.',
        }[mode]
        description = (
            f'Код: {cls.md(draft.code).escape()}\nОбщий лимит: {draft.total_activation_limit}\n'
            f'Лимит на игрока: {draft.user_activation_limit}\nИнтервал: {draft.activation_cooldown_seconds} с\n'
            f'Предметы: {items}\nЭффекты: {buffs}'
        )
        return cls.menu_title('🎟️ Промокоды', prompt), Embed(
            title='🎟️ Создание промокода',
            description=description[:4096],
            color=cls.old_neal_color(),
        )

    @classmethod
    def confirmation(cls, data, buff_names=None):
        buff_names = buff_names or {}
        lines = [
            f'Код: {cls.md(data.code).escape()}',
            f'Общий лимит: {data.total_activation_limit}',
            f'Лимит на игрока: {data.user_activation_limit if data.user_activation_limit is not None else "без ограничений"}',
            f'Интервал: {data.activation_cooldown_seconds} с',
        ]
        lines.extend(f'Предмет #{item.item_id}: {item.quantity} шт.' for item in data.items)
        for buff in data.buffs:
            lines.append(
                f'Эффект {cls.md(buff_names.get(buff.definition, buff.definition)).escape()}: величина {buff.magnitude}, '
                f'срок {buff.duration_seconds if buff.duration_seconds is not None else "по умолчанию"}, '
                f'применения {buff.uses if buff.uses is not None else "по умолчанию"}'
            )
        return Embed(title='🎟️ Подтвердите создание промокода', description='\n'.join(lines), color=cls.old_neal_color())

    @classmethod
    def created(cls, code):
        return f'✅ Промокод {cls.md(code).escape()} создан.'
