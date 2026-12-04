from re import fullmatch
from json import loads
from app.core.schemas import AccountLinkResponse
from app.ds.text.base import BaseText


class AccountLinkText(BaseText):
    TITLE = BaseText.md('🔗 Привязка аккаунта').bold()

    @classmethod
    def instructions(cls, ds_id: int) -> str:
        return (
            f'{cls.TITLE}\n\n'
            'Чтобы начать из Discord, нажмите «Привязать аккаунт» и введите Telegram ID.\n'
            f'Чтобы начать из Telegram, отправьте боту /link и укажите ваш Discord ID {cls.md(str(ds_id)).code()}.\n\n'
            f'Уже есть заявка? Откройте её через {cls.md("/link request_id:<ID заявки>").code()}.'
        )

    @classmethod
    def settings(cls) -> str:
        return cls.md('⚙️ Настройки аккаунта').bold()

    @classmethod
    def status(cls, result: AccountLinkResponse) -> str:
        request_command = cls.md(f'/link request_id:{result.request_id}').code()
        if result.status == 'delivering':
            platform = 'Telegram' if result.initiator_platform == 'discord' else 'Discord'
            content = (
                f'⌛ Отправляем код в личные сообщения в {platform}\n'
                f'Проверьте статус кнопкой «Обновить статус» или через {request_command}.'
            )
        elif result.status == 'pending':
            content = f'⌛ Ожидается согласие получателя\n\n⚠️ {cls.warning(result)}'
            if result.initiator_platform == 'discord':
                content += (
                    '\n\nПосле подтверждения в Telegram откройте '
                    f'{request_command} в Discord и введите код из Telegram.'
                )

        elif result.status == 'telegram_confirmed':
            content = (
                '✅ Заявка подтверждена в Telegram\n\n'
                f'⚠️ {cls.warning(result)}\n\n🔑 Введите код из сообщения бота в Telegram.'
            )

        elif result.status == 'discord_confirmed':
            content = '✅ Заявка подтверждена в Discord\n🔑 Введите одноразовый код в Telegram-боте OldNeal.'
        elif result.status == 'completed':
            content = '✅ Аккаунты Discord и Telegram привязаны'
        elif result.status in {'cancelled', 'declined', 'delivery_failed'}:
            content = {
                'cancelled': '❌ Заявка отменена',
                'declined': '❌ Заявка отклонена',
                'delivery_failed': '❌ Бот не смог отправить код в личные сообщения',
            }[result.status]
        elif result.status == 'locked':
            content = '❌ Попытки ввода кода закончились. Создайте новую заявку через /link.'
        else:
            content = 'ℹ️ Заявку пока нельзя подтвердить. Попробуйте позже.'

        return f'{cls.TITLE}\n\n{content}'

    @staticmethod
    def deletion_warning(initiator_platform: str, initiator_user_id: int, recipient_user_id: int) -> str:
        initiator, recipient = ('Telegram', 'Discord') if initiator_platform == 'telegram' else ('Discord', 'Telegram')
        return (
            f'После обоих подтверждений аккаунт OldNeal №{recipient_user_id} ({recipient}) '
            'будет удалён вместе с игровыми данными и потеряет прежние привязки. '
            f'{recipient} будет перенесён в аккаунт OldNeal №{initiator_user_id} ({initiator}).'
        )

    @classmethod
    def warning(cls, request: AccountLinkResponse) -> str:
        if request.initiator_user_id is None or request.recipient_user_id is None:
            return request.warning or 'Прежний аккаунт будет удалён вместе с игровыми данными.'
        return cls.deletion_warning(request.initiator_platform, request.initiator_user_id, request.recipient_user_id)

    @classmethod
    def invitation(cls, payload: dict[str, str]) -> str:
        if 'data' not in payload:
            return payload['text']
        data = loads(payload['data'])
        username = data.get('telegram_username')
        if username and fullmatch(r'[A-Za-z0-9_]+', username):
            profile = f'https://t.me/{username}'
        else:
            profile = f'tg://user?id={data["initiator_platform_id"]}'
        warning = cls.deletion_warning(
            data['initiator_platform'], data['initiator_user_id'], data['recipient_user_id'],
        )
        return (
            f'{cls.TITLE}\n\n'
            f'👤 Профиль в Telegram: {profile}\n\n'
            f'⚠️ {warning}\n\n'
            f'🏷 Заявка: {cls.md(str(data["request_id"])).code()}\n'
            f'🔑 Одноразовый код: {cls.md(str(data["code"])).code()}\n\n'
            'Подтвердите заявку в Discord, затем введите код в Telegram. '
            'Передавайте код, только если сами начали привязку.'
        )
