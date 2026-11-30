from sqlalchemy import select, func
from db import SessionLocal, engine
from models import Base, Customer, Product, Order
from orders import place_order, InsufficientStock


def stock(pid=1):
    with SessionLocal() as s:
        return s.scalar(select(Product.stock).where(Product.id == pid))

def order_count():
    with SessionLocal() as s:
        return s.scalar(select(func.count()).select_from(Order))

# --- seed (fresh data each run; schema comes from Alembic) ---
with SessionLocal.begin() as s:
    s.query(Order).delete(); s.query(Product).delete(); s.query(Customer).delete()
    s.add_all([Customer(id=1, name="Asha", email="asha@example.com", phone="+91-9000000001"),
               Customer(id=2, name="Ravi", email="ravi@example.com")])
    s.add(Product(id=1, name="Laptop", price=650, stock=10))

print("Pool:", engine.pool.status(), f"(pool_size={engine.pool.size()}, max_overflow={engine.pool._max_overflow})")

# 1) success
oid, before, after = place_order(1, 1, 2)
print(f"Order placed: stock {before} -> {after}  (order id {oid})")

# reset to 10 for the atomicity proof
with SessionLocal.begin() as s:
    s.query(Order).delete(); s.get(Product, 1).stock = 10
orders_before = order_count()

# 2) forced error AFTER the stock UPDATE
print(f"\nBefore forced failure: stock={stock()}, orders={orders_before}")
try:
    place_order(1, 1, 2, fail_after_stock_update=True)
except RuntimeError as e:
    print(f"Caught: {e}")
print(f"Forced failure: rolled back, stock still {stock()} (orders={order_count()})")

# 3) insufficient stock
try:
    place_order(1, 1, 99)
except InsufficientStock as e:
    print(f"\nInsufficient stock: {e} -> stock still {stock()}, orders={order_count()}")
