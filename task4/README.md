# Task 4 – Secured Customers API

    pip install -r requirements.txt
    cp .env.example .env          # set API_KEY / WEBHOOK_SECRET
    uvicorn app.main:app --reload
    pytest -v -s                  # integration tests (own SQLite DB per test)

Webhook signature: header `X-Signature: sha256=<hex HMAC-SHA256 of the raw body using WEBHOOK_SECRET>`.
