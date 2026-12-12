import asyncio
import base64
import hashlib
import io
from collections import defaultdict

import discord
from redis.exceptions import RedisError

from app.ds.text.telegram_bridge import TEXT_CHUNK_SIZE, format_telegram, text_size
from app.logging.base import global_botlog as botlog


ALLOWED_MENTIONS = discord.AllowedMentions.none()
MAX_BATCH_BYTES = 20 * 1024 * 1024
ATTACHMENT_NOTICE = 'Часть вложений доступна по ссылке на оригинал.'


def split_text(text):
    remaining = TEXT_CHUNK_SIZE
    start = 0
    for index, character in enumerate(text):
        size = 2 if ord(character) > 0xFFFF else 1
        if size > remaining:
            yield text[start:index]
            remaining = TEXT_CHUNK_SIZE
            start = index
        remaining -= size
    if start < len(text):
        yield text[start:]


def render(posts):
    posts = sorted(posts.values(), key=lambda post: post['message_id'])
    text = []
    for post in posts:
        if not post['text']:
            continue
        if 'entities' in post:
            text.extend(format_telegram(post['text'], post['entities']))
        else:
            text.extend(split_text(post['text']))
    text.append(f"Оригинал в Telegram: <{posts[0]['url']}>")
    media = [post['media'] for post in posts if post.get('media')]
    if any(post.get('omitted') for post in posts):
        text.append(ATTACHMENT_NOTICE)

    batches = []
    batch = []
    size = 0
    for item in media:
        if batch and (len(batch) == 10 or size + item['size'] > MAX_BATCH_BYTES):
            batches.append(batch)
            batch, size = [], 0
        batch.append(item)
        size += item['size']
    if batch:
        batches.append(batch)

    chunks = []
    for section in text:
        if chunks and text_size(chunks[-1]) + 2 + text_size(section) <= TEXT_CHUNK_SIZE:
            chunks[-1] += f'\n\n{section}'
        else:
            chunks.append(section)
    return [
        (chunks[i] if i < len(chunks) else None, batches[i] if i < len(batches) else [])
        for i in range(max(len(chunks), len(batches)))
    ]


async def load_messages(channel, ids):
    messages = []
    for message_id in ids:
        try:
            messages.append(await channel.fetch_message(message_id) if message_id else None)
        except discord.NotFound:
            messages.append(None)
    return messages


async def publish_part(channel, current, previous, content, media, bridge_store, nonce):
    attachments = {item.filename: item for item in current.attachments} if current else {}
    keep, files = [], []
    missing = False
    try:
        for item in media:
            name = item['name']
            if name in attachments:
                keep.append(attachments[name])
                continue
            encoded = await bridge_store.client.get(item['key'])
            if encoded is not None:
                data = base64.b64decode(encoded)
            elif name in previous:
                try:
                    data = await previous[name].read()
                except discord.NotFound:
                    missing = True
                    continue
            else:
                missing = True
                continue
            files.append(discord.File(io.BytesIO(data), filename=name))

        if missing:
            content = f'{content}\n{ATTACHMENT_NOTICE}' if content else ATTACHMENT_NOTICE

        try:
            if current:
                return await current.edit(
                    content=content, attachments=keep, allowed_mentions=ALLOWED_MENTIONS,
                    **({'files': files} if files else {}),
                )
            return await channel.send(
                content, files=files, allowed_mentions=ALLOWED_MENTIONS,
                nonce=nonce, enforce_nonce=True, suppress=True,
            )
        except discord.HTTPException as error:
            if not files or (error.status != 413 and error.code != 40005):
                raise
            botlog.logger.warning('Discord отклонил размер вложения моста Telegram')
            if not missing:
                content = f'{content}\n{ATTACHMENT_NOTICE}' if content else ATTACHMENT_NOTICE
            if current:
                return await current.edit(
                    content=content, attachments=keep, allowed_mentions=ALLOWED_MENTIONS,
                )
            return await channel.send(
                content, allowed_mentions=ALLOWED_MENTIONS, nonce=nonce,
                enforce_nonce=True, suppress=True,
            )
    finally:
        for file in files:
            file.close()
            file.fp.close()


async def sync_post(channel, bridge_store, stream, key, events):
    posts, message_ids = await bridge_store.load(key)
    changed = False
    for _, post in events:
        part = str(post['message_id'])
        if part not in posts or post['revision'] > posts[part]['revision']:
            posts[part] = post
            changed = True

    if changed:
        messages = await load_messages(channel, message_ids)
        previous = {
            item.filename: item for message in messages if message for item in message.attachments
        }
        parts = render(posts)
        message_ids.extend([None] * max(0, len(parts) - len(message_ids)))
        for index, (content, media) in enumerate(parts):
            current = messages[index] if index < len(messages) else None
            nonce = hashlib.sha256(f'{key}:{index}'.encode()).hexdigest()[:24]
            published = await publish_part(
                channel, current, previous, content, media, bridge_store, nonce,
            )
            if message_ids[index] != published.id:
                message_ids[index] = published.id
                await bridge_store.save_messages(key, message_ids)
        for old in messages[len(parts):]:
            if old:
                try:
                    await old.delete()
                except discord.NotFound:
                    pass
        await bridge_store.save_messages(key, message_ids[:len(parts)])

    await bridge_store.complete(stream, key, posts, [entry_id for entry_id, _ in events])


async def mirror_telegram(bot, bridge_store, source_id, target_id):
    stream = bridge_store.stream(source_id)
    while True:
        await bot.wait_until_ready()
        try:
            events = await bridge_store.read(stream)
            if not events:
                continue
            if any(post.get('album_id') for _, post in events):
                await asyncio.sleep(2)
                events.extend(await bridge_store.read(stream, events[-1][0], block=None))
            channel = bot.get_channel(target_id) or await bot.fetch_channel(target_id)
            grouped = defaultdict(list)
            for entry_id, post in events:
                post_id = f"album:{post['album_id']}" if post.get('album_id') else post['message_id']
                grouped[post_id].append((entry_id, post))
            for post_id, post_events in grouped.items():
                key = bridge_store.post_key(source_id, target_id, post_id)
                await sync_post(channel, bridge_store, stream, key, post_events)
        except (discord.DiscordException, RedisError, OSError) as error:
            botlog.logger.warning('Ошибка моста Telegram → Discord, повтор через 5 секунд: {}', error)
            await asyncio.sleep(5)
        except Exception:
            botlog.logger.exception('Неожиданная ошибка моста Telegram → Discord, повтор через 5 секунд')
            await asyncio.sleep(5)
