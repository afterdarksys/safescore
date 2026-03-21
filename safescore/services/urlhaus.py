import requests
from typing import Dict, Any
from safescore.services.base import BaseService
from safescore.models import ProviderReport, ProviderStatus, ScoreCategory

class URLhaus(BaseService):
    @property
    def name(self) -> str:
        return "URLhaus"

    def check(self, target: str) -> ProviderReport:
        url = "https://urlhaus-api.abuse.ch/v1/url/"
        try:
            response = requests.post(url, data={'url': target})
            response.raise_for_status()
            data = response.json()
            
            query_status = data.get("query_status")
            
            if query_status == "no_results":
                score = 100
            elif query_status == "ok":
                url_status = data.get("url_status")
                if url_status == "online":
                    score = 0
                elif url_status == "offline":
                    score = 20
                else:
                    score = 50 # Unknown status
            else:
                score = 50 # Unexpected query status
                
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
