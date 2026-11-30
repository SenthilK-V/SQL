import httpx

from client import fetch_all

DATA = [{"id": i} for i in range(1, 13)]


def make_transport(state):
    """Mock token endpoint + mock paginated API (401 once, rate-limited on page 2)."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/token":
            state["tokens"] += 1
            return httpx.Response(200, json={"access_token": f"tok{state['tokens']}"})
        if request.headers.get("Authorization") != f"Bearer tok{state['valid']}":
            return httpx.Response(401)
        q = request.url.params
        page, per = int(q["page"]), int(q["per_page"])
        headers = {"X-RateLimit-Remaining": "0" if page == 2 else "5", "X-RateLimit-Reset": "2"}
        return httpx.Response(200, json={"items": DATA[(page - 1) * per : page * per]}, headers=headers)

    return httpx.MockTransport(handler)


def test_fetch_all_pagination_refresh_and_rate_limit():
    state = {"tokens": 0, "valid": 2}  # first token (tok1) is rejected -> forces refresh
    sleeps = []
    with httpx.Client(transport=make_transport(state)) as http:
        out = fetch_all("http://api/customers", token_url="http://api/token", client_id="id",
                        client_secret="s", per_page=5, http=http, sleep=sleeps.append)
    assert out == DATA
    assert state["tokens"] == 2      # initial + refresh after 401
    assert sleeps == [2.0]           # slept once, when Remaining hit 0
