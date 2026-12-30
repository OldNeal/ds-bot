import os
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from discord import Intents
from dotenv import load_dotenv
from pathlib import Path
from urllib.parse import urljoin
from discord import Bot
from app.ds.context import DiscordBot

load_dotenv(Path(__file__).parent / '.env')

class Settings:
    core_url = os.getenv('core_url')
    card_url = os.getenv('card_url', 'http://127.0.0.1:8010')

    bot_token = os.getenv('bot_token')
    dev_bot_token = os.getenv('dev_bot_token', bot_token)
    _is_dev = os.getenv('is_dev', 'f')

    admins = [int(x) for x in os.getenv('admins').split(',')]
    owner = int(os.getenv('owner'))
    _test_server_id = os.getenv('test_server_id', '').strip()
    test_server_id = int(_test_server_id) if _test_server_id else None
    item_admin_user_ids = frozenset(
        int(value) for value in os.getenv('item_admin_user_ids', '').split(',') if value.strip()
    )

    _use_proxy = os.getenv('use_proxy', 'f')
    proxy_url = os.getenv('proxy_url')

    _use_redis = os.getenv('use_redis', 'f')
    redis_url = os.getenv('redis_url')
    state_ttl = int(os.getenv('state_ttl', 60*60*24))
    data_ttl = int(os.getenv('data_ttl', 60*60*24))

    redis_host = os.getenv('redis_host', '127.0.0.1')
    redis_port = int(os.getenv('redis_port', 6379))
    redis_password = os.getenv('redis_password')

    telegram_bridge_source_id = int(os.getenv('telegram_bridge_source_id') or '0')
    telegram_bridge_target_id = int(os.getenv('telegram_bridge_target_id') or '0')

    docs_url = os.getenv('docs_url') or 'https://oldneal.github.io/docs/'
    news_url = os.getenv('news_url') or 'https://t.me/oldneal'
    privacy_url = urljoin(docs_url.rstrip('/') + '/', os.getenv('privacy_url') or 'documents/privacy/')
    terms_url = urljoin(docs_url.rstrip('/') + '/', os.getenv('terms_url') or 'documents/terms/')

    log_files_path = os.getenv('log_files_path', 'logs/')

    throttling_default_max=int(os.getenv('throttling_default_max', 25))
    throttling_default_per_seconds=int(os.getenv('throttling_default_per_seconds', 60))
    debounce_default_window=int(os.getenv('debounce_default_window', 2))

    info: dict = {}

    @property
    def is_dev(self):
        return True if self._is_dev in ['t', 'true', '1'] else False

    @property
    def token(self):
        return self.dev_bot_token if self.is_dev else self.bot_token

    @property
    def use_proxy(self):
        return True if self._use_proxy in ['t', 'true', '1'] else False

    @property
    def use_redis(self):
        return True if self._use_redis in ['t', 'true', '1'] else False

    @property
    def bot(self) -> Bot:
        return self.info.get('main')


settings = Settings()
scheduler = AsyncIOScheduler()

intents = Intents.default()
intents.message_content = True  # Критически важно!

bot = DiscordBot(
    command_prefix=['!'],
    intents=intents,
    default_member_permissions=None,
    proxy=settings.proxy_url if settings.use_proxy else None
    )
