from app.ds.buttons.base import BaseIKB
from app.ds.view.settings import SettingsView


class SettingsIKB(BaseIKB):
    def show(self, **kwargs):
        return SettingsView(self.service_cls, self.ds_id, **kwargs)
