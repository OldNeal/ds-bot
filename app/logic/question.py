from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class QuestionLogic(BaseLogic):
    async def random(self):
        return await self.client.question_random()

    async def submit(self, question_id, answer_id=None):
        if answer_id is None:
            return await self.client.question_answer_incorrect(question_id)
        return await self.client.question_answer(question_id, answer_id)

    async def statistics(self):
        return await self.client.question_user_statistics()

    async def limits(self):
        return await self.client.question_limit()

    async def mine(self, page):
        return await self.client.question_my(page=page, per_page=5)

    async def detail(self, question_id):
        return await self.client.question_statistics(question_id)
