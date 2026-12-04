from .account_link import AccountLinkCog
from .base import MainCog
from .beyonder import BeyonderCog
from .help import HelpCog
from .info import InfoCog
from .items import ItemCog
from .menu import MenuCog
from .user import UserCog
from .wiki import WikiCog

cogs = [MainCog, WikiCog, InfoCog, AccountLinkCog, BeyonderCog, ItemCog, UserCog, MenuCog, HelpCog]
