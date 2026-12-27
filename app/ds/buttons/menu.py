from app.ds.buttons.base import BaseIKB
from app.ds.view.menu import MenuView, WikiMenuView


class MenuIKB(BaseIKB):
    def menu(self, *, delete_on_open: bool, show_chat=False) -> MenuView:
        return MenuView(
            service_cls=self.service_cls, ds_id=self.ds_id, delete_on_open=delete_on_open, show_chat=show_chat,
        )

    def wiki(self) -> WikiMenuView:
        return WikiMenuView(service_cls=self.service_cls, ds_id=self.ds_id)
