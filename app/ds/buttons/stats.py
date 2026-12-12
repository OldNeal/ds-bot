from app.ds.buttons.base import BaseIKB
from app.ds.view.stats import StatsView


class StatsIKB(BaseIKB):
    def all(self):
        return StatsView(service_cls=self.service_cls, ds_id=self.ds_id, screen='all')

    def paths(self, value, paths, page, max_page):
        return StatsView(service_cls=self.service_cls, ds_id=self.ds_id, screen='paths',
                         value=value, paths=paths, page=page, max_page=max_page)
