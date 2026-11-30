import json
import logging
from contextlib import asynccontextmanager

from fastapi import APIRouter, BackgroundTasks, Depends, FastAPI, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .db import Base, Customer, engine, get_db
from .security import require_api_key, verify_signature

log = logging.getLogger("api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Secured Customers API", lifespan=lifespan)

EMAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class CustomerIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(pattern=EMAIL, max_length=255)


class CustomerOut(CustomerIn):
    id: int
    model_config = {"from_attributes": True}


class Page(BaseModel):
    items: list[CustomerOut]
    page: int
    per_page: int
    total: int


# ---- Customers (every route requires X-API-Key) -----------------------------
customers = APIRouter(prefix="/customers", dependencies=[Depends(require_api_key)])


def _get_or_404(db: Session, customer_id: int) -> Customer:
    obj = db.get(Customer, customer_id)
    if obj is None:
        raise HTTPException(404, "Customer not found")
    return obj


def _commit(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A customer with this email already exists")


@customers.post("", response_model=CustomerOut, status_code=201)
def create_customer(body: CustomerIn, db: Session = Depends(get_db)):
    obj = Customer(**body.model_dump())
    db.add(obj)
    _commit(db)
    db.refresh(obj)
    return obj


@customers.get("", response_model=Page)
def list_customers(
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    total = db.scalar(select(func.count()).select_from(Customer))
    rows = db.scalars(
        select(Customer).order_by(Customer.id).offset((page - 1) * per_page).limit(per_page)
    ).all()
    return Page(items=rows, page=page, per_page=per_page, total=total)


@customers.get("/{customer_id}", response_model=CustomerOut)
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    return _get_or_404(db, customer_id)


@customers.put("/{customer_id}", response_model=CustomerOut)
def update_customer(customer_id: int, body: CustomerIn, db: Session = Depends(get_db)):
    obj = _get_or_404(db, customer_id)
    obj.name, obj.email = body.name, body.email
    _commit(db)
    db.refresh(obj)
    return obj


@customers.delete("/{customer_id}", status_code=204)
def delete_customer(customer_id: int, db: Session = Depends(get_db)):
    db.delete(_get_or_404(db, customer_id))
    db.commit()


app.include_router(customers)


# ---- Webhook (authenticated by HMAC signature instead of API key) ----------
def process_order_event(raw: bytes) -> None:
    """Runs after the 200 has been sent."""
    try:
        event = json.loads(raw)
        log.info("order event processed: %s", event.get("type"))
    except json.JSONDecodeError:
        log.warning("order event had invalid JSON")


@app.post("/webhooks/order-events")
async def order_events(
    request: Request,
    background: BackgroundTasks,
    x_signature: str | None = Header(default=None),
):
    raw = await request.body()  # must verify against the exact raw bytes
    if not verify_signature(raw, x_signature):
        raise HTTPException(401, "Invalid signature")
    background.add_task(process_order_event, raw)
    return {"status": "received"}
