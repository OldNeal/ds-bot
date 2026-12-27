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
