from collections import defaultdict
import asyncio

from redis.exceptions import LockError, RedisError

from app.ds.buttons.achievement import AchievementIKB
from app.ds.text.achievement import AchievementText
from app.exception.base import CoreError
from app.logic.achievement import AchievementLogic
from app.service.main import BotService
from app.validate.achievement import AchievementSeries, AchievementTemplate
from app.validate.ds import Answer


class AchievementService(BotService):
    logic_class: type[AchievementLogic] = AchievementLogic
    logic: AchievementLogic
    text: type[AchievementText] = AchievementText
    ikb_cls = AchievementIKB
    IKB: AchievementIKB
    PAGE_SIZE = 20

    async def _series(self, show_all: bool):
        groups = defaultdict(list)
        for entry in await self.logic.collection():
            template = AchievementTemplate.from_code(entry.code) if show_all else None
            groups[template or entry.metric].append(entry)
        return [AchievementSeries(tuple(sorted(levels, key=lambda level: level.threshold)),
                                  key if isinstance(key, AchievementTemplate) else None)
                for key, levels in groups.items()]

    async def collection(self, page: int = 0, show_all: bool = False):
        entries = await self._series(show_all)
        if not show_all:
            entries = [entry for entry in entries if entry.has_earned_level]
        count = (len(entries) + self.PAGE_SIZE - 1) // self.PAGE_SIZE
        page = min(max(page, 0), max(count - 1, 0))
        entries = entries[page * self.PAGE_SIZE:(page + 1) * self.PAGE_SIZE]
        return Answer(content=self.text.collection(page, count, show_all),
                      view=self.IKB.collection(entries, page, count, show_all), ephemeral=True)

    async def card(self, code: str, page: int, show_all: bool):
        template = AchievementTemplate.from_code(code) if show_all else None
        if template:
            series = next((entry for entry in await self._series(True) if entry.template == template), None)
        else:
            levels = await self.logic.card_levels(code)
            series = AchievementSeries(tuple(sorted(levels, key=lambda level: level.threshold))) if levels else None
        return Answer(
            content=None if series else self.text.unavailable,
            embed=self.text.card(series) if series else None,
            view=self.IKB.card(page, show_all), ephemeral=True,
        )

    async def showcase(self, page: int = 0, notice: str | None = None, selected: str | None = None):
        parameter = await self.logic.showcase_setting()
        entries = await self.logic.collection()
        earned = {entry.code: entry for entry in entries if entry.earned_at is not None}
        codes = list(parameter.value)
        maximum = parameter.max_items if parameter.max_items is not None else parameter.max_length
        options = sorted((entry for code, entry in earned.items() if code not in codes), key=lambda entry: entry.code)
        count = (len(options) + self.PAGE_SIZE - 1) // self.PAGE_SIZE
        page = min(max(page, 0), max(count - 1, 0))
        visible = options[page * self.PAGE_SIZE:(page + 1) * self.PAGE_SIZE]
        selected = selected if selected in codes else None
        return Answer(
            embed=self.text.showcase(codes, earned, maximum, notice, selected),
            view=self.IKB.showcase(codes, earned, visible, page, count, maximum, selected),
            ephemeral=True,
        )

    async def change_showcase(self, action: str, code: str, expected: tuple[str, ...], page: int = 0):
        if self.logic.user_id is None:
            raise CoreError('Не удалось определить аккаунт OldNeal')
        try:
            async with asyncio.timeout(100):
                async with self.logic.store.user.showcase_lock(self.logic.user_id):
                    return await self._change_showcase_locked(action, code, expected, page)
        except LockError:
            raise CoreError('Витрина сейчас изменяется. Попробуйте ещё раз.') from None
        except RedisError:
            raise CoreError('Не удалось заблокировать витрину. Попробуйте ещё раз.') from None
        except TimeoutError:
            raise CoreError('Не удалось обновить витрину вовремя. Откройте её заново.') from None

    async def _change_showcase_locked(self, action: str, code: str, expected: tuple[str, ...], page: int = 0):
        parameter = await self.logic.showcase_setting()
        codes = list(parameter.value)
        if tuple(codes) != expected:
            return await self.showcase(page, self.text.showcase_changed)
        if action == 'add':
            maximum = parameter.max_items if parameter.max_items is not None else parameter.max_length
            earned = {entry.code for entry in await self.logic.collection() if entry.earned_at is not None}
            if code not in earned or code in codes or (maximum is not None and len(codes) >= maximum):
                return await self.showcase(page, self.text.showcase_unavailable)
            codes.append(code)
        elif action in {'remove', 'up', 'down'} and code in codes:
            index = codes.index(code)
            if action == 'remove':
                codes.pop(index)
            elif action == 'up' and index > 0:
                codes[index - 1], codes[index] = codes[index], codes[index - 1]
            elif action == 'down' and index < len(codes) - 1:
                codes[index], codes[index + 1] = codes[index + 1], codes[index]
        else:
            return await self.showcase(page, self.text.showcase_changed)
        await self.logic.save_showcase(codes)
        return await self.showcase(page, selected=code if action != 'remove' else None)
