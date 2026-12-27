from discord import InputTextStyle
from discord.ui import InputText

from app.ds.modal.base import BaseModal
from app.ds.news_paper_notify import notification_chunks
from app.ds.chat_ttl import public_answer_ttl


class NewsPaperModal(BaseModal):
    def __init__(self, view, action):
        super().__init__(title='Поиск газеты' if action == 'search' else 'Создание газеты',
                         service_cls=view.service_cls, ds_id=view.ds_id)
        self.custom_id = f'news_paper:modal:{action}:{self.custom_id}'
        self.action = action
        self.value = InputText(label='Название газеты', custom_id='news_paper:name', min_length=1, max_length=100)
        self.add_item(self.value)

    async def submit(self, interaction, service):
        await self.answer(interaction, await getattr(service, self.action)(self.value.value.strip()))


class NewsPaperNotifyModal(BaseModal):
    ephemeral = False

    def __init__(self, view):
        super().__init__(title='Выпустить новость', service_cls=view.service_cls, ds_id=view.ds_id)
        self.custom_id = f'news_paper:modal:notify:{self.custom_id}'
        self.paper_id = view.paper_id
        self.message = InputText(label='Текст новости', custom_id='news_paper:message', min_length=1, max_length=1000, style=InputTextStyle.long)
        self.add_item(self.message)

    async def submit(self, interaction, service):
        mentions = await service.notify(self.paper_id)
        chunks = notification_chunks(self.message.value, mentions)
        ttl = await public_answer_ttl(interaction.guild.id if interaction.guild else None)
        text, allowed = chunks[0]
        await interaction.edit_original_response(content=text, allowed_mentions=allowed, delete_after=ttl)
        for text, allowed in chunks[1:]:
            await interaction.followup.send(text, allowed_mentions=allowed, delete_after=ttl)
