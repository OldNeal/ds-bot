from discord.utils import escape_markdown, escape_mentions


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


def info(data):
    organ = data.organ
    owner = organ.owner.purpose if organ.owner and organ.owner.purpose else (organ.owner.user if organ.owner else None)
    return (f'{safe(organ.emodzi or "🏛️")} **{safe(organ.name)}**\n'
            f'🏷 ID: {organ.id}\n👑 Глава: {person(owner)}\n👥 Участников: {organ.member_counts}')


def member(data):
    user = data.purpose or data.user
    result = f'🎎 {person(user)}\n🏷 ID: {user.user_id}'
    if data.member:
        result += f'\n🏛 Организация: {safe(data.member.organ_name)}\n⚜️ Ранг: {safe(data.member.rank_name)} ({data.member.rank})'
        if data.member.titul:
            result += f'\n🎖 Титул: {safe(data.member.titul)}'
    else:
        result += '\n🏛 В организации не состоит'
    return result


def event(item, detailed=False):
    label = EVENTS.get(item.event_type, '📌 Событие организации')
    result = f'**{label}** · {safe(item.occurred_at[:16].replace("T", " "))}'
    if item.actor:
        result += f'\nИсполнитель: {person(item.actor)}'
    if item.target:
        result += f'\nУчастник: {person(item.target)}'
    if detailed and item.details:
        result += '\n' + '\n'.join(f'{safe(k)}: {safe(v)}' for k, v in item.details.items())[:1800]
    return result
