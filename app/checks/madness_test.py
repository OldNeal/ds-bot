import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from app.core.schemas import MadnessInfo, UserSettingValidate
from app.ds.text.beyonder import BeyonderText
from app.exception.beyonder import BeyonderInvalidPointsError
from app.exception.base import PermissionError
from app.service.beyonder import BeyonderService
from app.service.message import MessageSender


def state(**changes):
    return MadnessInfo(**({'points': 12, 'threshold': 10, 'daily_growth': 1, 'daily_bonus': 0,
                           'daily_calming': 0, 'meditation_price': 5,
                           'protected_until': (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()} | changes))


def test_card_privacy_and_protection():
    user = SimpleNamespace(user_id=1, discord=None, telegram=None, name='test')
    data = SimpleNamespace(user=user, purpose=None, beyonder=None, madness=state())
    assert '12 / 10' in BeyonderText.card(data, True).description
    assert 'Защита до' in BeyonderText.card(data, True).description
    assert 'Безумие' not in BeyonderText.card(data, False).description
    data.madness = state(points=9)
    assert 'Защита до' not in BeyonderText.card(data, True).description
    data.madness = state(protected_until=(datetime.now(timezone.utc) - timedelta(days=1)).isoformat())
    assert 'Защита до' not in BeyonderText.card(data, True).description


def test_notifications():
    for action in ('warning', 'threshold', 'protection_end', 'loss'):
        text = MessageSender.notification_text('madness:' + action, {'user_id': '1', 'points': '10', 'threshold': '10', 'result': 'Смертный'})
        assert '10 / 10' in text
        if action == 'loss':
            assert 'Смертный' in text
    assert UserSettingValidate.model_fields['notify_madness_warning'].default is True


def test_meditation_confirmation_and_maximum():
    async def run():
        service = BeyonderService(SimpleNamespace(id=123), user_id=1)
        service.logic = SimpleNamespace(actor_id=lambda: 1, info=AsyncMock(return_value=SimpleNamespace(madness=state(), activity_points=27)))
        answer = await service.prepare_meditation(1, 'max')
        assert '**5**' in answer.embed.description and '**25**' in answer.embed.description
        assert answer.embed.color.value == BeyonderText.old_neal_color()
        assert answer.view.points == 5
        answer = await service.prepare_meditation(1, '3')
        assert answer.view.points == 3
        with pytest.raises(BeyonderInvalidPointsError):
            await service.prepare_meditation(1, '6')
        with pytest.raises(PermissionError):
            await service.prepare_meditation(2, '1')
    asyncio.run(run())
