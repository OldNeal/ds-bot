from app.core.schemas import AnswerBeyonderSistemInfo, AnswerSettingsMetadata
from app.exception.base import CoreError
from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class HelpLogic(BaseLogic):
    async def beyonder_system(self):
        result = await self.client.beyonder_sistem_info()
        if not isinstance(result, AnswerBeyonderSistemInfo | self.schemas.BaseExceptionResponse):
            raise CoreError('Core не вернул данные о системе потусторонних')
        return result

    async def settings_metadata(self):
        result = await self.client.settings_metadata()
        if not isinstance(result, AnswerSettingsMetadata | self.schemas.BaseExceptionResponse):
            raise CoreError('Core не вернул справочник параметров')
        return result
