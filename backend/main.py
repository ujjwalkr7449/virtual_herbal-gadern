import hashlib
import hmac
import json
import os
import re
import secrets
import time
import uuid
from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import Optional, Literal

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, status, Header, File, Form, UploadFile, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from fastapi.staticfiles import StaticFiles
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, create_engine, inspect, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, Session

load_dotenv()
ENVIRONMENT = os.getenv("ENVIRONMENT", "development").lower()
JWT_SECRET = os.getenv("JWT_SECRET", "dev-only-change-this-secret")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "").strip()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY") or os.getenv("Groq_API_key", "")
CORS_ORIGINS = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if origin.strip()]
if ENVIRONMENT == "production":
    if len(JWT_SECRET) < 32 or JWT_SECRET == "dev-only-change-this-secret" or JWT_SECRET.lower().startswith(("replace", "change", "your_")):
        raise RuntimeError("Production JWT_SECRET must be a unique value of at least 32 characters.")
    if not ADMIN_USERNAME or len(ADMIN_PASSWORD) < 16 or ADMIN_PASSWORD.lower() in {"ujjwal", "password", "admin"} or ADMIN_PASSWORD.lower().startswith(("replace", "change", "your_")) or hmac.compare_digest(ADMIN_PASSWORD.lower(), ADMIN_USERNAME.lower()):
        raise RuntimeError("Production requires a configured admin username and unique password of at least 16 characters.")
    if not GROQ_API_KEY or GROQ_API_KEY.lower().startswith(("replace", "change", "your_")):
        raise RuntimeError("Production GROQ_API_KEY must be configured in the backend environment.")
    if not CORS_ORIGINS or "*" in CORS_ORIGINS:
        raise RuntimeError("Production CORS_ORIGINS must list trusted frontend origins, not a wildcard.")
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{Path(__file__).resolve().parent.parent / 'aushadi_veda.db'}")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
if ENVIRONMENT == "production" and not DATABASE_URL.startswith("postgresql+psycopg://"):
    raise RuntimeError("Production DATABASE_URL must use the PostgreSQL psycopg driver.")
if ENVIRONMENT == "production" and ("localhost" in DATABASE_URL or "127.0.0.1" in DATABASE_URL):
    raise RuntimeError("Production DATABASE_URL must point to a provisioned remote database.")
engine_options = {"pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    engine_options["connect_args"] = {"check_same_thread": False}
engine = create_engine(DATABASE_URL, **engine_options)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

class Base(DeclarativeBase): pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    first_name: Mapped[str] = mapped_column(String(80))
    last_name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    role: Mapped[str] = mapped_column(String(16), default="buyer")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class ChatLog(Base):
    __tablename__ = "chat_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str] = mapped_column(String(64), index=True)
    user_message: Mapped[str] = mapped_column(Text)
    assistant_reply: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class JournalNote(Base):
    __tablename__ = "journal_notes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(100))
    body: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class CustomRemedy(Base):
    __tablename__ = "custom_remedies"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(100))
    ingredients: Mapped[str] = mapped_column(Text)
    instructions: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    seller_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(140))
    description: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(80))
    price_paise: Mapped[int] = mapped_column(Integer)
    stock: Mapped[int] = mapped_column(Integer, default=0)
    image_url: Mapped[str] = mapped_column(String(500))
    images_json: Mapped[str] = mapped_column(Text, default="[]")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    buyer_email: Mapped[Optional[str]] = mapped_column(String(320), nullable=True)
    items_json: Mapped[str] = mapped_column(Text)
    total_paise: Mapped[int] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    customer_name: Mapped[str] = mapped_column(String(160))
    phone: Mapped[str] = mapped_column(String(30))
    address: Mapped[str] = mapped_column(Text)
    payment_method: Mapped[str] = mapped_column(String(24), default="cod")
    status: Mapped[str] = mapped_column(String(32), default="placed_cod")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

Base.metadata.create_all(bind=engine)
with engine.begin() as connection:
    product_columns = {column["name"] for column in inspect(connection).get_columns("products")}
    if "images_json" not in product_columns:
        connection.execute(text("ALTER TABLE products ADD COLUMN images_json TEXT NOT NULL DEFAULT '[]'"))
app = FastAPI(title="Aushadi Veda API", version="1.0.0")
MEDIA_DIR = Path(os.getenv("MEDIA_DIR", Path(__file__).resolve().parent / "media"))
MEDIA_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=MEDIA_DIR), name="product-media")
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=True, allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"], allow_headers=["*"])

_rate_buckets: dict[str, list[float]] = {}
def enforce_rate_limit(key: str, maximum: int, window_seconds: int = 60):
    now = time.monotonic()
    recent = [stamp for stamp in _rate_buckets.get(key, []) if now - stamp < window_seconds]
    if len(recent) >= maximum:
        raise HTTPException(429, "Too many requests. Please wait a little and try again.", headers={"Retry-After": str(window_seconds)})
    recent.append(now)
    _rate_buckets[key] = recent
    if len(_rate_buckets) > 5000:
        for old_key in [k for k, stamps in _rate_buckets.items() if not stamps or now - stamps[-1] >= window_seconds]:
            _rate_buckets.pop(old_key, None)

@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if ENVIRONMENT == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

def db_session():
    db = SessionLocal()
    try: yield db
    finally: db.close()

class Signup(BaseModel):
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["buyer", "seller"] = "buyer"

class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["buyer", "seller"]

class AdminLogin(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=256)

class AdminRoleInput(BaseModel):
    role: Literal["buyer", "seller"]

