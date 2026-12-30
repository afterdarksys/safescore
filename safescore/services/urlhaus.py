import requests

from safescore.services.base import BaseService, as_url


class URLhaus(BaseService):
    name = "URLhaus"
    key_env = "URLHAUS_API_KEY"

    def lookup(self, target: str, key: str):
        response = requests.post(
            "https://urlhaus-api.abuse.ch/v1/url/",
            headers={"Auth-Key": key}, data={"url": as_url(target)}, timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()
        if data["query_status"] == "no_results":
            return data, 100
        if data["query_status"] == "ok":
            return data, {"online": 0, "offline": 20}[data["url_status"]]
        raise ValueError("URLhaus query failed")
