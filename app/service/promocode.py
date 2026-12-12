from app.ds.text.promocode import PromoCodeText
from app.exception.promocode import PromoCodeInputError
from app.logic.promocode import PromoCodeLogic
from app.service.main import BotService
from app.validate.ds import Answer


class PromoCodeService(BotService):
    logic_class: type[PromoCodeLogic] = PromoCodeLogic
    logic: PromoCodeLogic
    text: type[PromoCodeText] = PromoCodeText

    async def activate(self, code: str) -> Answer:
        if not code or any(char.isspace() for char in code):
            raise PromoCodeInputError()
        data = await self.logic.activate(code)
        return Answer(content=self.text.activated(data), ephemeral=True)
