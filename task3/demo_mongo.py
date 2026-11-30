import os
from datetime import datetime, timezone
from pymongo import MongoClient

# Use a real MongoDB if MONGO_URI is reachable; otherwise fall back to mongomock
# (an in-memory drop-in with the same pymongo API) so the script runs anywhere.
uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
try:
    client = MongoClient(uri, serverSelectionTimeoutMS=1000)
    client.admin.command("ping")
    backend = "real MongoDB"
except Exception:
    import mongomock
    client = mongomock.MongoClient()
    backend = "mongomock (no mongod available)"

events = client["shop"]["order_events"]
events.delete_many({})

now = datetime.now(timezone.utc)
events.insert_many([
    {"customer_id": 1, "order_id": 101, "event": "order_placed", "amount": 500, "ts": now},
    {"customer_id": 2, "order_id": 102, "event": "order_placed", "amount": 200, "ts": now},
    {"customer_id": 1, "order_id": 103, "event": "order_placed", "amount": 300, "ts": now},
    {"customer_id": 2, "order_id": 104, "event": "order_placed", "amount": 450, "ts": now},
    {"customer_id": 1, "order_id": 105, "event": "order_placed", "amount": 500, "ts": now},
])
print(f"[{backend}] stored {events.count_documents({})} events")

pipeline = [
    {"$group": {"_id": "$customer_id", "total": {"$sum": "$amount"}, "orders": {"$sum": 1}}},
    {"$sort": {"_id": 1}},
]
for row in events.aggregate(pipeline):
    print(f"Mongo totals: customer {row['_id']} -> {row['total']}  ({row['orders']} orders)")
