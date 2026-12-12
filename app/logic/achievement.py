from http import HTTPStatus

from app.core.schemas import (
    AchievementProgress, AnswerUserSetting, BaseExceptionResponse, HTTPValidationError, QueryUserSetting,
    ResponseAchievementCollectionAchievementsCollectionGet, ResponseAchievementInfoAchievementsCodeGet,
)
from app.exception.base import CoreError
from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class AchievementLogic(BaseLogic):
    async def collection(self) -> list[AchievementProgress]:
        result = await self.client.achievement_collection()
        if isinstance(result, BaseExceptionResponse):
            raise CoreError(result.message, status_code=result.status_code)
        if isinstance(result, HTTPValidationError):
            raise CoreError('Core отклонил запрос на просмотр достижений')
        if not isinstance(result, ResponseAchievementCollectionAchievementsCollectionGet):
            raise CoreError('Core не вернул коллекцию достижений')
        return result.root

    async def card_levels(self, code: str) -> list[AchievementProgress]:
        result = await self.client.achievement_info(code=code)
        if isinstance(result, BaseExceptionResponse):
            if result.status_code == HTTPStatus.NOT_FOUND:
                return []
            raise CoreError(result.message, status_code=result.status_code)
        if isinstance(result, HTTPValidationError):
            raise CoreError('Core отклонил запрос на просмотр достижения')
        if not isinstance(result, ResponseAchievementInfoAchievementsCodeGet):
            raise CoreError('Core не вернул достижение')
        return result.root

    async def showcase_setting(self):
        result = await self.client.user_settings()
        if isinstance(result, BaseExceptionResponse):
            raise CoreError(result.message, status_code=result.status_code)
        if not isinstance(result, AnswerUserSetting):
            raise CoreError('Core не вернул настройки витрины')
        parameter = next((p for group in result.settings.groups for p in group.parametrs
                          if p.tag == 'displayed_achievements' and p.is_redact and not p.is_hidden), None)
        if parameter is None or not isinstance(parameter.value, list):
            raise CoreError('Настройка витрины недоступна')
        return parameter

    async def save_showcase(self, codes: list[str]):
        result = await self.client.user_settings_redact(
            QueryUserSetting(parametrs={'displayed_achievements': codes}),
        )
        if isinstance(result, BaseExceptionResponse):
            raise CoreError(result.message, status_code=result.status_code)
        if not isinstance(result, AnswerUserSetting):
            raise CoreError('Core отклонил изменение витрины достижений')
        return result
