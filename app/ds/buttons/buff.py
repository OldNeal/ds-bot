from app.ds.buttons.base import BaseIKB
from app.ds.view.buff import BuffView


class BuffIKB(BaseIKB):
    def collection(self, entries, page, pages, history, selected=None, detail_page=0, detail_pages=0):
        return BuffView(service_cls=self.service_cls, ds_id=self.ds_id, entries=entries,
                        page=page, pages=pages, history=history, selected=selected,
                        detail_page=detail_page, detail_pages=detail_pages)
