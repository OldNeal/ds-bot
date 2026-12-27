import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from discord import ButtonStyle

from app.core.schemas import PromoCodeBuff, QueryPromoCodeCreate
from app.ds.text.base import BaseText
from app.ds.text.buff_admin import BuffAdminText
from app.ds.text.history_edit import HistoryEditText
from app.ds.text.promocode_admin import PromoCodeAdminText
from app.ds.view.buff_admin import AdminConfirmView
from app.ds.view.history_edit import HistoryEditConfirmView
from app.ds.view.promocode_admin import PromoRewardView
from app.exception.base import CoreError, PermissionError
from app.logic.buff_admin import BuffAdminLogic
from app.logic.history_edit import HistoryEditLogic
from app.logic.beyonder import BeyonderLogic
from app.service.beyonder import BeyonderService
from app.service.buff_admin import BuffAdminService
from app.service.history_edit import HistoryEditService, parse_history
from app.service.promocode_admin import PromoCodeAdminService


def service(cls, *, admin=True, guild=None):
    result = object.__new__(cls)
    result.user = SimpleNamespace(id=42)
    result.ds_id = 42
    result.guild = guild
    result.settings = SimpleNamespace(admins=[42] if admin else [])
    result.logic = SimpleNamespace(user_id=7)
    return result


class HistoryTests(unittest.IsolatedAsyncioTestCase):
    def test_timezone_and_sequence_validation(self):
        user, data = parse_history('8', '2024-01-31T12:00:00+03:00', '-', '1:9', '-')
        self.assertEqual((user, data.old, data.new.path_id, data.new.number), (8, None, 1, 9))
        for date, new in [('2024-01-31T12:00:00', '1:9'), ('2024-01-31T12:00:00Z', '1:10')]:
            with self.assertRaises(CoreError):
                parse_history('8', date, '-', new, '-')

    async def test_creation_rechecks_admin_private_and_actor(self):
        editor = service(HistoryEditService)
        editor.logic.create = AsyncMock()
        for editor.settings.admins, editor.guild, actor in [([], None, 7), ([42], object(), 7), ([42], None, 8)]:
            with self.assertRaises((PermissionError, CoreError)):
                await editor.create(8, object(), actor)
        editor.logic.create.assert_not_awaited()

    async def test_history_confirmation_uses_factory_and_embed(self):
        editor = service(HistoryEditService)
        editor.add_ikb()
        answer = await editor.prepare('8', '2024-01-31T12:00:00Z', '-', '1:9', 'тест')
        self.assertEqual(answer.embed.color.value, BaseText.old_neal_color())
        self.assertIsInstance(answer.view, HistoryEditConfirmView)
        answer.view.stop()

    async def test_history_core_receives_admin_header(self):
        logic = object.__new__(HistoryEditLogic)
        logic.client = SimpleNamespace(advancement_create=AsyncMock(return_value=SimpleNamespace(id=1)))
        body = object()
        await logic.create(9, body)
        logic.client.advancement_create.assert_awaited_once_with(body, 9, headers={'is_admin': 'true'})


