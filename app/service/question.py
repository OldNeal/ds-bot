import random

from discord import Embed

from app.ds.buttons.question import QuestionIKB
from app.ds.text.question import QuestionText
from app.logic.question import QuestionLogic
from app.service.main import BotService
from app.validate.ds import Answer


class QuestionService(BotService):
    logic_class = QuestionLogic
    ikb_cls = QuestionIKB
    text = QuestionText

    def menu(self):
        return Answer(content='**📯 Викторина**\nОтвечайте на вопросы и получайте очки активности.',
                      view=self.IKB.screen('menu'), ephemeral=True)

    async def start(self):
        rating = (await self.logic.statistics()).rating
        question = (await self.logic.random()).question
        answers = list(question.answers)
        random.shuffle(answers)
        return Answer(embed=self.text.quiz(question, answers, rating),
                      view=self.IKB.screen('quiz', question=question, answers=answers), ephemeral=True)

    async def finish(self, question_id, answer_id=None, reason=None):
        data = await self.logic.submit(question_id, answer_id)
        return Answer(embed=self.text.result(data, reason), view=self.IKB.screen('result'), ephemeral=True)

    async def statistics(self):
        data = await self.logic.statistics()
        return Answer(content='**📊 Статистика ваших ответов**\n' + self.text.statistics(data.statistics)
                      + self.text.rating('Ваш рейтинг', data.rating), view=self.IKB.screen('back'), ephemeral=True)

    async def limits(self):
        data = await self.logic.limits()
        return Answer(content=f'**⚡ Лимиты ответов**\nИспользовано · {data.used} / {data.limit}\n'
                      f'Осталось · {data.remaining}\nЛимиты сбрасываются каждый день.',
                      view=self.IKB.screen('back'), ephemeral=True)

    async def mine(self, page=0):
        data = await self.logic.mine(page)
        lines = [f'**{i}.** {q.body[:300]}' for i, q in enumerate(data.questions, 1)]
        return Answer(embed=Embed(title=f'📝 Мои вопросы · {data.count}',
                                  description='\n'.join(lines) or 'У вас пока нет вопросов.'),
                      view=self.IKB.screen('mine', questions=data.questions, page=page,
                                           pages=data.page.max if data.page else 1), ephemeral=True)

    async def detail(self, question, page):
        data = await self.logic.detail(question.question_id)
        lines = [self.text.statistics(data.statistics)]
        lines.extend(f'{"✅" if a.is_correct else "▫️"} {a.body} · {a.count}' for a in data.answers)
        return Answer(embed=Embed(title=question.body[:256], description='\n'.join(lines)[:4096]),
                      view=self.IKB.screen('detail', page=page), ephemeral=True)
