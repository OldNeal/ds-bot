from app.ds.buttons.base import BaseIKB
from app.ds.view.help import HelpView


class HelpIKB(BaseIKB):
    def help(self, screen='main', **kwargs):
        return HelpView(service_cls=self.service_cls, ds_id=self.ds_id, screen=screen, **kwargs)
