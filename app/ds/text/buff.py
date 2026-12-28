from datetime import datetime

from discord import Embed

from app.ds.text.base import BaseText


class BuffText(BaseText):
    scopes = {'personal': 'Личный', 'organization': 'Организация', 'chat': 'Чат', 'global': 'Общий', 'system': 'Системный'}
    statuses = {
        'active': 'Активен', 'expired': 'Истёк', 'exhausted': 'Применения закончились', 'revoked': 'Отозван',
        'dormant': 'В резерве', 'conditional': 'Условие не выполнено',
    }

    @classmethod
    def collection(cls, result, history):
        title = '📜 История эффектов' if history else '✨ Активные эффекты'
        lines = [f'{"✨" if entry.kind == "buff" else "🔻"} **{cls.md(entry.name).escape()}** — {cls.md(entry.bonus).escape()}'
                 for entry in result.items]
        if not lines:
            lines = ['История пуста.' if history else 'У вас пока нет активных эффектов.']
        if result.pages > 1:
            lines.append(f'\nСтраница {result.page + 1} из {result.pages}')
        return Embed(title=title, description='\n'.join(lines)[:4096], color=cls.old_neal_color())

    @classmethod
    def card_pages(cls, entry):
        lines = [cls.md(entry.description).escape()]
        if entry.sources and entry.sources[0].scope != 'system':
            lines.append(f'📊 Общий эффект: {cls.md(entry.bonus).escape()}')
        if entry.condition:
            lines.append(f'🎯 Условие: {cls.md(entry.condition).escape()}')
        for source in entry.sources:
            scope = cls.scopes.get(source.scope, source.scope)
            if source.scope == 'system':
                status = cls.statuses.get(source.status, source.status)
                lines.append(f'\n⚙️ {cls.md(source.bonus).escape()} · {cls.md(status).escape()}')
                continue
            lines.append(f'\n📌 **{cls.md(scope).escape()} · {cls.md(source.source_description or source.source).escape()}**')
            lines.append(f'✨ Эффект: {cls.md(source.bonus).escape()} · {cls.md(cls.statuses.get(source.status, source.status)).escape()}')
            if source.expires_at:
                expiry = source.expires_at
                if isinstance(expiry, str):
                    expiry = datetime.fromisoformat(expiry.replace('Z', '+00:00'))
                lines.append(f'⏳ Осталось: <t:{int(expiry.timestamp())}:R>')
            elif source.remaining_uses is None:
                lines.append('♾ Бессрочно')
            else:
                lines.append('♾ Без ограничения по времени')
            if source.remaining_uses is not None:
                lines.append(f'🔢 Осталось применений: {source.remaining_uses}')
        # Prefer line breaks but preserve even unusually long values across pages.
        text = '\n'.join(lines)
        pages = []
        while len(text) > 4000:
            split = text.rfind('\n', 0, 4001)
            if split <= 0:
                split = 4000
            pages.append(text[:split])
            text = text[split:]
            if text.startswith('\n'):
                text = text[1:]
        pages.append(text)
        return pages

    @classmethod
    def card(cls, entry, pages, page):
        embed = Embed(title=f'{"✨" if entry.kind == "buff" else "🔻"} {entry.name}'[:256],
                      description=pages[page], color=cls.old_neal_color())
        if len(pages) > 1:
            embed.set_footer(text=f'Страница {page + 1} из {len(pages)}')
        return embed
