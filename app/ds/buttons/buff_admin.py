from app.ds.buttons.base import BaseIKB
from app.ds.view.buff_admin import AdminConfirmView


class BuffAdminIKB(BaseIKB):
    def confirmation(self, action, data, actor_id):
        return AdminConfirmView(
            service_cls=self.service_cls,
            ds_id=self.ds_id,
            action=action,
            data=data,
            actor_id=actor_id,
        )
