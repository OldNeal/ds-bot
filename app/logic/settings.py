from app.logic.base import BaseLogic
from app.logic.utils import class_decor
from app.exception.base import CoreError


@class_decor
class SettingsLogic(BaseLogic):
    async def check_organization(self, target):
        data = await self.client.organ_info()
        if not isinstance(data, self.schemas.AnswerOrganInfo) or data.organ.id != target:
            raise CoreError('Организация изменилась. Откройте настройки заново.')

    async def load(self, scope, target):
        if scope == 'news_paper':
            return await self.client.news_paper_settings(id=target)
        return await self.client.organ_settings()

    async def save(self, scope, target, changes):
        if scope == 'news_paper':
            return await self.client.news_paper_settings_redact(
                self.schemas.QueryNewsPaperSetting(parametrs=changes), id=target)
        await self.check_organization(target)
        return await self.client.organ_settings_redact(self.schemas.QueryOrganSetting(parametrs=changes))

    async def reset(self, scope, target, tag=None, group=None):
        default = self.schemas.OrganSettingDefault(
            parametr=tag, group=group, is_all=tag is None and group is None)
        if scope == 'news_paper':
            return await self.client.news_paper_settings_default(
                self.schemas.QueryNewsPaperSettingDefault(to_default=default), id=target)
        await self.check_organization(target)
        return await self.client.organ_settings_default(self.schemas.QueryOrganSettingDefault(to_default=default))
