import os
import requests
from typing import Dict, Any
from safescore.services.base import BaseService
from safescore.models import ProviderReport, ProviderStatus, ScoreCategory

class SenderScore(BaseService):
    @property
    def name(self) -> str:
        return "SenderScore"

    def check(self, target: str) -> ProviderReport:
        api_key = os.getenv("SENDERSCORE_API_KEY")
        if not api_key:
            return ProviderReport(
                name=self.name,
                normalized_score=0,
                category=ScoreCategory.HIGH_RISK,
                status=ProviderStatus.INACTIVE,
                error_message="Missing API Key"
            )

        # Hypothetical endpoint
        url = f"https://api.validity.com/senderscore/v1/{target}"
        headers = {"Authorization": f"Bearer {api_key}"}
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            data = response.json()
            
            # Assuming data contains 'score' field (0-100)
            score = data.get("score", 0)
            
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
                category=ScoreCategory.HIGH_RISK,
                status=ProviderStatus.ERROR,
                error_message=str(e)
            )
