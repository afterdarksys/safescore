from .base import BaseService
from .google import GoogleSafeBrowsing
from .urlhaus import URLhaus
from .apivoid import APIVoid
from .mxtoolbox import MXToolbox
from .senderscore import SenderScore

ALL_SERVICES = [
    GoogleSafeBrowsing,
    URLhaus,
    APIVoid,
    MXToolbox,
    SenderScore,
]