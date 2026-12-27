from app.ds.buttons.base import BaseIKB
from app.ds.view.buff_admin import AdminConfirmView
from app.ds.view.promocode_admin import PromoRewardView


class PromoCodeAdminIKB(BaseIKB):
    def confirmation(self, data, actor_id):
        return AdminConfirmView(
            service_cls=self.service_cls,
            ds_id=self.ds_id,
            action='create',
            data=data,
            actor_id=actor_id,
        )

    def wizard(self, draft, actor_id, mode, entries, page, pages, buff_names=None):
        return PromoRewardView(
            service_cls=self.service_cls,
            ds_id=self.ds_id,
            draft=draft,
            actor_id=actor_id,
            mode=mode,
            entries=entries,
            page=page,
            pages=pages,
            buff_names=buff_names,
        )
