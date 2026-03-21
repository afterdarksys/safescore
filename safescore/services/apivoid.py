import os
import requests
from typing import Dict, Any
from safescore.services.base import BaseService
from safescore.models import ProviderReport, ProviderStatus, ScoreCategory

class APIVoid(BaseService):
    @property
    def name(self) -> str:
        return "APIVoid"

    def check(self, target: str) -> ProviderReport:
        api_key = os.getenv("APIVOID_API_KEY")
        if not api_key:
            return ProviderReport(
                name=self.name,
                normalized_score=0,
                category=ScoreCategory.HIGH_RISK,
                status=ProviderStatus.INACTIVE,
                error_message="Missing API Key"
            )

        url = f"https://endpoint.apivoid.com/url/reputation/v1/pay-as-you-go/?key={api_key}&url={target}"
        
        try:
            response = requests.get(url)
            response.raise_for_status()
            data = response.json()
            
            if not data.get("success"):
                return ProviderReport(
                    name=self.name,
                    raw_data=data,
                    normalized_score=0,
                    category=ScoreCategory.HIGH_RISK,
                    status=ProviderStatus.ERROR,
                    error_message=data.get("error", "Unknown APIVoid error")
                )

            report = data.get("data", {}).get("report", {})
            risk_score_obj = report.get("risk_score", {})
            risk_score = risk_score_obj.get("result", 0)
            
            # APIVoid risk_score is 0 (Safe) to 100 (Bad).
            # SafeScoreNG is 0 (Bad) to 100 (Safe).
            normalized_score = max(0, min(100, 100 - risk_score))
                
            return ProviderReport(
                name=self.name,
                raw_data=data,
                normalized_score=normalized_score,
                category=self.get_category(normalized_score),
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
