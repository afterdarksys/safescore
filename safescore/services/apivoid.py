import requests

from safescore.services.base import BaseService, as_url


class APIVoid(BaseService):
    name = "APIVoid"
    key_env = "APIVOID_API_KEY"

    def lookup(self, target: str, key: str):
        response = requests.post(
            "https://api.apivoid.com/v2/url-reputation",
            headers={"X-API-Key": key}, json={"url": as_url(target)}, timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()
        risk = data["risk_score"]["result"]
        if type(risk) is not int:
            raise ValueError("Invalid risk score")
        return data, 100 - risk
