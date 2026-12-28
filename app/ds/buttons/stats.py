from app.ds.buttons.base import BaseIKB
from app.ds.view.stats import StatsView


class StatsIKB(BaseIKB):
    def all(self):
        return StatsView(service_cls=self.service_cls, ds_id=self.ds_id, screen='all')

    def leaderboards(self):
        return StatsView(service_cls=self.service_cls, ds_id=self.ds_id, screen='leaderboards')

    def leaderboard(self):
        return StatsView(service_cls=self.service_cls, ds_id=self.ds_id, screen='leaderboard')

    def paths(self, value, paths, page, max_page):
        return StatsView(service_cls=self.service_cls, ds_id=self.ds_id, screen='paths',
                         value=value, paths=paths, page=page, max_page=max_page)

    def sequences(self):
        return StatsView(service_cls=self.service_cls, ds_id=self.ds_id, screen='sequences')

    def sequence_beyonders(self, sequence, beyonders, page, max_page):
        return StatsView(service_cls=self.service_cls, ds_id=self.ds_id, screen='sequence_beyonders',
                         sequence=sequence, beyonders=beyonders, page=page, max_page=max_page)
