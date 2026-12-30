from urllib.parse import quote

import requests

from safescore.services.base import BaseService, hostname


class MXToolbox(BaseService):
    name = "MXToolbox"
    key_env = "MXTOOLBOX_API_KEY"

    def lookup(self, target: str, key: str):
        host = quote(hostname(target), safe="")
        response = requests.get(
            f"https://api.mxtoolbox.com/api/v1/lookup/blacklist/{host}",
            headers={"Authorization": key}, timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()
        if not isinstance(data["Failed"], list) or data.get("Errors"):
            raise ValueError("Invalid blacklist lookup")
        return data, max(0, 100 - 10 * len(data["Failed"]))
