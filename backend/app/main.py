"""FindIt AI — FastAPI entry point.

Intelligent Lost & Found: CLIP/classical image embeddings + MiniLM/TF text
embeddings fused into one explainable ranked score, with notification +
verification-question claim workflow and an admin desk.
"""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import embeddings
from .config import settings
from .database import SessionLocal, init_db
from .models import Item, User
from .routers import admin, auth, claims, items, loyalty, notifications

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
log = logging.getLogger("findit")

app = FastAPI(title="FindIt AI", version="1.0.0", description="Intelligent Lost & Found Management System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

for _r in (auth.router, items.router, claims.router, admin.router, notifications.router, loyalty.router):
    app.include_router(_r, prefix="/api")

app.mount("/uploads", StaticFiles(directory=str(settings.upload_dir), check_dir=False), name="uploads")


@app.on_event("startup")
def on_startup():
    init_db()
    db = SessionLocal()
    try:
        if settings.auto_seed and db.query(User).count() == 0:
            from .seed import run_seed

            log.info("Empty database — seeding demo users and items…")
            log.info("seed result: %s", run_seed(db))
    finally:
        db.close()
    log.info("FindIt AI ready. Embedding mode (peek): %s", embeddings.peek_mode())


@app.get("/")
def root():
    return {"name": "FindIt AI", "docs": "/docs", "health": "/api/health"}


@app.get("/api/health")
def health():
    db = SessionLocal()
    try:
        counts = {"users": db.query(User).count(), "items": db.query(Item).count()}
    finally:
        db.close()
    return {"status": "ok", "version": "1.0.0", **counts, "embeddings": embeddings.peek_mode()}
