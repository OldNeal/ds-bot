from app.service.main import BotService
from app.logic.news_paper import NewsPaperLogic
from app.ds.text.news_paper import NewsPaperText
from app.ds.buttons.news_paper import NewsPaperIKB
from app.validate.ds import Answer


class NewsPaperService(BotService):
    logic_class = NewsPaperLogic
    text = NewsPaperText
    ikb_cls = NewsPaperIKB

    def screen(self, content=None, *, embed=None, **kwargs):
        return Answer(content=content, embed=embed, view=self.IKB.screen(**kwargs), ephemeral=True)

    async def menu(self):
        return self.screen(self.text.menu(), screen='menu')

    async def listing(self, mode, page=0, value=None):
        data = await (self.logic.search(value, page) if mode == 'search' else getattr(self.logic, mode)(page))
        page_obj = data.page
        page = page_obj.number if page_obj else 0
        max_page = page_obj.max if page_obj else 0
        return self.screen(embed=self.text.listing(mode, value, data, page, max_page),
                           screen='list', mode=mode, value=value, items=data.news_papers,
                           page=page, max_page=max_page)

    async def search(self, value, page=0):
        return await self.listing('search', page, value)

    async def all(self, page=0):
        return await self.listing('all', page)

    async def list(self, page=0):
        return await self.listing('list', page)

    async def editors(self, page=0):
        return await self.listing('editors', page)

    async def for_subscribe(self, page=0):
        return await self.listing('for_subscribe', page)

    async def info(self, news_paper_id, context=None):
        data = await self.logic.info(news_paper_id)
        return self.screen(embed=self.text.info(data.news_paper), screen='info', paper_id=news_paper_id,
                           flags=data.for_buttons, context=context)

    async def info_description(self, news_paper_id, context=None):
        data = await self.logic.info_description(news_paper_id)
        return self.screen(embed=self.text.description(data), screen='back_info',
                           paper_id=news_paper_id, context=context)

    async def readers(self, news_paper_id, page=0, context=None):
        data = await self.logic.readers(news_paper_id, page)
        p = data.page
        return self.screen(embed=self.text.readers(data, p.number if p else 0, p.max if p else 0), screen='readers',
                           paper_id=news_paper_id, items=data.readers, page=p.number if p else 0,
                           max_page=p.max if p else 0, context=context)

    async def reader(self, news_paper_id, purpose_user_id, page=0, context=None):
        data = await self.logic.reader(news_paper_id, purpose_user_id)
        return self.screen(embed=self.text.reader(data), screen='reader', paper_id=news_paper_id,
                           user_id=purpose_user_id, page=page, flags=data.for_buttons, context=context)

    async def create(self, name):
        data = await self.logic.create(name.strip())
        return await self.info(data.news_paper.id)

    async def action(self, action, paper_id, user_id=None, page=0, context=None):
        if user_id is None:
            await getattr(self.logic, action)(paper_id)
        else:
            await getattr(self.logic, action)(paper_id, user_id)
        if action == 'delete':
            return await self.menu()
        if user_id is not None:
            return await self.reader(paper_id, user_id, page, context)
        return await self.info(paper_id, context)

    async def subscribe(self, news_paper_id):
        return await self.action('subscribe', news_paper_id)

    async def unsubscribe(self, news_paper_id):
        return await self.action('unsubscribe', news_paper_id)

    async def make_editor(self, news_paper_id, purpose_user_id):
        return await self.action('make_editor', news_paper_id, purpose_user_id)

    async def fire_editor(self, news_paper_id, purpose_user_id):
        return await self.action('fire_editor', news_paper_id, purpose_user_id)

    async def give(self, news_paper_id, purpose_user_id):
        return await self.action('give', news_paper_id, purpose_user_id)

    async def notify(self, news_paper_id):
        ids = set()
        page = 0
        while True:
            data = await self.logic.notify(news_paper_id, page)
            ids.update(r.user.discord.ds_id for r in data.readers if r.user and r.user.discord)
            if not data.page or page + 1 >= data.page.max:
                break
            page += 1
        return [f'<@{i}>' for i in sorted(ids)]
