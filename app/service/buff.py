from app.ds.buttons.buff import BuffIKB
from app.ds.text.buff import BuffText
from app.logic.buff import BuffLogic
from app.service.main import BotService
from app.validate.ds import Answer


class BuffService(BotService):
    logic_class = BuffLogic
    text = BuffText
    ikb_cls = BuffIKB

    async def collection(self, page=0, history=False, selected=None, detail_page=0):
        if history:
            page, selected, detail_page = 0, None, 0
        history = False
        result = await self.logic.collection(page, history, self.guild)
        if result.pages and page >= result.pages:
            result = await self.logic.collection(result.pages - 1, history, self.guild)
        entry = next((item for item in result.items if item.definition == selected), None) if selected is not None else None
        if entry is not None:
            detail_pages = self.text.card_pages(entry)
            detail_page = min(max(detail_page, 0), len(detail_pages) - 1)
            return Answer(embed=self.text.card(entry, detail_pages, detail_page),
                          view=self.IKB.collection(result.items, result.page, result.pages, history,
                                                   selected, detail_page, len(detail_pages)), ephemeral=True)
        return Answer(content='Список изменился. Выберите эффект ещё раз.' if selected is not None else None,
                      embed=self.text.collection(result, history),
                      view=self.IKB.collection(result.items, result.page, result.pages, history), ephemeral=True)
