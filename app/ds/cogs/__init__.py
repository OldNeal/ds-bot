from .achievement import AchievementCog
from .buff_admin import BuffAdminCog
from .chat import ChatCog
from .history_edit import HistoryEditCog
from .llm_chat import LLMChatCog
from .news_paper import NewsPaperCog
from .organ import OrganCog
from .promocode_admin import PromoCodeAdminCog
from .question import QuestionCog
from .buff import BuffCog
from .account_link import AccountLinkCog
from .activity import ActivityCog
from .base import MainCog
from .beyonder import BeyonderCog
from .help import HelpCog
from .info import InfoCog
from .items import ItemCog
from .menu import MenuCog
from .promocode import PromoCodeCog
from .ping import PingCog
from .shop import ShopCog
from .stats import StatsCog
from .user import UserCog
from .voice_activity import VoiceActivityCog
from .wiki import WikiCog

cogs = [
    BuffAdminCog, ChatCog, HistoryEditCog, LLMChatCog, PromoCodeAdminCog, QuestionCog, NewsPaperCog, OrganCog,
    AchievementCog, BuffCog, MainCog, WikiCog, InfoCog, AccountLinkCog, BeyonderCog, ItemCog, UserCog,
    MenuCog, HelpCog, ShopCog, StatsCog, ActivityCog, VoiceActivityCog, PromoCodeCog, PingCog,
]
