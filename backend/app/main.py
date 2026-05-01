from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import api_router
from app.core.config import settings
from app.db import Base, engine, SessionLocal
from app.models import User, UserRole, UserStatus
from app.core.security import get_password_hash
from app.middleware import SimpleRateLimitMiddleware

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(SimpleRateLimitMiddleware, limit=180, window_seconds=60)


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    Path(settings.storage_original_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.storage_result_dir).mkdir(parents=True, exist_ok=True)
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.username == "admin").first()
        if not admin:
            db.add(
                User(
                    username="admin",
                    password_hash=get_password_hash("admin123"),
                    role=UserRole.ADMIN,
                    status=UserStatus.APPROVED,
                )
            )
            db.commit()
    finally:
        db.close()


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(api_router, prefix="/api/v1")
