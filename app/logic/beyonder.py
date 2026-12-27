from datetime import datetime, timedelta

from app.exception.beyonder import BeyonderActorNotFoundError, BeyonderDiscordUserNotFoundError
from app.logic.base import BaseLogic
from app.logic.utils import class_decor


@class_decor
class BeyonderLogic(BaseLogic):
    def actor_id(self) -> int:
        if self.user_id is None:
            raise BeyonderActorNotFoundError()
        return self.user_id

    async def resolve_target(self, discord_id: int | None, oldneal_id: int | None) -> int:
        actor = self.actor_id()
        if discord_id is None:
            return oldneal_id if oldneal_id is not None else actor
        if discord_id == self.ds_id:
            return actor
        user_id = await self.store.user.get_user_id_by_ds_id(discord_id)
        if user_id is None:
            raise BeyonderDiscordUserNotFoundError()
        return user_id

    async def info(self, user_id: int):
        return await self.client.beyonder_info(headers={'user_id': str(user_id)})

    async def meditate(self, points: int):
        self.actor_id()
        return await self.client.beyonder_meditate(points=points)

    async def promotion_paths(self, query):
        if query:
            return await self.client.search_path(query, page=0, per_page=100)
        return await self.client.get_paths()

    async def path(self, name: str):
        return await self.client.get_path(name=name)

    async def ga(self, ga_id: int):
        return await self.client.get_ga(id=ga_id)

    def mutation_headers(self, admin: bool) -> dict[str, str]:
        self.actor_id()
        return {'is_admin': str(admin).lower()}

    async def drink(self, user_id: int, path_name: str, admin: bool, seq: int | None = None):
        return await self.client.beyonder_drink(
            purpose_user_id=user_id, path_name=path_name, headers=self.mutation_headers(admin), **({'seq': seq} if seq is not None else {}),
        )

    async def promotion_preview(self, user_id: int, path_name: str, seq: int | None = None, admin: bool = False):
        return await self.client.beyonder_promotion_preview(
            path_name=path_name, seq=seq, headers={'user_id': str(user_id), 'is_admin': str(admin).lower()},
        )

    async def upseq(self, user_id: int, path_name: str, admin: bool, seq: int | None = None):
        return await self.client.beyonder_upseq(
            purpose_user_id=user_id, path_name=path_name, headers=self.mutation_headers(admin), **({'seq': seq} if seq is not None else {}),
        )

    async def downseq(self, user_id: int, path_name: str | None, admin: bool, seq: int | None = None):
        return await self.client.beyonder_dowseq(
            purpose_user_id=user_id, path_name=path_name, headers=self.mutation_headers(admin), **({'seq': seq} if seq is not None else {}),
        )

    async def kill(self, user_id: int, admin: bool):
        return await self.client.beyonder_kill(
            purpose_user_id=user_id, headers=self.mutation_headers(admin),
        )

    async def time_info(self, user_id: int, *, to_raise: bool = False):
        return await self.client.beyonder_time_info(
            to_raise=to_raise, headers={'user_id': str(user_id)},
        )

    async def time_redact(self, user_id: int, duration: timedelta, admin: bool):
        seconds = duration.total_seconds()
        return await self.client.beyonder_time_redact(
            seconds=abs(seconds), operator='-' if seconds < 0 else '+',
            purpose_user_id=user_id, headers=self.mutation_headers(admin),
        )

    async def time_replace(self, user_id: int, date: datetime, admin: bool):
        return await self.client.beyonder_time_replace(
            date=date.isoformat(), purpose_user_id=user_id, headers=self.mutation_headers(admin),
        )

    async def history(self, user_id: int, page: int, per_page: int):
        return await self.client.advancement_history(user_id, page=page, per_page=per_page)

    async def restore_history(self):
        self.actor_id()
        return await self.client.advancement_restore()

    async def study(self, points: int):
        self.actor_id()
        return await self.client.beyonder_study_method_action(points=points)

    async def list(self, path_id: int, page: int):
        return await self.client.beyonder_list(path_id, page=page, per_page=5)
