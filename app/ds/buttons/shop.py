from app.ds.buttons.base import BaseIKB
from app.ds.view.shop import ShopCatalogView, ShopOfferView, ShopResultView


class ShopIKB(BaseIKB):
    def catalog(self, **kwargs):
        return ShopCatalogView(service_cls=self.service_cls, ds_id=self.ds_id, **kwargs)

    def offer(self, **kwargs):
        return ShopOfferView(service_cls=self.service_cls, ds_id=self.ds_id, **kwargs)

    def result(self, **kwargs):
        return ShopResultView(service_cls=self.service_cls, ds_id=self.ds_id, **kwargs)
