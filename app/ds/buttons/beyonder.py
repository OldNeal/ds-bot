from app.core.schemas import AnswerBeyonderInfo, AnswerBeyonderList, AnswerGAFullInfo, AnswerPathFullInfo
from app.ds.buttons.base import BaseIKB
from app.ds.text.beyonder import BeyonderText
from app.ds.view.beyonder import (
    BeyonderCardLinkView,
    BeyonderCardView,
    BeyonderHistoryView,
    BeyonderKillView,
    BeyonderListView,
    BeyonderMeditationView,
    BeyonderMeditationConfirmView,
    PromotionPathsView,
    BeyonderTimeView,
    BeyonderUpseqView,
)


class BeyonderIKB(BaseIKB):
    def meditation(self, user_id, points=None):
        if points is None:
            return BeyonderMeditationView(self.service_cls, self.ds_id, user_id=user_id)
        return BeyonderMeditationConfirmView(self.service_cls, self.ds_id, user_id=user_id, points=points)

    def promotion_paths(self, **kwargs):
        return PromotionPathsView(self.service_cls, self.ds_id, **kwargs)

    def card_link(self, user_id: int, list_context=None) -> BeyonderCardLinkView:
        return BeyonderCardLinkView(
            service_cls=self.service_cls, ds_id=self.ds_id, user_id=user_id,
            list_context=list_context, label='Карточка потустороннего', emoji='🔮', row=0,
        )

    def card_return(self, user_id: int, list_context=None) -> BeyonderCardLinkView:
        return BeyonderCardLinkView(
            service_cls=self.service_cls, ds_id=self.ds_id, user_id=user_id, list_context=list_context,
        )

    def card(self, data: AnswerBeyonderInfo, user_id: int, own_card: bool, list_context) -> BeyonderCardView:
        return BeyonderCardView(
            service_cls=self.service_cls, ds_id=self.ds_id,
            data=data, user_id=user_id, own_card=own_card, list_context=list_context,
        )

    def history(self, user_id: int, list_context, show_restore: bool, page: int, max_page: int) -> BeyonderHistoryView:
        return BeyonderHistoryView(
            service_cls=self.service_cls, ds_id=self.ds_id,
            user_id=user_id, list_context=list_context, show_restore=show_restore, page=page, max_page=max_page,
        )

    def upseq(self, user_id: int, path: AnswerPathFullInfo, ga: AnswerGAFullInfo, admin: bool, seq=None) -> BeyonderUpseqView:
        paths = {item.path_id: item.name for item in ga.paths if item.path_id != path.path_id}
        alternatives = [name for _, name in sorted(paths.items())]
        return BeyonderUpseqView(
            service_cls=self.service_cls, ds_id=self.ds_id,
            user_id=user_id, choices=[path.name, *[name for name in alternatives if name != path.name][:24]], admin=admin,
            neighbors=[item.name for item in ga.paths], seq=seq,
        )

    def kill(self, user_id: int, admin: bool) -> BeyonderKillView:
        return BeyonderKillView(service_cls=self.service_cls, ds_id=self.ds_id, user_id=user_id, admin=admin)

    def time(self, user_id: int, list_context, can_advance: bool) -> BeyonderTimeView:
        return BeyonderTimeView(
            service_cls=self.service_cls, ds_id=self.ds_id,
            user_id=user_id, list_context=list_context, can_advance=can_advance,
        )

    def list(
        self, data: AnswerBeyonderList, path_id: int, source_user_id: int | None, wiki_context,
        page: int, max_page: int,
    ) -> BeyonderListView:
        entries = ([data.ga] if data.ga and page == 0 else []) + data.beyonders
        labels = {}
        for record in entries:
            user = record.purpose or record.user
            seq = record.beyonder.seq if record.beyonder else None
            rank = str(seq) if seq is not None and seq >= 0 else '🏵'
            labels[user.user_id] = f'{rank} — {BeyonderText.user_name(user)}'
        return BeyonderListView(
            service_cls=self.service_cls, ds_id=self.ds_id,
            options=[(label, user_id) for user_id, label in labels.items()],
            path_id=path_id, source_user_id=source_user_id, wiki_context=wiki_context,
            page=page, max_page=max_page,
        )
