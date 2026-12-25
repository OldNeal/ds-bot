from app.core.schemas import BaseExceptionResponse, BuffPage, HTTPValidationError
from app.exception.base import CoreError
from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class BuffLogic(BaseLogic):
    async def collection(self, page: int = 0, history: bool = False, guild=None) -> BuffPage:
        server_id = await self.store.user.get_server_id_by_ds_id(self.guild_id) if self.guild_id else None
        if server_id is None and guild is not None and not guild.unavailable:
            registration = await self.core_client.discord_server_update(
                self.schemas.QueryDiscordServerUpdate(
                    discord=self.schemas.DiscordServerBody(ds_id=guild.id, name=guild.name),
                ), headers=self.request_headers(self.request_id),
            )
            if isinstance(registration, BaseExceptionResponse):
                raise CoreError(registration.message, status_code=registration.status_code)
            if not isinstance(registration, self.schemas.AnswerDiscordServerBody):
                raise CoreError('Core не вернул данные сервера Discord')
            server_id = registration.server_id
        headers = {'server_id': str(server_id)} if server_id is not None else {}
        result = await self.client.buff_list(history=history, page=page, per_page=5, headers=headers)
        if isinstance(result, BaseExceptionResponse):
            raise CoreError(result.message, status_code=result.status_code)
        if isinstance(result, HTTPValidationError):
            raise CoreError('Core отклонил запрос эффектов')
        if not isinstance(result, BuffPage):
            raise CoreError('Core не вернул список эффектов')
        return result
