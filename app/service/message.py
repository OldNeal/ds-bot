import asyncio
from hashlib import sha256
from time import time

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from discord import AllowedMentions, Bot, Forbidden, NotFound
from redis.exceptions import LockError, LockNotOwnedError

from app.ds.text.account_link import AccountLinkText
from app.ds.text.message import MessageText
from app.logging.base import botlog
from app.redis.store import store
from config import bot, scheduler


class MessageSender:
    job_id = 'discord_message_sender'

    def __init__(self, bot: Bot = bot, scheduler: AsyncIOScheduler = scheduler):
        self.bot = bot
        self.client = store.client
        self.scheduler = scheduler

    def start(self) -> None:
        self.scheduler.add_job(
            self.send_pending,
            trigger='interval',
            minutes=1,
            id=self.job_id,
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

    @staticmethod
    def notification_text(kind: str, payload: dict[str, str]) -> str:
        if kind == 'achievement':
            return MessageText.achievement(payload)
        if kind == 'limit-exhausted':
            return MessageText.limit_exhausted(payload)
        if kind == 'get-activity-point':
            return MessageText.activity_points(int(payload['points']), payload['reason'])
        group, _, action = kind.partition(':')
        if group == 'madness':
            return MessageText.madness(action, payload)
        if group == 'organ':
            return MessageText.organ(action, payload)
        if group == 'item' and action == 'letter':
            return MessageText.item_letter(payload)
        if group == 'item' and action == 'transfer':
            return MessageText.item_transfer(payload)
        if group == 'item' and action in {'give', 'take'}:
            return MessageText.item(
                action, int(payload['item_id']), int(payload['quantity']),
                int(payload['remaining']), payload.get('item_name'), payload.get('item_emodzi'),
            )
        raise ValueError(f'Неизвестный тип уведомления: {kind}')

    async def send_pending(self):
        if not self.bot.is_ready():
            return
        batches = {}
        now = int(time())
        async for key in self.client.scan_iter(match='message:discord:notify:*', _type='hash'):
            lock = self.client.lock(f'{key}:lock', timeout=120)
            if not await lock.acquire(blocking=False):
                continue
            try:
                payload = await self.client.hgetall(key)
                if not payload:
                    continue
                due = payload.get('batch_due_at')
                if due:
                    if int(due) <= now:
                        batches.setdefault(payload['ds_id'], {})[key] = payload
                    continue
                await self.send_one(key, payload)
            except Exception:
                botlog.logger.exception('Не удалось обработать уведомление Discord', key=key)
            finally:
                try:
                    await lock.release()
                except LockNotOwnedError:
                    botlog.logger.warning('Истёк срок блокировки уведомления Discord', key=key)

        for ds_id, entries in batches.items():
            lock = self.client.lock(f'message:discord:batch:{ds_id}:lock', timeout=120)
            try:
                if not await lock.acquire(blocking=False):
                    continue
                try:
                    pending = sorted(
                        [(key, payload) for key, payload in entries.items()
                         if await self.client.hgetall(key) == payload],
                        key=lambda entry: (int(entry[1]['queued_at']), entry[0]),
                    )
                    await self.send_batch(int(ds_id), pending)
                finally:
                    await lock.release()
            except LockError:
                continue
            except Exception:
                botlog.logger.exception('Не удалось отправить пакет Discord-уведомлений', ds_id=ds_id)

    async def send_batch(self, ds_id: int, entries: list[tuple[str, dict[str, str]]]) -> None:
        header = MessageText.BATCH_HEADER
        text = header
        pending = []
        for key, payload in entries:
            kind = key.removeprefix('message:discord:notify:').rsplit(':', 1)[0]
            try:
                event_text = self.notification_text(kind, payload)
            except (KeyError, ValueError):
                botlog.logger.exception('Не удалось подготовить Discord-уведомление', key=key)
                continue
            if len(event_text) + len(header) + 2 > 2000:
                if pending:
                    await self.deliver_batch(ds_id, text, pending)
                    text, pending = header, []
                await self.send_one(key, payload)
                continue
            if len(text) + len(event_text) + 2 > 2000:
                await self.deliver_batch(ds_id, text, pending)
                text, pending = header, []
            text += '\n\n' + event_text
            pending.append((key, payload))
        if pending:
            await self.deliver_batch(ds_id, text, pending)

    async def deliver_batch(self, ds_id: int, text: str, entries: list[tuple[str, dict[str, str]]]) -> None:
        keys = [key for key, _ in entries]
        nonce = sha256('\n'.join(keys).encode()).hexdigest()[:25]
        try:
            recipient = self.bot.get_user(ds_id) or await self.bot.fetch_user(ds_id)
            await recipient.send(text, allowed_mentions=AllowedMentions.none(), nonce=nonce, enforce_nonce=True)
        except (Forbidden, NotFound) as error:
            reason = 'forbidden' if isinstance(error, Forbidden) else 'not_found'
            for key, payload in entries:
                await self.fallback(key, payload, reason)
        else:
            await self.client.delete(*keys)

    async def send_one(self, key: str, payload: dict[str, str]):
        _, _, event = key.partition('message:discord:notify:')
        kind, _, event_id = event.rpartition(':')
        if kind == 'account-link':
            await self.send_account_link(key, event_id, payload)
            return
        pending_key = None
        if kind == 'organ:invite':
            pending_key = f"organ:invitation:{payload['invitation_id']}"
        elif kind == 'organ:application_created':
            pending_key = f"organ:application:{payload['application_id']}"
        if pending_key and not await self.client.exists(pending_key):
            await self.client.delete(key)
            return
        text = self.notification_text(kind, payload)
        try:
            ds_id = int(payload['ds_id'])
            recipient = self.bot.get_user(ds_id) or await self.bot.fetch_user(ds_id)
            for index, chunk in enumerate(MessageText.chunks(text)):
                nonce = event_id[:25] if index == 0 else f'{event_id[:20]}:{index}'
                await recipient.send(chunk, allowed_mentions=AllowedMentions.none(),
                                     nonce=nonce, enforce_nonce=True)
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
        if payload.get('telegram_queued') == '1':
            await self.client.delete(key)
            return
        telegram_payload = {**payload, 'discord_error': reason}
        telegram_payload.pop('ds_id')
        async with self.client.pipeline() as pipe:
            if 'tg_id' in payload:
                telegram_key = key.replace('message:discord:', 'message:telegram:', 1) + ':fallback'
                pipe.hset(telegram_key, mapping=telegram_payload)
                if expires_at_ms := payload.get('expires_at_ms'):
                    pipe.pexpireat(telegram_key, int(expires_at_ms))
            else:
                botlog.logger.warning('Не удалось доставить уведомление Discord', key=key, reason=reason)
            pipe.delete(key)
            await pipe.execute()


message_sender = MessageSender()
