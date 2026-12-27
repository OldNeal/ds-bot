import asyncio

from config import bot, settings, scheduler
from app.card.client import client as card_client
from app.logic.base import BaseLogic as logic
from app.logging.base import global_botlog as botlog
from app.redis.store import store
from app.service.message import message_sender
from app.service.telegram_bridge import mirror_telegram


@bot.event
async def on_ready():
    botlog.logger.log('BOT START', f'Бот запущен как {bot.user}')

@botlog.logger.catch(reraise=True)
async def main():
    bridge_task = None
    try:
        botlog.logger.info('Бот запускается')
        await logic.test_core_connect(True)
        await store.ping()
        bot.setup_cogs()
        settings.info['main'] = bot
        message_sender.start()
        if not scheduler.running:
            scheduler.start()
        if settings.telegram_bridge_source_id and settings.telegram_bridge_target_id:
            bridge_task = asyncio.create_task(mirror_telegram(
                bot, store.telegram_bridge,
                settings.telegram_bridge_source_id, settings.telegram_bridge_target_id,
            ))
        await bot.start(settings.token)
    except Exception:
        botlog.logger.opt(exception=True).critical('Ошибка запуска или работы бота')
    finally:
        if bridge_task is not None:
            bridge_task.cancel()
            await asyncio.gather(bridge_task, return_exceptions=True)
        if scheduler.running:
            scheduler.shutdown(wait=False)
            await asyncio.sleep(0)
        await card_client.aclose()
        await store.close()
        botlog.stop()

if __name__ == "__main__": 
    try:
        asyncio.run(main())
    except RuntimeError as e:
        botlog.stop()
    

