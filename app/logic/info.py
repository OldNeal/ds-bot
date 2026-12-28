from app.core.schemas import AnswerProfileInfo
from app.exception.base import CoreError
from app.exception.info import InfoUserNotFoundError
from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class InfoLogic(BaseLogic):
    async def invite(self, user_id: int):
        return await self.client.organ_invitation_create(purpose_user_id=user_id)

    async def info(self, ds_id: int | None = None) -> AnswerProfileInfo:
        user_id = self.user_id
        if ds_id is not None and ds_id != self.ds_id:
            user_id = await self.store.user.get_user_id_by_ds_id(ds_id)
        return await self.info_by_user_id(user_id)

    async def info_by_user_id(self, user_id: int | None) -> AnswerProfileInfo:
        if user_id is None:
            raise InfoUserNotFoundError()

        data = await self.client.get_info(headers={'user_id': str(user_id)})
        if isinstance(data, AnswerProfileInfo):
            return data
        if isinstance(data, self.schemas.BaseExceptionResponse):
            raise CoreError(data.message, status_code=data.status_code)
        raise CoreError('Core не вернул карточку игрока')
