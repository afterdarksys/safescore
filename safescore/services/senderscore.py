from urllib.parse import quote

import requests

from safescore.services.base import BaseService, hostname


class SenderScore(BaseService):
    name = "SenderScore"
    key_env = "SENDERSCORE_API_KEY"

    def lookup(self, target: str, key: str):
        host = quote(hostname(target), safe="")
        response = requests.get(
            f"https://api.validity.com/senderscore/v1/{host}",
            headers={"Authorization": f"Bearer {key}"}, timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()
        return data, data["score"]
