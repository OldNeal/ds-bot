from discord import Embed

from app.ds.text.base import BaseText
from app.validate.core import AnswerAllPathInfo


class FeatureText(BaseText):
    @staticmethod
    def render(data: AnswerAllPathInfo) -> Embed:
        return Embed(title='Пути', description=f'Всего: {len(data.paths)}')
