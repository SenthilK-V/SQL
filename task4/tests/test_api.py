import json

from app.security import sign


def make(client, headers, n=1, prefix="user"):
    return [
        client.post("/customers", json={"name": f"{prefix}{i}", "email": f"{prefix}{i}@example.com"}, headers=headers)
        for i in range(n)
    ]


# --- success -----------------------------------------------------------------
def test_create_and_get_success(client, headers):
    r = client.post("/customers", json={"name": "Asha", "email": "asha@example.com"}, headers=headers)
    assert r.status_code == 201
    cid = r.json()["id"]
    g = client.get(f"/customers/{cid}", headers=headers)
    assert g.status_code == 200 and g.json()["email"] == "asha@example.com"


def test_list_pagination_page1_per_page5(client, headers):
    make(client, headers, 12)
    r = client.get("/customers?page=1&per_page=5", headers=headers)
    print("GET /customers?page=1&per_page=5 ->", r.status_code)
    assert r.status_code == 200
    body = r.json()
    assert len(body["items"]) == 5 and body["total"] == 12
    assert len(client.get("/customers?page=3&per_page=5", headers=headers).json()["items"]) == 2


def test_update_and_delete(client, headers):
    cid = make(client, headers)[0].json()["id"]
    u = client.put(f"/customers/{cid}", json={"name": "New", "email": "new@example.com"}, headers=headers)
    assert u.status_code == 200 and u.json()["name"] == "New"
    assert client.delete(f"/customers/{cid}", headers=headers).status_code == 204
    assert client.get(f"/customers/{cid}", headers=headers).status_code == 404


# --- auth --------------------------------------------------------------------
def test_missing_api_key_401(client):
    assert client.get("/customers").status_code == 401


def test_wrong_api_key_403(client):
    assert client.get("/customers", headers={"X-API-Key": "nope"}).status_code == 403


# --- errors ------------------------------------------------------------------
def test_not_found_404(client, headers):
    assert client.get("/customers/9999", headers=headers).status_code == 404


def test_duplicate_email_409(client, headers):
    make(client, headers)
    r = client.post("/customers", json={"name": "Dup", "email": "user0@example.com"}, headers=headers)
    assert r.status_code == 409


def test_invalid_payload_422(client, headers):
    r = client.post("/customers", json={"name": "", "email": "not-an-email"}, headers=headers)
    assert r.status_code == 422


# --- webhook -----------------------------------------------------------------
def test_webhook_valid_signature_200(client):
    body = json.dumps({"type": "order.created", "order_id": 42}).encode()
    r = client.post("/webhooks/order-events", content=body, headers={"X-Signature": sign(body)})
    assert r.status_code == 200


def test_webhook_tampered_401(client):
    body = json.dumps({"type": "order.created", "order_id": 42}).encode()
    sig = sign(body)
    tampered = json.dumps({"type": "order.created", "order_id": 43}).encode()
    r = client.post("/webhooks/order-events", content=tampered, headers={"X-Signature": sig})
    print("Webhook tampered ->", r.status_code)
    assert r.status_code == 401
