from urllib.parse import urljoin

import requests


class API(requests.Session):
    def __init__(self, base_url):
        super().__init__()
        self.base_url = base_url.rstrip("/") + "/"

    def request(self, method, url, **kwargs):
        kwargs.setdefault("timeout", 15)
        return super().request(method, urljoin(self.base_url, url), **kwargs)

    def login(self, username, password):
        response = self.post(
            "/api/v2/auth/login", json={"username": username, "password": password}
        )
        response.raise_for_status()
        self.headers["Authorization"] = "Bearer " + response.json()["access_token"]
