from app.ds.buttons.base import BaseIKB
from app.ds.view.feature import FeatureView


class FeatureIKB(BaseIKB):
    def show(self) -> FeatureView:
        return FeatureView(service_cls=self.service_cls, ds_id=self.ds_id)