class AdminOrderInput(BaseModel):
    status: Literal["confirmed", "packed", "shipped", "delivered", "cancelled"]

class ChatHistoryItem(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(max_length=1200)

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[ChatHistoryItem] = Field(default_factory=list, max_length=10)

class NoteInput(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    body: str = Field(default="", max_length=4000)

class RemedyInput(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    ingredients: str = Field(min_length=1, max_length=3000)
    instructions: str = Field(min_length=1, max_length=4000)

class OrderLine(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(ge=1, le=10)

class OrderInput(BaseModel):
    items: list[OrderLine] = Field(min_length=1, max_length=30)
    customer_name: str = Field(min_length=1, max_length=160)
    phone: str = Field(min_length=7, max_length=30)
    address: str = Field(min_length=10, max_length=1200)
    email: Optional[EmailStr] = None
    payment_method: Literal["cod"] = "cod"

def hash_password(password: str, salt: Optional[str] = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()
    return f"scrypt${salt}${digest}"

def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, salt, expected = stored.split("$")
        return algorithm == "scrypt" and hmac.compare_digest(hash_password(password, salt).split("$")[2], expected)
    except (ValueError, TypeError): return False

def token_for(user: User) -> str:
    expiry = str(int((datetime.now(timezone.utc) + timedelta(hours=4 if user.role == "admin" else 12)).timestamp()))
    payload = f"{user.id}.{expiry}"
    signature = hmac.new(JWT_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{signature}"

if ADMIN_USERNAME and ADMIN_PASSWORD:
    with SessionLocal() as _db:
        _admin_email = f"{ADMIN_USERNAME.lower()}@admin.aushadiveda.local"
        _admin = _db.scalar(select(User).where(User.email == _admin_email))
        if _admin is None:
            _admin = User(first_name=ADMIN_USERNAME, last_name="Admin", email=_admin_email, password_hash=hash_password(ADMIN_PASSWORD), role="admin")
            _db.add(_admin)
        else:
            _admin.first_name = ADMIN_USERNAME
            _admin.role = "admin"
            _admin.password_hash = hash_password(ADMIN_PASSWORD)
        _db.commit()

def current_user(authorization: Optional[str] = Header(default=None), db: Session = Depends(db_session)) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Sign in to continue.")
    try:
        user_id, expiry, signature = authorization[7:].split(".")
        payload = f"{user_id}.{expiry}"
        expected = hmac.new(JWT_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected) or int(expiry) < int(datetime.now(timezone.utc).timestamp()):
            raise ValueError("invalid token")
        user = db.get(User, int(user_id))
        if not user: raise ValueError("missing account")
        return user
    except (ValueError, TypeError):
        raise HTTPException(401, "Your session has expired. Please sign in again.")

def optional_user(authorization: Optional[str] = Header(default=None), db: Session = Depends(db_session)) -> Optional[User]:
    if not authorization: return None
    return current_user(authorization, db)

@app.get("/api/health")
def health(): return {"status": "ok", "service": "aushadi-veda-api"}

def require_seller(user: User = Depends(current_user)) -> User:
    if user.role != "seller": raise HTTPException(403, "A seller account is required to manage listings.")
    return user

def require_admin(user: User = Depends(current_user)) -> User:
    if user.role != "admin": raise HTTPException(403, "Administrator access is required.")
    return user

def product_json(product: Product):
    try:
        images = json.loads(product.images_json or "[]")
    except (TypeError, ValueError):
        images = []
    images = [url for url in images if isinstance(url, str) and url.startswith("/media/")]
    if not images and product.image_url:
        images = [product.image_url]
    return {"id": product.id, "seller_id": product.seller_id, "name": product.name, "description": product.description, "category": product.category, "price_paise": product.price_paise, "price": product.price_paise / 100, "stock": product.stock, "image_url": images[0] if images else product.image_url, "images": images, "active": product.active, "created_at": product.created_at.isoformat()}

async def save_product_image(image: UploadFile) -> str:
    allowed = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
    extension = allowed.get(image.content_type or "")
    if not extension: raise HTTPException(415, "Upload a JPG, PNG, or WebP product photo.")
    contents = await image.read(5 * 1024 * 1024 + 1)
    if len(contents) > 5 * 1024 * 1024: raise HTTPException(413, "Product photos must be 5 MB or smaller.")
    signatures = {".jpg": b"\xff\xd8\xff", ".png": b"\x89PNG\r\n\x1a\n", ".webp": b"RIFF"}
    if not contents.startswith(signatures[extension]) or (extension == ".webp" and contents[8:12] != b"WEBP"):
        raise HTTPException(415, "The uploaded file does not match its image type.")
    filename = f"{uuid.uuid4().hex}{extension}"
    (MEDIA_DIR / filename).write_bytes(contents)
    return f"/media/{filename}"

async def save_product_images(images: list[UploadFile]) -> list[str]:
    uploads = [image for image in images if image and image.filename]
    if not uploads or len(uploads) > 5:
        raise HTTPException(422, "Add between 1 and 5 product photos.")
    saved = []
    try:
        for image in uploads:
            saved.append(await save_product_image(image))
    except Exception:
        for url in saved:
            (MEDIA_DIR / Path(url).name).unlink(missing_ok=True)
        raise
    return saved


if __package__ in (None, ""):
    import sys

    project_root = str(Path(__file__).resolve().parent.parent)
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    sys.modules.setdefault("backend.main", sys.modules[__name__])

from backend.routers import admin, auth, chatbot, marketplace, orders, personal

for api_router in (auth.router, admin.router, marketplace.router, personal.router, orders.router, chatbot.router):
    app.include_router(api_router)
