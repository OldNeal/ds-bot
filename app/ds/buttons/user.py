from app.ds.buttons.base import BaseIKB


class UserIKB(BaseIKB):
    def profile(self, user, platform, list_context):
        from app.ds.view.user import UserProfileView

        return UserProfileView(
            self.service_cls, self.ds_id, user=user, platform=platform, list_context=list_context,
        )

    def users(self, data, criteria):
        from app.ds.view.user import UsersView

        return UsersView(self.service_cls, self.ds_id, data=data, criteria=criteria)

    def confirm_delete(self, user_id, platform, list_context):
        from app.ds.view.user import ConfirmAccountDeleteView

        return ConfirmAccountDeleteView(
            self.service_cls, self.ds_id, user_id=user_id, platform=platform, list_context=list_context,
        )

    def settings(self, snapshot):
        from app.ds.view.user import UserSettingsView

        return UserSettingsView(self.service_cls, self.ds_id, snapshot=snapshot)
