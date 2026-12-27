from app.ds.buttons.base import BaseIKB
from app.ds.view.history_edit import HistoryEditConfirmView


class HistoryEditIKB(BaseIKB):
    def confirmation(self, user_id, body, actor_id):
        return HistoryEditConfirmView(
            service_cls=self.service_cls,
            ds_id=self.ds_id,
            user_id=user_id,
            body=body,
            actor_id=actor_id,
        )
