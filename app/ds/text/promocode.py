from app.core.schemas import AnswerPromoCodeActivation
from app.ds.text.base import BaseText


class PromoCodeText(BaseText):
    @classmethod
    def activated(cls, data: AnswerPromoCodeActivation) -> str:
        rewards = [
            f'{item.emodzi or "🎁"} {cls.md(item.name).escape()} × {item.quantity}'
            for item in data.items
        ]
        for buff in data.promo_code.buffs:
            details = []
            if buff.duration_seconds is not None:
                details.append(f'⏳ {buff.duration_seconds} сек.')
            if buff.uses is not None:
                details.append(f'🔢 Применений: {buff.uses}')
            if not details:
                details.append('♾️ Постоянный эффект')
            suffix = f' · {" · ".join(details)}'
            rewards.append(f'✨ {cls.md(buff.name).escape()} — {cls.md(buff.bonus).escape()}{suffix}')
        reward_text = '\n'.join(rewards) or 'Наград нет'
        return f'✅ Промокод активирован\n\n🎁 Полученные награды\n{reward_text}'[:2000]
