from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class NewsPaperLogic(BaseLogic):
    async def search(self, name, page=0):
        return await self.client.news_paper_search(name, page=page)
    async def all(self, page=0):
        return await self.client.news_paper_all(page=page)
    async def list(self, page=0):
        return await self.client.news_paper_list(page=page)
    async def editors(self, page=0):
        return await self.client.news_paper_list_where_editor(page=page)
    async def for_subscribe(self, page=0):
        return await self.client.news_paper_for_subscribe(page=page)
    async def info(self, news_paper_id):
        return await self.client.news_paper_info(news_paper_id)
    async def info_description(self, news_paper_id):
        return await self.client.news_paper_info_description(news_paper_id)
    async def capture(self, news_paper_id):
        return await self.client.news_paper_capture(news_paper_id)
    async def readers(self, news_paper_id, page=0):
        return await self.client.news_paper_readers(news_paper_id, page=page)
    async def reader(self, news_paper_id, purpose_user_id):
        return await self.client.news_paper_reader(news_paper_id, purpose_user_id)
    async def create(self, name):
        return await self.client.news_paper_create(name)
    async def delete(self, news_paper_id):
        return await self.client.news_paper_delete(news_paper_id)
    async def subscribe(self, news_paper_id):
        return await self.client.news_paper_subscribe(news_paper_id)
    async def unsubscribe(self, news_paper_id):
        return await self.client.news_paper_unsubscribe(news_paper_id)
    async def notify(self, news_paper_id, page=0):
        return await self.client.news_paper_notify(news_paper_id, page=page)
    async def make_editor(self, news_paper_id, purpose_user_id):
        return await self.client.news_paper_make_editor(news_paper_id, purpose_user_id)
    async def fire_editor(self, news_paper_id, purpose_user_id):
        return await self.client.news_paper_fire_editor(news_paper_id, purpose_user_id)
    async def give(self, news_paper_id, purpose_user_id):
        return await self.client.news_paper_give(news_paper_id, purpose_user_id)
