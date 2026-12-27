from app.ds.buttons.base import BaseIKB


class ItemIKB(BaseIKB):
    def action_catalog(self, actions, page, pages):
        from app.ds.view.action_use import ActionCatalogView

        return ActionCatalogView(self.service_cls, self.ds_id, actions=actions, page=page, pages=pages)

    def confirm_catalog(self, action, page, actor_id):
        from app.ds.view.action_use import ActionConfirmView

        return ActionConfirmView(self.service_cls, self.ds_id, action=action, page=page, actor_id=actor_id)

    def use_selection(self, **kwargs):
        from app.ds.view.item_use import ItemUseSelectionView

        return ItemUseSelectionView(self.service_cls, self.ds_id, **kwargs)

    def use_actions(self, **kwargs):
        from app.ds.view.item_use import ItemUseActionsView

        return ItemUseActionsView(self.service_cls, self.ds_id, **kwargs)

    def use_step(self, **kwargs):
        from app.ds.view.item_use import ItemUseStepView

        return ItemUseStepView(self.service_cls, self.ds_id, **kwargs)

    def item_list(self, **kwargs):
        from app.ds.view.items import ItemListView

        return ItemListView(self.service_cls, self.ds_id, **kwargs)

    def card(self, **kwargs):
        from app.ds.view.items import ItemCardView

        return ItemCardView(self.service_cls, self.ds_id, **kwargs)

    def action(self, **kwargs):
        from app.ds.view.items import ItemActionView

        return ItemActionView(self.service_cls, self.ds_id, **kwargs)

    def confirm(self, **kwargs):
        from app.ds.view.items import ItemConfirmView

        return ItemConfirmView(self.service_cls, self.ds_id, **kwargs)
