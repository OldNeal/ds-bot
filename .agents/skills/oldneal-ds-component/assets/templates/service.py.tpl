from app.ds.buttons.feature import FeatureIKB
from app.ds.text.feature import FeatureText
from app.logic.feature import FeatureLogic
from app.service.main import BotService
from app.validate.ds import Answer


class FeatureService(BotService):
    logic_class: type[FeatureLogic] = FeatureLogic
    logic: FeatureLogic
    text: type[FeatureText] = FeatureText
    ikb_cls = FeatureIKB
    IKB: FeatureIKB

    async def show(self) -> Answer:
        data = await self.logic.load()
        return Answer(embed=self.text.render(data), view=self.IKB.show())
