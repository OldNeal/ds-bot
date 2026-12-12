from app.ds.buttons.base import BaseIKB
from app.ds.view.achievement import AchievementView, AchievementShowcaseView


class AchievementIKB(BaseIKB):
    def collection(self, entries, page, count, show_all):
        return AchievementView(service_cls=self.service_cls, ds_id=self.ds_id, entries=entries,
                               page=page, count=count, show_all=show_all)

    def card(self, page, show_all):
        return AchievementView(service_cls=self.service_cls, ds_id=self.ds_id, entries=None,
                               page=page, count=0, show_all=show_all)

    def showcase(self, codes, earned, options, page, count, maximum, selected=None):
        return AchievementShowcaseView(service_cls=self.service_cls, ds_id=self.ds_id, codes=codes,
                                       earned=earned, options=options, page=page, count=count, maximum=maximum,
                                       selected=selected)
