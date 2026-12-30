import os
from abc import ABC, abstractmethod
from ipaddress import ip_address
from urllib.parse import urlsplit

import requests

from safescore.models import ProviderReport, ProviderStatus, ScoreCategory


def as_url(target: str) -> str:
    if "://" in target:
        return target
    try:
        if ip_address(target).version == 6:
            target = f"[{target}]"
    except ValueError:
        pass
    return f"https://{target}"


def hostname(target: str) -> str:
    host = urlsplit(as_url(target)).hostname
    if not host or host in (".", ".."):
        raise ValueError("Invalid host")
    return host


class BaseService(ABC):
    name: str
    key_env: str
    timeout = 10

    @abstractmethod
    def lookup(self, target: str, key: str):
        """Return the raw provider response and normalized score."""

    def check(self, target: str) -> ProviderReport:
        key = os.getenv(self.key_env)
        if not key:
            return self.failure(ProviderStatus.INACTIVE, "Missing API Key")
        try:
            data, score = self.lookup(target, key)
            if type(score) is not int or not 0 <= score <= 100:
                raise ValueError("Invalid score")
            return ProviderReport(
                name=self.name, raw_data=data, normalized_score=score,
                category=self.get_category(score), status=ProviderStatus.ACTIVE,
            )
        except requests.HTTPError as exc:
            code = exc.response.status_code if exc.response is not None else "error"
            return self.failure(ProviderStatus.ERROR, f"HTTP {code}")
        except requests.RequestException as exc:
            # Request exception strings can include credentials in the URL.
            return self.failure(ProviderStatus.ERROR, type(exc).__name__)
        except (ValueError, TypeError, KeyError, AttributeError):
            return self.failure(ProviderStatus.ERROR, "Invalid target or provider response")

    def failure(self, status, message):
        return ProviderReport(
            name=self.name, normalized_score=0, category=ScoreCategory.HIGH_RISK,
            status=status, error_message=message,
        )

    def get_category(self, score: int) -> ScoreCategory:
        if score >= 90:
            return ScoreCategory.SAFE
        if score >= 70:
            return ScoreCategory.LOW_RISK
        if score >= 50:
            return ScoreCategory.MODERATE_RISK
        return ScoreCategory.HIGH_RISK
