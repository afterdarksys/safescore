import requests

from safescore.services.base import BaseService, as_url


class GoogleSafeBrowsing(BaseService):
    name = "GoogleSafeBrowsing"
    key_env = "GOOGLE_SAFE_BROWSING_API_KEY"

    def lookup(self, target: str, key: str):
        url = "https://safebrowsing.googleapis.com/v4/threatMatches:find"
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
                    {"url": as_url(target)}
                ]
            }
        }

        response = requests.post(url, params={"key": key}, json=payload, timeout=self.timeout)
        response.raise_for_status()
        data = response.json()
        matches = data.get("matches", [])
        if (data and "matches" not in data) or not isinstance(matches, list) or "error" in data:
            raise ValueError("Invalid matches")
        return data, 0 if matches else 100
