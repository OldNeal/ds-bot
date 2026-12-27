from app.ds.buttons.base import BaseIKB
from app.ds.view.chat import ChatView


class ChatIKB(BaseIKB):
    def screen(self, **kwargs):
        return ChatView(service_cls=self.service_cls, ds_id=self.ds_id, **kwargs)
