import os
import requests
from typing import Dict, Any
from safescore.services.base import BaseService
from safescore.models import ProviderReport, ProviderStatus, ScoreCategory

class MXToolbox(BaseService):
    @property
    def name(self) -> str:
        return "MXToolbox"

    def check(self, target: str) -> ProviderReport:
        api_key = os.getenv("MXTOOLBOX_API_KEY")
        if not api_key:
            return ProviderReport(
                name=self.name,
                normalized_score=0,
                category=ScoreCategory.HIGH_RISK,
                status=ProviderStatus.INACTIVE,
                error_message="Missing API Key"
            )

        # Assuming the monitor endpoint or similar lookup
        url = f"https://api.mxtoolbox.com/Monitor/v1/blacklist/?argument={target}"
        headers = {"Authorization": api_key}
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            data = response.json()
            
            # Simplified logic: count failed monitors
            # This is a hypothetical response structure based on typical monitoring APIs
            # Adjust if real API docs differ significantly
            failed_count = 0
            if isinstance(data, list):
                for monitor in data:
                    if not monitor.get("IsActive", True) or monitor.get("Status") == "Blacklist":
                         failed_count += 1
            elif isinstance(data, dict):
                 # Maybe it returns a single object with 'Failed' list
                 failed_count = len(data.get("Failed", []))
            
            score = max(0, 100 - (failed_count * 10))
                
            return ProviderReport(
                name=self.name,
                raw_data=data if isinstance(data, (dict, list)) else {"raw": str(data)},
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
