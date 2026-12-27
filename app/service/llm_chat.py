from clientele.api.exceptions import APIException
from httpx2 import HTTPError

from app.ds.buttons.llm_chat import LLMChatIKB
from app.ds.text.llm_chat import LLMChatText
from app.logic.llm_chat import LLMChatLogic
from app.service.help import HelpService
from app.service.main import BotService
from app.validate.ds import Answer


class LLMChatService(BotService):
    logic_class = LLMChatLogic
    logic: LLMChatLogic
    ikb_cls = LLMChatIKB
    IKB: LLMChatIKB
    text = LLMChatText

    def menu(self) -> Answer:
        return Answer(content=self.text.prompt(), view=self.IKB.controls(False), ephemeral=True)

    async def limit(self, help_only=False) -> Answer:
        data = await self.logic.limit()
        return Answer(embed=self.text.limit(data), view=self.IKB.controls(help_only), ephemeral=True)

    async def ask(self, interaction, question, help_only=False) -> Answer:
        question = question.strip()
        if not 1 <= len(question) <= 2000:
            return Answer(content=self.text.invalid, ephemeral=True)
        help_service = HelpService(self.user, self.guild, user_id=self.logic.user_id)
        commands = await help_service.available_commands(interaction) if interaction else [
            '/menu — главное меню', '/help — справка', '/ai — новый диалог']
        try:
            result = await self.logic.ask(question, commands, help_only)
            content = result.content.strip() or self.text.unavailable
        except (HTTPError, APIException):
            content = self.text.unavailable
        return self.page([content[i:i+3900] for i in range(0, len(content), 3900)], 0, help_only)

    def page(self, pages, page, help_only) -> Answer:
        return Answer(embed=self.text.response(pages[page], help_only),
                      view=self.IKB.controls(help_only, pages, page), ephemeral=True)
