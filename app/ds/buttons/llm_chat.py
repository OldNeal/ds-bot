from app.ds.buttons.base import BaseIKB
from app.ds.view.llm_chat import LLMChatView


class LLMChatIKB(BaseIKB):
    def controls(self, help_only, pages=None, page=0):
        return LLMChatView(self.service_cls, self.ds_id, help_only=help_only, pages=pages, page=page)
