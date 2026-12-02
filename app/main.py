"""Proofline Sandbox API: a tiny inventory service.

Endpoints:
  GET  /health      liveness  - is the process alive? (no DB call)
  GET  /ready       readiness - can this instance serve traffic? (checks DB)
  POST /items       create an item
  GET  /items       list items
  GET  /items/{id}  fetch one item
"""

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db import Base, engine, get_db
from app.models import Item


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Fine for a sandbox. A production service would run migrations (Alembic)
    # as a separate step instead of creating tables on startup.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Proofline Sandbox API", version="0.1.0", lifespan=lifespan)


class ItemIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None


class ItemOut(ItemIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


@app.get("/health")
def health() -> dict:
    """Liveness: answers as long as the process can handle HTTP requests."""
    return {"status": "ok"}


@app.get("/ready")
def ready(db: Session = Depends(get_db)):
    """Readiness: only report ready when the database is reachable."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unavailable", "database": "unreachable"},
        )
    return {"status": "ready", "database": "ok"}


@app.post("/items", response_model=ItemOut, status_code=status.HTTP_201_CREATED)
def create_item(payload: ItemIn, db: Session = Depends(get_db)) -> Item:
    item = Item(name=payload.name, description=payload.description)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@app.get("/items", response_model=list[ItemOut])
def list_items(db: Session = Depends(get_db)) -> list[Item]:
    return list(db.scalars(select(Item).order_by(Item.id)))


@app.get("/items/{item_id}", response_model=ItemOut)
def get_item(item_id: int, db: Session = Depends(get_db)) -> Item:
    item = db.get(Item, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return item
