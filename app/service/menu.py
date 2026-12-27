from app.ds.buttons.menu import MenuIKB
from app.ds.text.menu import MenuText
from app.service.main import BotService
from app.validate.ds import Answer


class MenuService(BotService):
    text = MenuText
    ikb_cls = MenuIKB
    IKB: MenuIKB

    def menu(self, *, delete_on_open: bool = False) -> Answer:
        return Answer(
            content=self.text.menu(),
            view=self.IKB.menu(delete_on_open=delete_on_open, show_chat=self.guild is not None),
            ephemeral=True,
        )

    def wiki(self) -> Answer:
        return Answer(content=self.text.wiki(), view=self.IKB.wiki(), ephemeral=True)
