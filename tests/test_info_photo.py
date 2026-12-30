import unittest
from types import SimpleNamespace
import json

from discord.webhook.async_ import handle_message_parameters
from unittest.mock import AsyncMock, patch

from app.card import CardRenderError
from app.core.schemas import AnswerProfileInfo, AnswerUserBody, UserSettingValidate
from app.exception.base import ALienCallbackError
from app.exception.info import InfoPhotoError
from app.service.info import InfoService
from app.validate.ds import Answer


class InfoPhotoTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        setting = UserSettingValidate(get_notify=False, notify_platform='discord', use_ephemeral_message=True)
        self.user = AnswerUserBody(user_id=7, setting=setting)
        self.service = InfoService.__new__(InfoService)
        self.service.ds_id = 123
        self.service.logic = SimpleNamespace(
            user_id=self.user.user_id, organ_permissions=AsyncMock(return_value=None),
        )
        self.interaction = SimpleNamespace(
            user=SimpleNamespace(id=123),
            guild=None,
            response=SimpleNamespace(defer=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
            respond=AsyncMock(),
            edit_original_response=AsyncMock(),
        )

    async def photo_button(self, profile):
        view = (await self.service.card(profile)).view
        buttons = [item for item in view.children if item.custom_id == 'info:photo']
        self.assertEqual(len(buttons), 1)
        self.assertEqual(buttons[0].label, 'Фото-карточка')
        return view, buttons[0]

    async def test_photo_for_own_and_viewed_profile(self):
        other = self.user.model_copy(update={'user_id': 9})
        for purpose in (None, other):
            with self.subTest(purpose=purpose):
                profile = AnswerProfileInfo(user=self.user, purpose=purpose)
                view, button = await self.photo_button(profile)
                self.assertEqual(any(item.custom_id == 'info:buffs' for item in view.children), purpose is None)
                self.interaction.response.defer.reset_mock()
                self.interaction.edit_original_response.reset_mock()

                async def send(*, content, embed, attachments, file, view):
                    self.assertIsNone(content)
                    self.assertIsNone(embed)
                    self.assertEqual(attachments, [])
                    self.assertTrue(any(item.custom_id == 'info:text' for item in view.children))
                    params = handle_message_parameters(content=content, embed=embed, attachments=attachments, file=file, view=view)
                    payload = json.loads(params.multipart[0]['value'])
                    self.assertEqual(payload['attachments'][0]['filename'], file.filename)
                    self.assertEqual(payload['embeds'], [])
                    self.assertEqual(file.filename, f'info-{(purpose or self.user).user_id}.png')
                    self.assertEqual(file.fp.read(), b'png')

                self.interaction.edit_original_response.side_effect = send
                with patch('app.service.info.render_info', return_value=b'png') as render:
                    await view._scheduled_task(button, self.interaction)
                    render.assert_awaited_once_with(profile)
                self.interaction.response.defer.assert_awaited_once_with(invisible=True)
                self.interaction.edit_original_response.assert_awaited_once()
                self.assertFalse(view.is_finished())

    async def test_text_button_restores_viewed_profile_and_context(self):
        other = self.user.model_copy(update={'user_id': 9})
        profile = AnswerProfileInfo(user=self.user, purpose=other)
        context = object()
        self.service.logic.organ_permissions.return_value = SimpleNamespace(is_invite=True)
        answer = await self.service.card(profile, platform='discord', beyonder_list_context=context, photo_mode=True)
        view = answer.view
        self.assertIn('info:invite', [item.custom_id for item in view.children])
        button = next(item for item in view.children if item.custom_id == 'info:text')
        self.assertIs(button.callback.keywords['beyonder_list_context'], context)
        await button.callback(self.interaction)
        kwargs = self.interaction.edit_original_response.await_args.kwargs
        self.assertEqual(kwargs['attachments'], [])
        self.assertIsNotNone(kwargs['embed'])
        photo = next(item for item in kwargs['view'].children if item.custom_id == 'info:photo')
        self.assertIs(photo.callback.keywords['profile'], profile)
        self.assertEqual(photo.callback.keywords['platform'], 'discord')
        self.assertIs(photo.callback.keywords['beyonder_list_context'], context)
        self.assertIn('info:invite', [item.custom_id for item in kwargs['view'].children])
        self.assertFalse(any(item.custom_id == 'info:buffs' for item in kwargs['view'].children))

    async def test_navigation_to_text_removes_photo(self):
        answer = await self.service.card(AnswerProfileInfo(user=self.user), photo_mode=True)
        view = answer.view
        self.interaction.response.is_done = lambda: True
        answer = Answer(content='Текст')
        await view.answer(self.interaction, answer)
        self.interaction.edit_original_response.assert_awaited_once_with(
            content='Текст', embed=None, view=None, attachments=[], delete_after=None,
        )

    async def test_direct_navigation_removes_photo(self):
        answer = Answer(content='Текст')
        self.interaction.guild = None
        service = SimpleNamespace(collection=AsyncMock(return_value=answer))
        with patch('app.service.buff.BuffService.from_discord', new=AsyncMock(return_value=service)):
            await self.service.open_buffs(self.interaction)
        self.interaction.edit_original_response.assert_awaited_once_with(
            content='Текст', embed=None, view=None, attachments=[],
        )

    async def test_other_discord_user_cannot_render(self):
        view, button = await self.photo_button(AnswerProfileInfo(user=self.user))
        self.interaction.user.id = 456
        with patch('app.service.info.render_info') as render:
            await view._scheduled_task(button, self.interaction)
            render.assert_not_awaited()
        self.interaction.response.defer.assert_not_awaited()
        self.interaction.respond.assert_awaited_once_with(ALienCallbackError(is_error=False).to_msg, ephemeral=True)

    async def test_render_error_is_private(self):
        view, button = await self.photo_button(AnswerProfileInfo(user=self.user))
        with patch('app.service.info.render_info', side_effect=CardRenderError('internal error')):
            await view._scheduled_task(button, self.interaction)
        self.interaction.edit_original_response.assert_not_awaited()
        self.interaction.respond.assert_awaited_once_with(InfoPhotoError(is_error=False).to_msg, ephemeral=True)
        self.assertFalse(view.is_finished())
