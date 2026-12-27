from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class LLMChatLogic(BaseLogic):
    async def limit(self):
        return await self.client.llm_limit()

    async def ask(self, prompt, commands, help_only):
        system = ('Ты Старый Нил, помощник Discord-бота OldNeal. Отвечай на русском языке. '
                  'Не придумывай команды и не утверждай, что выполнил действия. ')
        if help_only:
            system += 'Отвечай только на вопросы по использованию бота. '
        system += 'Доступные пользователю команды Discord:\n' + '\n'.join(commands)
        return await self.client.llm_ask(self.schemas.QueryLLMAsk(prompt=prompt, system=system))
