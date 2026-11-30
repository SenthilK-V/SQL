from sqlalchemy import update, select
from db import SessionLocal
from models import Product, Order, Customer


class InsufficientStock(Exception):
    pass


def place_order(customer_id: int, product_id: int, qty: int, *, fail_after_stock_update: bool = False):
    """Reduce stock and insert the order in ONE transaction.

    `with session.begin()` commits on success and rolls back on ANY exception,
    so both changes are applied together or not at all.
    """
    with SessionLocal() as session:
        with session.begin():
            if session.get(Customer, customer_id) is None:
                raise ValueError(f"customer {customer_id} not found")

            old_stock = session.scalar(select(Product.stock).where(Product.id == product_id))
            if old_stock is None:
                raise ValueError(f"product {product_id} not found")

            # Atomic conditional decrement: no oversell even with concurrent buyers.
            result = session.execute(
                update(Product)
                .where(Product.id == product_id, Product.stock >= qty)
                .values(stock=Product.stock - qty)
            )
            if result.rowcount == 0:
                raise InsufficientStock(f"requested {qty}, only {old_stock} in stock")

            if fail_after_stock_update:                 # simulated crash mid-transaction
                raise RuntimeError("forced failure after stock update")

            order = Order(customer_id=customer_id, product_id=product_id, qty=qty)
            session.add(order)
            session.flush()
            order_id = order.id
        return order_id, old_stock, old_stock - qty
