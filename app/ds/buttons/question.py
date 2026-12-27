from app.ds.buttons.base import BaseIKB
from app.ds.view.question import QuestionView


class QuestionIKB(BaseIKB):
    def screen(self, screen, **kwargs):
        return QuestionView(self.service_cls, self.ds_id, screen=screen, **kwargs)
