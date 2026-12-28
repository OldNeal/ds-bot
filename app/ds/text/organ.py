from datetime import datetime
from zoneinfo import ZoneInfo

from discord.utils import escape_markdown, escape_mentions

from app.ds.text.base import BaseText


def safe(value):
    return escape_mentions(escape_markdown(str(value)))


def person(user):
    if user is None:
        return '❌'
    if user.discord:
        return f'<@{user.discord.ds_id}>'
    return safe(user.name or f'#{user.user_id}')


EVENTS = {
    'organ_created': '🏛️ Организация создана', 'organ_deleted': '🗑️ Организация удалена',
    'member_joined': '🤝 Вступление', 'member_left': '🚪 Выход',
    'member_kicked': '⛔ Исключение', 'member_account_removed': '🗑️ Аккаунт удалён',
    'rank_changed': '🎖️ Изменение ранга', 'title_changed': '🏅 Изменение титула',
    'leadership_claimed': '👑 Захват власти', 'leadership_transferred': '👑 Передача власти',
    'settings_changed': '⚙️ Изменение настроек', 'settings_reset': '🔄 Сброс настроек',
}


class OrganText(BaseText):
    @classmethod
    def menu(cls):
        return cls.menu_title('🏛️ Организации')

    no_organ = '❌ Вы не состоите в организации.'
    changed = 'Организация изменилась. Откройте карточку заново.'
    announcement_changed = 'Организация изменилась. Откройте объявление заново'
    announcement_denied = 'Нет права отправлять объявления'
    announcement_invalid = 'Введите текст объявления длиной до 700 символов'
    restore_denied = 'Нет права восстанавливать летопись'
    confirmation = {
        'exit': '🚪 Выйти из организации?',
        'delete': '🗑️ Удалить организацию? Это действие нельзя отменить.',
        'kick': '🚪 Исключить участника из организации?',
        'give': '👑 Передать организацию участнику?',
        'restore': '📜 Восстановить летопись?',
    }
    results = {
        'create': '➕ Организация создана.', 'login': '✅ Вы вступили в организацию.',
        'delete': '🗑️ Организация удалена.', 'exit': '🚪 Вы вышли из организации.',
        'kick': '✅ Участник исключён.', 'give': '👑 Организация передана.',
        'titul_delete': '🎖️ Титул удалён.', 'titul_redact': '🎖️ Титул изменён.',
        'capture': '👑 Вы возглавили организацию.',
    }

    @classmethod
    def info(cls, data):
        organ = data.organ
        owner = organ.owner.purpose if organ.owner and organ.owner.purpose else (organ.owner.user if organ.owner else None)
        details = f'🏷️ ID: `{organ.id}`\n👑 Глава: {person(owner)}\n👥 Участников: {organ.member_counts}'
        return cls.panel(f'{organ.emodzi or "🏛️"} {organ.name}', details)

    @classmethod
    def member(cls, data):
        user = data.purpose or data.user
        lines = [f'👤 {person(user)}', f'🏷️ ID OldNeal: `{user.user_id}`']
        if data.member:
            lines += [f'🏛️ Организация: {safe(data.member.organ_name)}',
                      f'⚜️ Ранг: {safe(data.member.rank_name)} ({data.member.rank})']
            if data.member.titul:
                lines.append(f'🎖️ Титул: {safe(data.member.titul)}')
        else:
            lines.append('🏛️ Не состоит в организации.')
        return cls.panel('🪪 Участник', '\n'.join(lines))

    @classmethod
    def organs(cls, data, kind, value, page, max_page):
        title = {'search': '🔍 Поиск организаций', 'list': '📜 Все организации',
                 'applications': '📝 Выберите организацию для подачи заявки',
                 'top': '🏆 Топ по участникам', 'top_days': '🏆 Топ по возрасту'}[kind]
        lines = []
        if kind == 'search':
            lines.append(f'По запросу «{safe(value)}» найдено организаций: {data.count}')
        lines += [f'{safe(o.emodzi or "🏛️")} **{safe(o.name)}** · 👥 {o.member_counts}' for o in data.organs]
        if not data.organs:
            lines.append('Организаций не найдено.')
        embed = cls.panel(title, '\n'.join(lines))
        if max_page > 1:
            embed.set_footer(text=f'Страница {page + 1} из {max_page}')
        return embed

    @classmethod
    def members(cls, data, page, max_page):
        lines = []
        for member in data.members:
            user = member.purpose or member.user
            rank = f' · {safe(member.member.rank_name)}' if member.member else ''
            lines.append(f'👤 {person(user)}{rank}')
        embed = cls.panel(f'👥 Участники · {data.name}', '\n'.join(lines) or 'Участников нет.')
        if max_page > 1:
            embed.set_footer(text=f'Страница {page + 1} из {max_page}')
        return embed

    @classmethod
    def description(cls, data):
        return cls.panel('🪶 Описание', safe(data.description) if data.description else 'Описание отсутствует.')

    @classmethod
    def event(cls, item, detailed=False):
        label = EVENTS.get(item.event_type, '📌 Событие организации')
        result = f'**{label}** · {safe(item.occurred_at[:16].replace("T", " "))}'
        if item.actor:
            result += f'\nИсполнитель: {person(item.actor)}'
        if item.target:
            result += f'\nУчастник: {person(item.target)}'
        if detailed and item.details:
            result += '\n' + '\n'.join(f'{safe(k)}: {safe(v)}' for k, v in item.details.items())[:1800]
        return result

    warehouse_rights = {'view': 'Просмотр', 'deposit': 'Пополнение', 'withdraw': 'Выдача'}

    @staticmethod
    def item_label(item):
        return f'{item.emodzi or "📦"} {safe(item.name)} × {item.quantity} · ID {item.item_id}'

    @classmethod
    def warehouse(cls, warehouse, contents):
        lines = [f'🏷️ ID: `{warehouse.id}`']
        if warehouse.description:
            lines.append(safe(warehouse.description[:1500]))
        if contents is not None:
            lines.append('')
            lines.extend(cls.item_label(item) for item in contents.items)
            if not contents.items:
                lines.append('Склад пуст.')
        else:
            lines.append('🔒 Просмотр содержимого недоступен.')
        return cls.panel(f'📦 {safe(warehouse.name)}', '\n'.join(lines))

    @classmethod
    def transfer(cls, item_id, quantity, source, target):
        return cls.panel('📦 Перенос предметов', f'Предмет №{item_id} × {quantity}\n'
                         f'Откуда: {safe(source)}\nКуда: {safe(target)}')

    @classmethod
    def warehouse_settings(cls, warehouse, values):
        lines = [f'📦 {safe(warehouse.name)}']
        for key, label in cls.warehouse_rights.items():
            rank = values.get(key)
            lines.append(f'{label}: {"По настройкам организации" if rank is None else f"До ранга {rank}"}')
        return cls.panel('⚙️ Настройки склада', '\n'.join(lines))

    @classmethod
    def warehouse_access(cls, warehouse, user, values):
        access = {None: 'По настройкам склада', True: 'Разрешено', False: 'Запрещено'}
        lines = [f'📦 {safe(warehouse.name)}', f'👤 {safe(user.name or user.user_id)}']
        lines.extend(f'{label}: {access[values[key]]}' for key, label in cls.warehouse_rights.items())
        lines.append('\nНажмите на право, чтобы изменить его.')
        return cls.panel('👥 Права участника', '\n'.join(lines))

    @classmethod
    def recruitment_list(cls, kind, scope, entries):
        title = {
            ('invitation', 'incoming'): '📨 Входящие приглашения',
            ('invitation', 'outgoing'): '📤 Отправленные приглашения',
            ('invitation', 'organization'): '📨 Приглашения организации',
            ('application', 'outgoing'): '📝 Мои заявки',
            ('application', 'organization'): '📝 Заявки в организацию',
        }[kind, scope]
        return cls.panel(title, 'Выберите запись.' if entries else 'Записей пока нет.')

    @staticmethod
    def recruitment_user(entry, scope):
        if scope == 'incoming':
            return entry.inviter_user_id
        return entry.recipient_user_id if hasattr(entry, 'invitation_id') else entry.applicant_user_id

    @classmethod
    def recruitment_detail(cls, entry, scope):
        expires = datetime.fromisoformat(entry.expires_at).astimezone(ZoneInfo('Europe/Moscow'))
        return cls.panel('📨 Приглашение' if hasattr(entry, 'invitation_id') else '📝 Заявка',
                         f'🏛️ Организация: {safe(entry.organ_name)}\n👤 ID {cls.recruitment_user(entry, scope)}\n'
                         f'⏳ До {expires:%d.%m.%Y %H:%M} МСК')

    @classmethod
    def recruitment_confirmation(cls, action, kind):
        label = {'accept': '✅ Принять', 'decline': '❌ Отклонить', 'revoke': '🗑️ Отозвать'}[action]
        return f'{label} {"приглашение" if kind == "invitation" else "заявку"}?'

    @classmethod
    def quest(cls, data):
        quest = data.quest
        target = quest.target * quest.participants if quest.kind == 'team' else quest.target
        warehouse = f'№{data.warehouse_id}' if data.warehouse_id else 'будет создан при получении награды'
        body = (f'**{safe(quest.name)}**\n\n'
                f'📊 Прогресс: {data.progress} / {target}\n'
                f'✅ Выполнено за неделю: {data.completions}\n'
                f'🏅 Получено: {data.points} {safe(data.reward_item.name)}\n'
                f'🎁 Награда за выполнение: {quest.reward} {safe(data.reward_item.name)}\n'
                f'📦 Склад: {warehouse}\n'
                f'⏳ До {quest.week_end.strftime("%d.%m.%Y")} 00:00 МСК')
        return cls.panel('🎯 Квест недели', body)

    @classmethod
    def quest_ranking(cls, data):
        if data is None:
            return cls.panel('🏆 Рейтинг организаций', 'За эту неделю квеста нет.')
        lines = [f'{data.page.number * 10 + index}. **{safe(item.organ_name)}** — {item.points} · ✅ {item.completions}'
                 for index, item in enumerate(data.results, 1)]
        body = (f'**{safe(data.quest.name)}**\n'
                f'📅 С {data.quest.week_start:%d.%m.%Y} до {data.quest.week_end:%d.%m.%Y} 00:00 МСК\n\n')
        if lines:
            body += '🏅 Очки · ✅ Выполнено\n'
        embed = cls.panel('🏆 Рейтинг организаций', body + ('\n'.join(lines) or 'Результатов пока нет.'))
        if data.page.max > 1:
            embed.set_footer(text=f'Страница {data.page.number + 1} из {data.page.max}')
        return embed

    @classmethod
    def chronicle(cls, data):
        body = '\n\n'.join(cls.event(event) for event in data.events) or 'Записей пока нет.'
        embed = cls.panel('📜 Летопись', body)
        if data.page.max > 1:
            embed.set_footer(text=f'Страница {data.page.number + 1} из {data.page.max}')
        return embed

    @classmethod
    def chronicle_event(cls, data):
        return cls.panel('📜 Летопись', cls.event(data, True))

    @classmethod
    def announcement_preview(cls, value):
        return cls.panel('📣 Предпросмотр объявления', safe(value))

    @staticmethod
    def announcement_sent(count):
        return f'📣 Объявление поставлено в очередь для {count} участников.'

    @staticmethod
    def rank_result(action, rank):
        return f'{"🔼" if action == "uprank" else "🔽"} Новый ранг: {rank}.'

    @staticmethod
    def restored(count):
        return f'📜 Восстановлено записей: {count}.'
