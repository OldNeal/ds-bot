from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class FeatureLogic(BaseLogic):
    async def load(self):
        return await self.client.get_paths()
