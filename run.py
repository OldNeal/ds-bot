import asyncio

from config import bot, settings
from app.logic.base import BaseLogic as logic
from app.logging.base import global_botlog as botlog
from app.redis.store import store
from app.service.message import MessageSender


async def deliver_notifications():
    await bot.wait_until_ready()
    sender = MessageSender(bot)
    while True:
        try:
            if bot.is_ready():
                await sender.send_pending()
        except Exception:
            botlog.logger.exception('Не удалось прочитать очередь уведомлений Discord')
        await asyncio.sleep(60)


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
        async with asyncio.TaskGroup() as tasks:
            sender_task = tasks.create_task(deliver_notifications())
            try:
                await bot.start(settings.token)
            finally:
                sender_task.cancel()
    except Exception as e:
        botlog.logger.critical(e)
    finally:
        await store.close()
        botlog.stop()

if __name__ == "__main__": 
    try:
        asyncio.run(main())
    except RuntimeError as e:
        botlog.stop()
    

