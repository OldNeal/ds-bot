from discord import Embed

from app.ds.text.base import BaseText
from app.ds.text.buff import BuffText


class BuffAdminText(BaseText):
    scopes = BuffText.scopes | {'server': 'Сервер'}
    statuses = BuffText.statuses
    cancelled = 'Действие отменено.'
    account_missing = 'Не удалось определить аккаунт OldNeal.'
    account_changed = 'Аккаунт изменился. Повторите команду.'
    invalid_grant = 'Проверьте область, получателя и положительные значения параметров.'

    @classmethod
    def catalog(cls, entries):
        lines = [
            f'✨ **{cls.md(entry.name).escape()}** · код `{entry.definition.replace("`", "ˋ")}`\n'
            f'{cls.md(entry.description).escape()}'
            for entry in entries
        ]
        return Embed(
            title='✨ Каталог эффектов',
            description=('\n\n'.join(lines) or 'В каталоге пока нет эффектов.')[:4096],
            color=cls.old_neal_color(),
        )

    @classmethod
    def grants(cls, data):
        lines = []
        for entry in data.items:
            scope = cls.scopes.get(entry.scope, 'Неизвестная область')
            status = cls.statuses.get(entry.status, 'Неизвестный статус')
            target = str(entry.target_id) if entry.target_id is not None else 'все игроки'
            lines.append(
                f'**Выдача #{entry.id}** · {cls.md(scope).escape()} · {target}\n'
                f'Код эффекта: `{entry.definition.replace("`", "ˋ")}` · {cls.md(status).escape()}'
            )
        embed = Embed(
            title='📋 Выдачи эффектов',
            description=('\n\n'.join(lines) or 'Выдач пока нет.')[:4096],
            color=cls.old_neal_color(),
        )
        embed.set_footer(text=f'Страница {data.page + 1} из {max(1, data.pages)}')
        return embed

    @classmethod
    def player(cls, user_id, data):
        embed = BuffText.collection(data, history=False)
        embed.title = f'✨ Эффекты игрока #{user_id}'
        return embed

    @classmethod
    def grant_confirmation(cls, data):
        scope = cls.scopes.get(data.scope, 'Неизвестная область')
        target = data.target_id if data.target_id is not None else 'все игроки'
        default = 'по умолчанию'
        lines = [
            f'Код эффекта: `{data.definition.replace("`", "ˋ")}`',
            f'Область: {scope}',
            f'Получатель: {target}',
            f'Величина: {data.magnitude if data.magnitude is not None else default}',
            f'Срок: {str(data.duration_seconds) + " с" if data.duration_seconds is not None else default}',
            f'Применения: {data.uses if data.uses is not None else default}',
        ]
        return Embed(title='✨ Подтвердите выдачу эффекта', description='\n'.join(lines), color=cls.old_neal_color())

    @classmethod
    def revoke_confirmation(cls, grant_id):
        return Embed(title='❌ Снять эффект', description=f'Снять выдачу #{grant_id}?', color=cls.old_neal_color())

    @classmethod
    def result(cls, result):
        status = cls.statuses.get(result.status, 'Неизвестный статус')
        return f'✅ Выдача #{result.id}: {status}.'
