from app.ds.buttons.stats import StatsIKB
from app.ds.text.stats import StatsText
from app.logic.stats import StatsLogic
from app.service.main import BotService
from app.validate.ds import Answer
from app.validate.stats import LeaderboardKind


class StatsService(BotService):
    logic_class: type[StatsLogic] = StatsLogic
    logic: StatsLogic
    text: type[StatsText] = StatsText
    ikb_cls = StatsIKB
    IKB: StatsIKB

    async def all(self, value=None):
        if value and value.strip():
            return await self.paths(value.strip(), 0)
        data = await self.logic.all()
        return Answer(embed=self.text.all(data), view=self.IKB.all(), ephemeral=True)

    async def leaderboard(self, kind: LeaderboardKind | None = None):
        if kind is None:
            return Answer(content=self.text.leaderboards, view=self.IKB.leaderboards(), ephemeral=True)
        data = await self.logic.leaderboard(kind)
        return Answer(embed=self.text.leaderboard(kind, data), view=self.IKB.leaderboard(), ephemeral=True)

    def sequences(self):
        return Answer(content=self.text.sequences, view=self.IKB.sequences(), ephemeral=True)

    async def sequence_beyonders(self, sequence, page=0):
        data = await self.logic.sequence_beyonders(sequence, page)
        page = data.page.number
        max_page = max(1, data.page.max)
        return Answer(embed=self.text.sequence_beyonders(sequence, data),
                      view=self.IKB.sequence_beyonders(sequence, data.beyonders, page, max_page), ephemeral=True)

    async def beyonder_card(self, user_id, sequence, page):
        from app.service.beyonder import BeyonderService

        service = BeyonderService(self.user, self.guild, user_id=self.logic.user_id, request_id=self.request_id)
        context = (None, None, ('stats_sequence', {'sequence': sequence}), page)
        return await service.info(user_id, context)

    async def paths(self, value, page=0):
        data = await self.logic.search_path(value, page=page)
        page = data.page.number if data.page else 0
        max_page = max(1, data.page.max if data.page else 1)
        return Answer(
            content=self.text.search(value, data.count, page, max_page),
            view=self.IKB.paths(value, data.paths or [], page, max_page), ephemeral=True,
        )

    async def path_beyonders(self, path_id, value, page):
        from app.service.beyonder import BeyonderService

        service = BeyonderService(self.user, self.guild, user_id=self.logic.user_id, request_id=self.request_id)
        return await service.list(path_id, None, ('stats_paths', {'value': value, 'page': page}), 0)

    def menu(self):
        from app.service.menu import MenuService

        return MenuService(self.user, self.guild, user_id=self.logic.user_id, request_id=self.request_id).menu()
