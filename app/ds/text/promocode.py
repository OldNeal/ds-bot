from app.core.schemas import AnswerPromoCodeActivation
from app.ds.text.base import BaseText


class PromoCodeText(BaseText):
    @classmethod
    def activated(cls, data: AnswerPromoCodeActivation) -> str:
        rewards = '\n'.join(
            f'{item.emodzi or "🎁"} {cls.md(item.name).escape()} × {item.quantity}'
            for item in data.items
        ) or 'Наград нет'
        return f'✅ Промокод активирован\n\n🎁 Полученные награды\n{rewards}'[:2000]
