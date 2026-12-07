import asyncio

from config import bot, settings, scheduler
from app.logic.base import BaseLogic as logic
from app.logging.base import global_botlog as botlog
from app.redis.store import store
from app.service.message import message_sender


@bot.event
async def on_ready():
    botlog.logger.log('BOT START', f'Бот запущен как {bot.user}')

@botlog.logger.catch(reraise=True)
async def main():
    try:
        botlog.logger.info('Бот запускается')
        await logic.test_core_connect(True)
        await store.ping()
        bot.setup_cogs()
        settings.info['main'] = bot
        message_sender.start()
        if not scheduler.running:
            scheduler.start()
        await bot.start(settings.token)
    except Exception as e:
        botlog.logger.critical(e)
    finally:
        if scheduler.running:
            scheduler.shutdown(wait=False)
            await asyncio.sleep(0)
        await store.close()
        botlog.stop()

if __name__ == "__main__": 
    try:
        asyncio.run(main())
    except RuntimeError as e:
        botlog.stop()
    

