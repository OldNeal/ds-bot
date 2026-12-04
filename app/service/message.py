import asyncio

from discord import AllowedMentions, Bot, Forbidden, NotFound
from redis.exceptions import LockError, LockNotOwnedError

from app.ds.text.account_link import AccountLinkText
from app.ds.text.message import MessageText
from app.logging.base import botlog
from app.redis.store import store


class MessageSender:
    def __init__(self, bot: Bot):
        self.bot = bot
        self.client = store.client

    @staticmethod
    def notification_text(kind: str, payload: dict[str, str]) -> str:
        if kind == 'get-activity-point':
            return MessageText.activity_points(int(payload['points']), payload['reason'])
        group, _, action = kind.partition(':')
        if group == 'organ':
            return MessageText.organ(action, payload)
        if group == 'item' and action == 'transfer':
            return MessageText.item_transfer(payload)
        if group == 'item' and action in {'give', 'take'}:
            return MessageText.item(
                action, int(payload['item_id']), int(payload['quantity']),
                int(payload['remaining']), payload.get('item_name'), payload.get('item_emodzi'),
            )
        raise ValueError(f'Неизвестный тип уведомления: {kind}')

    async def send_pending(self):
        async for key in self.client.scan_iter(match='message:discord:notify:*', _type='hash'):
            lock = self.client.lock(f'{key}:lock', timeout=120)
            if not await lock.acquire(blocking=False):
                continue
            try:
                payload = await self.client.hgetall(key)
                if payload:
                    await self.send_one(key, payload)
            except Exception:
                botlog.logger.exception('Не удалось обработать уведомление Discord', key=key)
            finally:
                try:
                    await lock.release()
                except LockNotOwnedError:
                    botlog.logger.warning('Истёк срок блокировки уведомления Discord', key=key)

    async def send_one(self, key: str, payload: dict[str, str]):
        _, _, event = key.partition('message:discord:notify:')
        kind, _, event_id = event.rpartition(':')
        if kind == 'account-link':
            await self.send_account_link(key, event_id, payload)
            return
        text = self.notification_text(kind, payload)
        try:
            ds_id = int(payload['ds_id'])
            recipient = self.bot.get_user(ds_id) or await self.bot.fetch_user(ds_id)
            await recipient.send(text, allowed_mentions=AllowedMentions.none(),
                                 nonce=event_id[:25], enforce_nonce=True)
        except (Forbidden, NotFound) as error:
            reason = 'forbidden' if isinstance(error, Forbidden) else 'not_found'
            await self.fallback(key, payload, reason)
        else:
            await self.client.delete(key)

    async def send_account_link(self, key: str, event_id: str, payload: dict[str, str]) -> None:
        from app.ds.buttons.account_link import AccountLinkIKB
        from app.service.account_link import AccountLinkService

        try:
            async with store.account_link.lock(event_id):
                if not await self.client.exists(key):
                    return
                if not await store.account_link.awaiting_delivery(event_id):
                    await self.client.delete(key)
                    return
                ds_id = int(payload['ds_id'])
                view = AccountLinkIKB(AccountLinkService, ds_id).invitation(event_id)
                try:
                    async with asyncio.timeout(15):
                        recipient = self.bot.get_user(ds_id) or await self.bot.fetch_user(ds_id)
                        await recipient.send(
                            AccountLinkText.invitation(payload), view=view, allowed_mentions=AllowedMentions.none(),
                            nonce=event_id[:25], enforce_nonce=True,
                        )
                except (Forbidden, NotFound):
                    view.stop()
                    await store.account_link.mark_delivered(key, event_id, failed=True)
                except BaseException:
                    view.stop()
                    raise
                else:
                    await store.account_link.mark_delivered(key, event_id)
        except LockError:
            return

    async def fallback(self, key: str, payload: dict[str, str], reason: str):
        telegram_payload = {**payload, 'discord_error': reason}
        telegram_payload.pop('ds_id')
        async with self.client.pipeline() as pipe:
            if 'tg_id' in payload:
                telegram_key = key.replace('message:discord:', 'message:telegram:', 1)
                pipe.hset(f'{telegram_key}:fallback', mapping=telegram_payload)
            else:
                botlog.logger.warning('Не удалось доставить уведомление Discord', key=key, reason=reason)
            pipe.delete(key)
            await pipe.execute()
