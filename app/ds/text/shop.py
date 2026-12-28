from discord import Embed

from app.core.schemas import ItemInfo
from app.ds.text.base import BaseText
from app.validate.shop import has_free_price


class ShopText(BaseText):
    offer_unavailable = '⚠️ Предложение изменилось или больше недоступно.'
    price_changed = '⚠️ Предложение изменилось. Проверьте цену ещё раз.'

    @classmethod
    def item(cls, item):
        item = ItemInfo.model_validate(item)
        return f'{item.emodzi or "📦"} {cls.md(item.name[:150]).escape()} × {item.quantity or 1}'

    @classmethod
    def catalog(cls, count, page, pages):
        description = f'Выберите товар. Страница {page + 1} из {pages}.' if count else 'Магазин пока пуст.'
        return Embed(title='🛒 Магазин', description=description, color=cls.old_neal_color())

    @classmethod
    def offer(cls, offer):
        item = offer.item
        lines = [item.description[:3000]] if item.description else []
        if has_free_price(offer):
            lines.append('🎁 Можно получить бесплатно.')
        if offer.availability.blocked_by:
            lines.append('⛔ Сейчас товар недоступен.')
        if 'organ_member' in offer.availability.blocked_by:
            lines.append('Для покупки вступите в организацию.')
        labels = {'stock': 'Остаток', 'per_user': 'На пользователя', 'day': 'За день',
                  'week': 'За неделю', 'month': 'За месяц', 'custom': 'За период'}
        for key, value in offer.availability.remaining.items():
            lines.append(f'{labels.get(key, str(key))}: {value}')
        return Embed(title=f'🛒 {item.name}'[:256], description='\n\n'.join(lines)[:4096] or None,
                     color=cls.old_neal_color())

    @classmethod
    def purchased(cls, result):
        if not result.paid:
            return f'🎁 Получено бесплатно: {cls.item(result.item)}'
        return f'✅ Куплено: {cls.item(result.item)}\nОплачено: {", ".join(cls.item(item) for item in result.paid)}'[:2000]
