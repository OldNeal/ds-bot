from __future__ import annotations

import re
from collections import OrderedDict, deque

from discord import AllowedMentions, Cog, Option
from discord.ext import commands

from app.ds.chat_ttl import public_answer_ttl
from app.ds.cogs.base import BaseCog
from app.ds.context import SlashContext
from app.exception.base import BotError
from app.service.llm_chat import LLMChatService


def addressed_question(content, bot_id, *, replying=False):
    if not content or content.startswith('/'):
        return ''
    address = rf'<@!?{bot_id}>|(?<![\w@])(?:старый\s+нил|old\s+neal)(?!\w)'
    question, count = re.subn(address, '', content, flags=re.IGNORECASE)
    if not replying and not count:
        return ''
    question = question.strip(' \t\r\n,.:;—–-')
    return question if any(c.isalnum() for c in question) else ''


class LLMChatCog(BaseCog):
    service_cls = LLMChatService

    def __init__(self, bot):
        super().__init__(bot)
        self.dialogs = OrderedDict()
        self.generating = set()

    def stop(self, channel_id, ds_id):
        self.dialogs.pop((channel_id, ds_id), None)

    def remember(self, key, message_id):
        dialog = self.dialogs.setdefault(key, deque(maxlen=50))
        if message_id:
            dialog.append(message_id)
        self.dialogs.move_to_end(key)
        if len(self.dialogs) > 2048:
            self.dialogs.popitem(last=False)

    @Cog.listener()
    async def on_message(self, message):
        if message.author.bot or message.webhook_id or not self.bot.user:
            return
        key = (message.channel.id, message.author.id)
        dialog = self.dialogs.get(key)
        replying = dialog is not None and (message.guild is None or (
            message.reference is not None and message.reference.message_id in dialog))
        question = addressed_question(message.content, self.bot.user.id, replying=replying)
        if not question or key in self.generating or (await self.bot.get_context(message)).prefix:
            return
        self.generating.add(key)
        try:
            service = await self.service_cls.from_discord(message.author, message.guild)
            limit = await service.logic.limit()
            if not limit.unlimited and limit.remaining == 0:
                return
            async with message.channel.typing():
                answer = await service.ask(None, question)
            if replying and self.dialogs.get(key) is not dialog:
                return
            sent = await message.reply(content=answer.content, embed=answer.embed, view=answer.view,
                                       allowed_mentions=AllowedMentions.none(), mention_author=False,
                                       delete_after=await public_answer_ttl(service.guild_id))
            self.remember(key, sent.id)
        except BotError as error:
            await message.reply(error.to_msg, allowed_mentions=AllowedMentions.none(), mention_author=False)
        finally:
            self.generating.discard(key)

    @commands.slash_command(name='ai', description='Спросить Старого Нила')
    async def ai(self, ctx: SlashContext[LLMChatService],
                 question=Option(str, description='Ваш вопрос', max_length=2000, default=None)):
        await ctx.defer(ephemeral=True)
        self.stop(ctx.channel.id, ctx.author.id)
        if ctx.guild is None:
            self.remember((ctx.channel.id, ctx.author.id), None)
        answer = await ctx.service.ask(ctx.interaction, question) if question else ctx.service.menu()
        await ctx.interaction.edit_original_response(content=answer.content, embed=answer.embed, view=answer.view)
