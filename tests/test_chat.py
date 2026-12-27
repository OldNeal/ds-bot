import unittest
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, patch

from app.logic.chat import ChatAccessError, ChatInputError, ChatLogic
from app.redis.chat import ChatStore
from app.service.chat import ChatService
from app.ds.buttons.chat import ChatIKB
from app.ds.chat_ttl import public_answer_ttl


class ChatTests(unittest.IsolatedAsyncioTestCase):
    async def test_store_defaults_and_guild_isolation(self):
        redis = NS(hgetall=AsyncMock(return_value={}), hset=AsyncMock(), delete=AsyncMock())
        store = ChatStore(redis)
        self.assertEqual((await store.get(20))['redact_setting'], 'admin')
        await store.set(21, {'auto_delete_messages': True, 'message_ttl_minutes': 5})
        redis.hset.assert_awaited_once_with('discord:server:settings:21', mapping={'auto_delete_messages': 'true', 'message_ttl_minutes': '5'})
        await store.delete(20)
        redis.delete.assert_awaited_once_with('discord:server:settings:20')

    async def test_permissions_are_rechecked_and_values_validated(self):
        service = ChatService.__new__(ChatService)
        service.ds_id = 4
        service.guild = NS(id=10, owner_id=1, name='test', get_member=lambda _: NS(guild_permissions=NS(administrator=False)))
        service.IKB = ChatIKB(ChatService, ds_id=4)
        service.logic = NS(settings=AsyncMock(return_value={'redact_setting': 'admin'}), save=AsyncMock())
        with self.assertRaises(ChatAccessError): await service.save({'auto_delete_messages': True})
        service.logic.save.assert_not_awaited()
        service.logic.settings.return_value['redact_setting'] = 'member'
        await service.check_access()
        with self.assertRaises(ChatAccessError): await service.delete(True)
        logic = ChatLogic(ds_id=4)
        logic.store = NS(chat=NS(set=AsyncMock()))
        with self.assertRaises(ChatInputError): await logic.save(10, {'message_ttl_minutes': -1})
        with self.assertRaises(ChatInputError): await logic.save(10, {'redact_setting': 'anyone'})
        logic.store.chat.set.assert_not_awaited()

    async def test_public_ttl(self):
        fake = NS(chat=NS(get=AsyncMock(return_value={'auto_delete_messages': True, 'message_ttl_minutes': 3})))
        with patch('app.redis.store.store', fake):
            self.assertEqual(await public_answer_ttl(123), 180)
            self.assertIsNone(await public_answer_ttl(None))
            fake.chat.get.return_value['auto_delete_messages'] = False
            self.assertIsNone(await public_answer_ttl(123))

    async def test_presentation_and_confirmations(self):
        from discord import ButtonStyle
        from app.ds.text.chat import ChatText
        service = ChatService.__new__(ChatService)
        service.ds_id = 4
        service.guild = NS(id=10, owner_id=4, name='test', get_member=lambda _: NS(guild_permissions=NS(administrator=True)))
        service.IKB = ChatIKB(ChatService, ds_id=4)
        service.logic = NS(settings=AsyncMock(return_value={'redact_setting': 'admin', 'auto_delete_messages': False, 'message_ttl_minutes': 60}))
        answer = await service.menu()
        self.assertEqual(answer.content, '**💬 Сервер**\nВыберите действие.')
        self.assertEqual(answer.embed.title, '💬 test')
        self.assertIn('`10`', answer.embed.description)
        button = answer.view.children[0]
        self.assertEqual((button.label, str(button.emoji), button.custom_id), ('Настройки сервера', '⚙️', 'chat:settings'))
        answer = await service.show_settings(confirm=True)
        self.assertEqual(answer.embed.color.value, ChatText.old_neal_color())
        self.assertEqual(answer.view.children[0].label, 'Подтвердить')
        self.assertEqual(answer.view.children[0].style, ButtonStyle.danger)
        self.assertEqual(answer.view.children[1].label, 'Отмена')
