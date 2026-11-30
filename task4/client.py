"""fetch_all(): paginated client with token refresh on 401 and rate-limit backoff."""
import time
from typing import Callable

import httpx


class TokenManager:
    def __init__(self, token_url: str, client_id: str, client_secret: str, http: httpx.Client):
        self.token_url, self.client_id, self.client_secret, self.http = token_url, client_id, client_secret, http
        self.token: str | None = None

    def refresh(self) -> str:
        r = self.http.post(
            self.token_url,
            data={"grant_type": "client_credentials", "client_id": self.client_id, "client_secret": self.client_secret},
        )
        r.raise_for_status()
        self.token = r.json()["access_token"]
        return self.token


def fetch_all(
    url: str,
    *,
    token_url: str,
    client_id: str,
    client_secret: str,
    per_page: int = 5,
    extra_headers: dict | None = None,
    http: httpx.Client | None = None,
    sleep: Callable[[float], None] = time.sleep,
    max_pages: int = 10_000,
) -> list[dict]:
    """Collect every item from `url`, walking ?page=&per_page= until a short/empty page.

    * 401  -> fetch a new token (client credentials) and retry the same page once
    * X-RateLimit-Remaining == 0 -> sleep X-RateLimit-Reset seconds (default 1) before the next call
    """
    own = http is None
    http = http or httpx.Client(timeout=10)
    tokens = TokenManager(token_url, client_id, client_secret, http)
    items: list[dict] = []
    try:
        for page in range(1, max_pages + 1):
            for attempt in (1, 2):
                headers = dict(extra_headers or {})
                headers["Authorization"] = f"Bearer {tokens.token or tokens.refresh()}"
                r = http.get(url, params={"page": page, "per_page": per_page}, headers=headers)
                if r.status_code == 401 and attempt == 1:
                    tokens.refresh()
                    continue
                break
            r.raise_for_status()

            if r.headers.get("X-RateLimit-Remaining") == "0":
                sleep(float(r.headers.get("X-RateLimit-Reset", 1)))

            batch = r.json()["items"]
            items.extend(batch)
            if len(batch) < per_page:
                return items
        return items
    finally:
        if own:
            http.close()
