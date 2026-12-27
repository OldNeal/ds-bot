from clientele import api as clientele_api

from config import settings


class Config(clientele_api.BaseConfig):
    base_url: str = settings.card_url
    headers: dict[str, str] = {'platform': 'discord', 'Accept': 'image/png'}
    timeout: float = 10.0