class RewardTests(unittest.IsolatedAsyncioTestCase):
    async def test_admin_views_use_stable_controls_and_localized_embeds(self):
        draft = QueryPromoCodeCreate(code='HELLO')
        content, embed = PromoCodeAdminText.wizard(draft, 'summary')
        self.assertIn('🎟️ Промокоды', content)
        self.assertEqual(embed.color.value, BaseText.old_neal_color())

        view = PromoRewardView(PromoCodeAdminService, 42, draft=draft, actor_id=7,
                               mode='summary', entries=[], page=0, pages=1)
        self.assertEqual([item.custom_id for item in view.children], [
            'promo_admin:items', 'promo_admin:buffs', 'promo_admin:finish', 'promo_admin:cancel',
        ])
        self.assertEqual(view.children[-1].style, ButtonStyle.secondary)
        self.assertEqual(str(view.children[-1].emoji), '❌')
        view.stop()

        view = AdminConfirmView(BuffAdminService, 42, action='revoke', data=5, actor_id=7)
        self.assertEqual(view.children[0].custom_id, 'admin_confirm:confirm')
        self.assertEqual(view.children[0].style, ButtonStyle.danger)
        view.stop()

        view = HistoryEditConfirmView(HistoryEditService, 42, user_id=8, body=object(), actor_id=7)
        self.assertEqual(view.children[0].custom_id, 'history_edit:confirm')
        self.assertEqual(view.children[0].style, ButtonStyle.success)
        view.stop()

        entry = SimpleNamespace(id=5, scope='personal', status='revoked', target_id=8, definition='speed')
        listing = BuffAdminText.grants(SimpleNamespace(items=[entry], page=0, pages=1))
        self.assertIn('Личный', listing.description)
        self.assertIn('Отозван', listing.description)
        self.assertNotIn('revoked', listing.description)
        _, body = parse_history('8', '2024-01-31T12:00:00Z', '-', '1:9', 'тест')
        self.assertEqual(HistoryEditText.confirmation(8, body).color.value, BaseText.old_neal_color())

    async def test_wizard_validates_and_checks_existing_code(self):
        editor = service(PromoCodeAdminService)
        editor.logic.exists = AsyncMock(return_value=False)
        editor.wizard = AsyncMock(return_value='wizard')
        self.assertEqual(await editor.start('HELLO', '3', '1', '0'), 'wizard')
        draft = editor.wizard.await_args.args[0]
        self.assertEqual((draft.code, draft.total_activation_limit), ('HELLO', 3))
        with self.assertRaises(CoreError):
            await editor.start('BAD CODE', '3', '1', '0')
        editor.logic.exists.return_value = True
        with self.assertRaises(CoreError):
            await editor.start('HELLO', '3', '1', '0')

    async def test_item_quantity_and_effect_scope_are_checked(self):
        editor = service(PromoCodeAdminService)
        editor.logic.item = AsyncMock(return_value=SimpleNamespace(quantity=2))
        editor.logic.catalog = AsyncMock(return_value=[SimpleNamespace(definition='speed', scopes=['personal'])])
        editor.wizard = AsyncMock(return_value='updated')
        draft = QueryPromoCodeCreate(code='test')
        with self.assertRaises(CoreError):
            await editor.add_item(draft, 7, 1, '3')
        await editor.add_item(draft, 7, 1, '2')
        self.assertEqual(editor.wizard.await_args.args[0].items[0].quantity, 2)
        with self.assertRaises(CoreError):
            await editor.add_buff(draft, 7, 'missing', '1', '-', '-')
        await editor.add_buff(draft, 7, 'speed', '2', '3600', '3')
        self.assertEqual(editor.wizard.await_args.args[0].buffs, [PromoCodeBuff(definition='speed', magnitude=2, duration_seconds=3600, uses=3)])

    async def test_buff_mutation_requires_admin_and_matching_actor(self):
        editor = service(BuffAdminService, admin=False)
        editor.logic.grant = AsyncMock()
        with self.assertRaises(PermissionError):
            await editor.execute('grant', object(), 7)
        editor.settings.admins = [42]
        with self.assertRaises(CoreError):
            await editor.execute('grant', object(), 8)
        editor.logic.grant.assert_not_awaited()

    async def test_buff_logic_forwards_admin_header(self):
        logic = object.__new__(BuffAdminLogic)
        logic.client = SimpleNamespace(admin_buff_revoke=AsyncMock(return_value=object()))
        await logic.revoke(3)
        logic.client.admin_buff_revoke.assert_awaited_once_with(3, headers={'is_admin': 'true'})

    async def test_promotion_sequence_requires_admin_and_reaches_core(self):
        editor = service(BeyonderService, admin=False)
        editor.logic.drink = AsyncMock()
        with self.assertRaises(PermissionError):
            await editor.drink(7, 'path', False, 3)
        editor.logic.drink.assert_not_awaited()

        logic = object.__new__(BeyonderLogic)
        logic.user_id = 7
        logic.client = SimpleNamespace(beyonder_upseq=AsyncMock(return_value=object()))
        await logic.upseq(8, 'path', True, 3)
        logic.client.beyonder_upseq.assert_awaited_once_with(
            purpose_user_id=8, path_name='path', seq=3, headers={'is_admin': 'true'},
        )
