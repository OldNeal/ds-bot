from app.ds.buttons.base import BaseIKB
from app.ds.view.news_paper import NewsPaperView


class NewsPaperIKB(BaseIKB):
    def screen(self, **kwargs):
        return NewsPaperView(service_cls=self.service_cls, ds_id=self.ds_id, **kwargs)
