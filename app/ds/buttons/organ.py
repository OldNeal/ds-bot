from app.ds.buttons.base import BaseIKB
from app.ds.view.organ import OrganView


class OrganIKB(BaseIKB):
    def screen(self, mode, **kwargs):
        return OrganView(service_cls=self.service_cls, ds_id=self.ds_id, mode=mode, **kwargs)
