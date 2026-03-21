from abc import ABC, abstractmethod
from typing import Optional
from safescore.models import ProviderReport, ScoreCategory

class BaseService(ABC):
    def __init__(self):
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    def check(self, target: str) -> ProviderReport:
        pass

    def get_category(self, score: int) -> ScoreCategory:
        if score >= 90:
            return ScoreCategory.SAFE
        elif score >= 70:
            return ScoreCategory.LOW_RISK
        elif score >= 50:
            return ScoreCategory.MODERATE_RISK
        else:
            return ScoreCategory.HIGH_RISK
