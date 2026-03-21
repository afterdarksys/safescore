import os
import requests
from typing import Dict, Any
from safescore.services.base import BaseService
from safescore.models import ProviderReport, ProviderStatus, ScoreCategory

class GoogleSafeBrowsing(BaseService):
    @property
    def name(self) -> str:
        return "GoogleSafeBrowsing"

    def check(self, target: str) -> ProviderReport:
        api_key = os.getenv("GOOGLE_SAFE_BROWSING_API_KEY")
        if not api_key:
            return ProviderReport(
                name=self.name,
                normalized_score=0,
                category=ScoreCategory.HIGH_RISK, # Fail safe? Or Inactive?
                status=ProviderStatus.INACTIVE,
                error_message="Missing API Key"
            )

        url = f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={api_key}"
        payload = {
            "client": {
                "clientId": "safescore-ng",
                "clientVersion": "1.0.0"
            },
            "threatInfo": {
                "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE", "POTENTIALLY_HARMFUL_APPLICATION"],
                "platformTypes": ["ANY_PLATFORM"],
                "threatEntryTypes": ["URL"],
                "threatEntries": [
                    {"url": target}
                ]
            }
        }

        try:
            response = requests.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            
            matches = data.get("matches", [])
            
            if matches:
                score = 0
            else:
                score = 100
                
            return ProviderReport(
                name=self.name,
                raw_data=data,
                normalized_score=score,
                category=self.get_category(score),
                status=ProviderStatus.ACTIVE
            )

        except Exception as e:
            return ProviderReport(
                name=self.name,
                normalized_score=0,
                category=ScoreCategory.HIGH_RISK, # Default to bad if error? Or just error.
                status=ProviderStatus.ERROR,
                error_message=str(e)
            )
