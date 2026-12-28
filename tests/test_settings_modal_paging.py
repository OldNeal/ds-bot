import unittest
from types import SimpleNamespace as N
from unittest.mock import AsyncMock

from app.core.schemas import SettingGroupValidate, SettingParametrValidate
from app.service.settings import SettingsService


class SettingsModalPagingTests(unittest.IsolatedAsyncioTestCase):
    async def test_large_group_opens_valid_modal_and_keeps_all_parameters(self):
        parameters = [
            SettingParametrValidate(tag=f'rank_{index}', name=f'Право {index}', group='permission',
                                    type='int', is_hidden=False, is_redact=True, resettable=True,
                                    value=0, default_value=0, is_default_value=True, text_value='0')
            for index in range(11)
        ]
        group = SettingGroupValidate(tag='permission', name='Права', parametrs=parameters)
        service = SettingsService(N(id=42), user_id=7)
        service.logic.load = AsyncMock(return_value=N(settings=N(groups=[group])))
        seen = []
        for page in range(3):
            view = (await service.show('organ', 5)).view
            view.servise = service
            select = view.children[0]
            self.assertIn(f'group:permission:{page}', [option.value for option in select.options])
            interaction = N(data={'values': [f'group:permission:{page}']},
                            response=N(send_modal=AsyncMock()), edit_original_response=AsyncMock())
            await view.open_group(interaction)
            modal = interaction.response.send_modal.await_args.args[0]
            self.assertGreaterEqual(len(modal.to_components()), 1)
            self.assertLessEqual(len(modal.to_components()), 5)
            seen.extend(field['component']['custom_id'] for field in modal.to_components())
            interaction.edit_original_response.assert_awaited_once()
        self.assertEqual(seen, [parameter.tag for parameter in parameters])
