import random

from app.ds.buttons.question import QuestionIKB
from app.ds.text.question import QuestionText
from app.logic.question import QuestionLogic
from app.service.main import BotService
from app.validate.ds import Answer


class QuestionService(BotService):
    logic_class = QuestionLogic
    logic: QuestionLogic
    ikb_cls = QuestionIKB
    IKB: QuestionIKB
    text = QuestionText

    def menu(self) -> Answer:
        return Answer(content=self.text.menu(), view=self.IKB.screen('menu'), ephemeral=True)

    async def start(self) -> Answer:
        rating = (await self.logic.statistics()).rating
        question = (await self.logic.random()).question
        answers = list(question.answers)
        random.shuffle(answers)
        return Answer(
            embed=self.text.quiz(question, answers, rating),
            view=self.IKB.screen('quiz', question=question, answers=answers),
            ephemeral=True,
        )

    async def finish(self, question_id, answer_id=None, reason=None) -> Answer:
        data = await self.logic.submit(question_id, answer_id)
        return Answer(embed=self.text.result(data, reason), view=self.IKB.screen('result'), ephemeral=True)

    async def statistics(self) -> Answer:
        data = await self.logic.statistics()
        return Answer(embed=self.text.player_stats(data), view=self.IKB.screen('back'), ephemeral=True)

    async def limits(self) -> Answer:
        data = await self.logic.limits()
        return Answer(embed=self.text.limits(data), view=self.IKB.screen('back'), ephemeral=True)

    async def mine(self, page=0) -> Answer:
        data = await self.logic.mine(page)
        return Answer(
            embed=self.text.mine(data),
            view=self.IKB.screen('mine', questions=data.questions, page=page, pages=data.page.max if data.page else 1),
            ephemeral=True,
        )

    async def detail(self, question, page) -> Answer:
        data = await self.logic.detail(question.question_id)
        return Answer(embed=self.text.detail(question, data), view=self.IKB.screen('detail', page=page), ephemeral=True)
