import unittest
from types import SimpleNamespace as N
from unittest.mock import AsyncMock, Mock

from app.ds.modal.organ import OrganModal
from app.ds.view.organ import OrganView
from app.exception.base import CoreError
from app.logic.organ import OrganLogic
from app.service.organ import OrganService


def permissions(**values):
    defaults = dict(is_member=True, organ_id=7, is_send_announcement=False,
                    is_redact_setting=False, is_capture=False, is_delete=False,
                    is_give=False, is_redact_rank=False, is_redact_titul=False, is_kick=False)
    defaults.update(values)
    return N(**defaults)


class OrganTests(unittest.IsolatedAsyncioTestCase):
    async def test_profile_member_button_and_return_context(self):
        from app.service.info import InfoService

        service = object.__new__(InfoService)
        service.ds_id = 123
        service.logic = N(user_id=9, organ_permissions=AsyncMock(return_value=permissions(is_invite=True)))
        service.text = N(render=Mock(return_value=None))
        data = N(user=N(user_id=9), purpose=N(user_id=42), member=N())
        profile = await service.card(data)
        self.assertIn('info:member', [item.custom_id for item in profile.view.children])
        service.logic.organ_permissions.assert_not_awaited()
        data.member = None
        profile = await service.card(data)
        buttons = [item.custom_id for item in profile.view.children]
        self.assertNotIn('info:member', buttons)
        self.assertIn('info:invite', buttons)
        service.logic.organ_permissions.return_value = None
        profile = await service.card(data)
        self.assertNotIn('info:invite', [item.custom_id for item in profile.view.children])

        member_data = N(user=N(user_id=9), purpose=N(user_id=42), member=N(organ_id=7),
                        for_buttons=permissions(organ_id=8))
        view = OrganView(OrganService, 123, mode='member', data=member_data,
                         profile_context=(None, None, None))
        self.assertIn('Главная карточка', [item.label for item in view.children])
        view.member_profile = AsyncMock()
        await view.member_back(N())
        view.member_profile.assert_awaited_once()

    def service(self):
        service = object.__new__(OrganService)
        service.ds_id = 123
        service.logic = N()
        service.add_ikb()
        return service

    async def test_core_signatures_use_user_ids_and_no_legacy_body(self):
        logic = OrganLogic(ds_id=123, user_id=9)
        logic.client = N(organ_info=AsyncMock(), organ_member=AsyncMock(),
                         organ_uprank=AsyncMock(), organ_settings_redact=AsyncMock())
        await logic.info(7, 42)
        await logic.member(42)
        await logic.uprank(42, 3)
        await logic.settings_redact({'name': 'New'})
        logic.client.organ_info.assert_awaited_once_with(id=7, member_user_id=42)
        logic.client.organ_member.assert_awaited_once_with(purpose_user_id=42)
        logic.client.organ_uprank.assert_awaited_once_with(purpose_user_id=42, rank=3)
        self.assertEqual(logic.client.organ_settings_redact.await_args.kwargs['data'].parametrs, {'name': 'New'})

    async def test_card_actions_follow_permissions(self):
        organ = N(id=7, member_counts=1)
        data = N(organ=organ, for_buttons=permissions(is_delete=True, is_redact_setting=True))
        view = OrganView(OrganService, 123, mode='info', data=data, back=None)
        labels = [x.label for x in view.children]
        self.assertIn('Удалить', labels)
        self.assertIn('Настройки', labels)
        self.assertIn('Эффекты', labels)
        self.assertNotIn('Объявление', labels)
        data.for_buttons = permissions(organ_id=8, is_delete=True, is_redact_setting=True)
        view = OrganView(OrganService, 123, mode='info', data=data, back=None)
        labels = [x.label for x in view.children]
        self.assertNotIn('Удалить', labels)
        self.assertNotIn('Настройки', labels)
        self.assertNotIn('Эффекты', labels)

    async def test_organ_buffs_follow_membership_and_open_detail(self):
        service = self.service()
        entry = N(definition='bonus', name='Бонус', kind='buff', bonus='+10%',
                  description='Описание', condition=None, sources=[])
        service.logic.info = AsyncMock(return_value=N(organ=N(id=7)))
        service.logic.buffs = AsyncMock(return_value=N(items=[entry], page=0, pages=1))
        result = await service.buffs(7)
        self.assertEqual(result.embed.title, '✨ Эффекты организации')
        self.assertEqual(result.view.state['entries'], [entry])
        result = await service.buffs(7, selected='bonus')
        self.assertEqual(result.view.mode, 'buff_detail')
        service.logic.info.return_value = N(organ=N(id=8))
        service.logic.buffs.reset_mock()
        with self.assertRaises(CoreError):
            await service.buffs(7)
        service.logic.buffs.assert_not_awaited()

    async def test_confirmation_does_not_mutate_before_acceptance(self):
        service = self.service()
        service.logic.delete = AsyncMock()
        answer = await service.confirm('delete', organ_id=7)
        service.logic.delete.assert_not_awaited()
        self.assertEqual(answer.view.state['organ_id'], 7)
        await service.perform('delete', organ_id=7)
        service.logic.delete.assert_awaited_once_with(7)

    async def test_restore_requires_ownership_permission(self):
        service = self.service()
        service.logic.info = AsyncMock(return_value=N(for_buttons=permissions(is_give=False)))
        service.logic.restore_chronicle = AsyncMock()
        with self.assertRaises(CoreError):
            await service.perform('restore', organ_id=7)
        service.logic.restore_chronicle.assert_not_awaited()

    async def test_announcement_preview_is_private_and_checks_permission(self):
        service = self.service()
        service.logic.info = AsyncMock(return_value=N(organ=N(id=7)))
        service.logic.announcement_access = AsyncMock(return_value=N(can_send=False))
        with self.assertRaises(CoreError):
            await service.announcement(7, 'Привет')
        view = OrganView(OrganService, 123, mode='menu')
        modal = OrganModal(view, 'announcement', 'Текст', (7,), 700)
        self.assertFalse(modal.update_message)
        self.assertTrue(modal.ephemeral)

    async def test_search_navigation_keeps_query_and_page(self):
        service = self.service()
        service.logic.search = AsyncMock(return_value=N(
            page=N(number=2, max=4), count=1,
            organs=[N(id=7, name='Организация', member_counts=3, emodzi=None)]))
        answer = await service.search('Найти', 2)
        self.assertEqual(answer.view.state['value'], 'Найти')
        self.assertEqual(answer.view.state['page'], 2)
        service.logic.search.assert_awaited_once_with('Найти', 2)

    async def test_stale_announcement_cannot_target_changed_organization(self):
        service = self.service()
        service.logic.info = AsyncMock(return_value=N(organ=N(id=8)))
        service.logic.announcement_send = AsyncMock()
        with self.assertRaises(CoreError):
            await service.send_announcement(7, 'Текст')
        service.logic.announcement_send.assert_not_awaited()

    async def test_top_days_and_main_menu_navigation(self):
        service = self.service()
        service.logic.top_days = AsyncMock(return_value=N(page=N(number=0, max=1), count=0, organs=[]))
        answer = await service.top_days()
        self.assertEqual(answer.view.state['kind'], 'top_days')
        service.logic.top_days.assert_awaited_once_with(0)
        menu = await service.menu()
        self.assertIn('В главное меню', [item.label for item in menu.view.children])

    async def test_discord_announcement_notification(self):
        from app.service.message import MessageSender
        message = MessageSender.notification_text('organ:announcement', {
            'organ_name': 'Организация', 'actor_name': 'Автор', 'actor_id': '1', 'text': 'Привет'
        })
        self.assertIn('Привет', message)
        self.assertIn('Организация', message)

    async def test_slash_cog_registers_organ_commands_without_context_option(self):
        import discord
        from app.ds.cogs.organ import OrganCog
        bot = discord.Bot(intents=discord.Intents.none())
        bot.add_cog(OrganCog(bot))
        group = next(cmd for cmd in bot.pending_application_commands if cmd.name == 'organ')
        self.assertLessEqual(len(group.subcommands), 25)
        self.assertIn('top_days', [cmd.name for cmd in group.subcommands])
        for command in group.subcommands:
            self.assertNotIn('ctx', [option.name for option in command.options])

    async def test_consistent_component_style_and_stable_ids(self):
        from discord import ButtonStyle
        from app.ds.text.base import BaseText

        service = self.service()
        menu = await service.menu()
        self.assertEqual(menu.content, '**🏛️ Организации**\nВыберите действие.')
        for item in menu.view.children:
            self.assertTrue(item.custom_id.startswith('organ:menu:'))
            self.assertIsNotNone(item.emoji)
            self.assertNotIn(str(item.emoji), item.label)
        danger = await service.confirm('delete', organ_id=7)
        self.assertEqual(danger.view.children[0].style, ButtonStyle.danger)
        self.assertEqual(danger.view.children[1].style, ButtonStyle.secondary)
        self.assertEqual(danger.view.children[0].label, 'Подтвердить')
        restore = await service.confirm('restore', organ_id=7)
        self.assertEqual(restore.view.children[0].style, ButtonStyle.success)
        service.logic.search = AsyncMock(return_value=N(
            page=N(number=1, max=3), count=1,
            organs=[N(id=7, name='Организация', member_counts=3, emodzi=None)]))
        result = await service.search('Орг', 1)
        self.assertEqual(result.embed.color.value, BaseText.old_neal_color())
        self.assertIn('Организация', result.embed.description)
        ids = [item.custom_id for item in result.view.children]
        self.assertEqual(len(ids), len(set(ids)))
        page_buttons = [item for item in result.view.children if item.row == 1]
        self.assertEqual(page_buttons[2].label, 'Страница 2 из 3')
        self.assertEqual(result.view.parse_page(page_buttons[-1].custom_id), 2)


if __name__ == '__main__':
    unittest.main()
