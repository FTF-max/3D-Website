from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

import os
import uuid
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone, timedelta
from typing import List, Optional

import bcrypt
import jwt
from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.base import BaseHTTPMiddleware
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

# ---------- Config ----------
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]
JWT_SECRET = os.environ["JWT_SECRET"]
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "fromthefarmer-2026")
CORS_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",") if o.strip()]

JWT_ALG = "HS256"
JWT_COOKIE = "ftf_admin_session"
JWT_TTL_HOURS = 24
BRUTE_MAX_FAILS = 5
BRUTE_LOCK_MINUTES = 15

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def _int_env(name: str, default: int) -> int:
    """Parse an int env var, falling back to default on missing or malformed values."""
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError:
        logger.warning("[ftf-event] env_parse_warning name=%s value=%r fallback=%d", name, raw, default)
        return default


ORDER_RATE_LIMIT_MAX = _int_env("ORDER_RATE_LIMIT_MAX", 30)
ORDER_RATE_LIMIT_WINDOW_SECONDS = _int_env("ORDER_RATE_LIMIT_WINDOW_SECONDS", 3600)

client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]


# ---------- Password + JWT ----------
def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: str, username: str) -> str:
    payload = {
        "sub": user_id,
        "username": username,
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_TTL_HOURS),
        "type": "access",
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)


async def get_current_admin(request: Request) -> dict:
    token = request.cookies.get(JWT_COOKIE)
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Session expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid session")
    user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


# ---------- Brute force ----------
async def _bf_key(ip: str, username: str) -> str:
    return f"{ip}:{username.lower()}"


async def bf_check(ip: str, username: str) -> None:
    key = await _bf_key(ip, username)
    doc = await db.login_attempts.find_one({"identifier": key})
    if not doc:
        return
    if doc.get("failures", 0) >= BRUTE_MAX_FAILS:
        locked_until = doc.get("locked_until")
        if locked_until and datetime.fromisoformat(locked_until) > datetime.now(timezone.utc):
            raise HTTPException(status_code=429, detail="Too many attempts. Try again later.")


async def bf_register_failure(ip: str, username: str) -> None:
    key = await _bf_key(ip, username)
    now = datetime.now(timezone.utc)
    doc = await db.login_attempts.find_one({"identifier": key}) or {"identifier": key, "failures": 0}

    # If the previous lockout has already expired, start a fresh 5-strike grace window.
    locked_until = doc.get("locked_until")
    if locked_until and datetime.fromisoformat(locked_until) <= now:
        failures = 1
        update = {"failures": failures, "last_attempt": now.isoformat(), "locked_until": None}
    else:
        failures = int(doc.get("failures", 0)) + 1
        update = {"failures": failures, "last_attempt": now.isoformat()}
        if failures >= BRUTE_MAX_FAILS:
            update["locked_until"] = (now + timedelta(minutes=BRUTE_LOCK_MINUTES)).isoformat()
            logger.warning(
                "[ftf-event] login_locked ip=%s username=%s failures=%d", ip, username, failures
            )

    await db.login_attempts.update_one(
        {"identifier": key},
        {"$set": update, "$setOnInsert": {"identifier": key}},
        upsert=True,
    )


async def bf_clear(ip: str, username: str) -> None:
    key = await _bf_key(ip, username)
    await db.login_attempts.delete_one({"identifier": key})


# ---------- Rate limit (sliding window via Mongo TTL) ----------
async def rate_limit_check(ip: str, bucket: str, limit: int, window_seconds: int) -> None:
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(seconds=window_seconds)
    events = await db.rate_limit_events.find(
        {"bucket": bucket, "ip": ip, "created_at": {"$gt": window_start.isoformat()}},
        {"_id": 0, "created_at": 1},
    ).sort("created_at", 1).to_list(limit + 1)
    if len(events) >= limit:
        # Oldest event still in window → window slides when it falls out.
        try:
            oldest = datetime.fromisoformat(events[0]["created_at"])
            retry_after = max(1, int((oldest + timedelta(seconds=window_seconds) - now).total_seconds()))
        except (KeyError, ValueError):
            retry_after = window_seconds
        logger.warning(
            "[ftf-event] rate_limited bucket=%s ip=%s count=%d limit=%d",
            bucket, ip, len(events), limit,
        )
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please try again later.",
            headers={"Retry-After": str(retry_after)},
        )
    await db.rate_limit_events.insert_one({
        "bucket": bucket,
        "ip": ip,
        "created_at": now.isoformat(),
        "expires_at": now + timedelta(seconds=window_seconds),
    })


# ---------- Models ----------
class Product(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    slug: str
    name: str
    category: str
    zone: str
    farmer_name: str
    village: str
    state: str
    batch_id: str
    harvest: str
    description: str
    differentiator: str
    price: int
    unit: str
    availability: str
    image_url: str
    stock_qty: int = 0
    is_active: bool = True


class ProductUpdate(BaseModel):
    price: Optional[int] = None
    stock_qty: Optional[int] = None
    is_active: Optional[bool] = None


class Settings(BaseModel):
    model_config = ConfigDict(extra="ignore")
    free_delivery_threshold: int
    delivery_fee: int
    whatsapp_number: str


class SettingsUpdate(BaseModel):
    free_delivery_threshold: Optional[int] = None
    delivery_fee: Optional[int] = None
    whatsapp_number: Optional[str] = None


class OrderItemInput(BaseModel):
    product_id: str
    quantity: int = Field(..., ge=1, le=200)


class OrderItem(BaseModel):
    product_id: str
    name: str
    price: int
    quantity: int
    unit: str


class OrderRequestCreate(BaseModel):
    customer_name: str = Field(..., min_length=2, max_length=80)
    phone: str = Field(..., min_length=7, max_length=20)
    address: str = Field(..., min_length=5, max_length=300)
    notes: Optional[str] = Field(default="", max_length=500)
    items: List[OrderItemInput]


class OrderRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    customer_name: str
    phone: str
    address: str
    notes: str
    items: List[OrderItem]
    subtotal: int
    delivery_fee: int
    total: int
    status: str
    created_at: str


class OrderStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(requested|confirmed|delivered|cancelled)$")


class LoginInput(BaseModel):
    username: str = Field(..., min_length=2, max_length=40)
    password: str = Field(..., min_length=4, max_length=100)


class AdminMe(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    username: str
    role: str


# ---------- Seed data ----------
SEED_PRODUCTS: List[dict] = [
    {"slug": "sona-masoori-rice", "name": "Sona Masoori Rice", "category": "Rice", "zone": "rice",
     "farmer_name": "Venkatesh Reddy", "village": "Nalgonda, Telangana", "state": "Telangana",
     "batch_id": "SM-2025-11-A", "harvest": "November 2025",
     "description": "Everyday medium-grain staple. Light, non-sticky, cooks fluffy — the rice most South Indian homes eat daily.",
     "differentiator": "Balanced softness. Best for plain rice, curd rice, sambar rice.",
     "price": 185, "unit": "5 kg", "availability": "Available now", "stock_qty": 40,
     "image_url": "https://images.pexels.com/photos/8251404/pexels-photo-8251404.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"},
    {"slug": "navara-rice", "name": "Navara Rice", "category": "Rice", "zone": "rice",
     "farmer_name": "Ramachandran Nair", "village": "Palakkad, Kerala", "state": "Kerala",
     "batch_id": "NV-2025-10-A", "harvest": "October 2025",
     "description": "Rare traditional red rice variety used for over 2,000 years in Kerala, including in Ayurveda.",
     "differentiator": "Nutty, medicinal heritage grain. Small harvest, cooked slow.",
     "price": 620, "unit": "1 kg", "availability": "Limited batch", "stock_qty": 12,
     "image_url": "https://images.pexels.com/photos/4110251/pexels-photo-4110251.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"},
    {"slug": "mysore-mallige-rice", "name": "Mysore Mallige Rice", "category": "Rice", "zone": "rice",
     "farmer_name": "Siddalingappa", "village": "Mandya, Karnataka", "state": "Karnataka",
     "batch_id": "MM-2025-12-A", "harvest": "December 2025",
     "description": "Short-grain aromatic rice named after the jasmine of Mysore. Soft, fragrant, a Sunday-meal rice.",
     "differentiator": "Floral aroma. Pairs with bisi bele bath and coconut curries.",
     "price": 295, "unit": "5 kg", "availability": "Available now", "stock_qty": 25,
     "image_url": "https://images.pexels.com/photos/33680474/pexels-photo-33680474.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"},
    {"slug": "narayana-kamini-rice", "name": "Narayana Kamini Rice", "category": "Rice", "zone": "rice",
     "farmer_name": "Sujatha Devi", "village": "East Godavari, Andhra Pradesh", "state": "Andhra Pradesh",
     "batch_id": "NK-2025-11-A", "harvest": "November 2025",
     "description": "Slender, polished Andhra rice variety. Light body, separates well after cooking.",
     "differentiator": "Ideal for everyday meals, biryani, pulao. Less starch than Basmati.",
     "price": 225, "unit": "5 kg", "availability": "Available now", "stock_qty": 30,
     "image_url": "https://images.pexels.com/photos/4110256/pexels-photo-4110256.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"},
    {"slug": "kujipathiri-rice", "name": "Kujipathiri Rice", "category": "Rice", "zone": "rice",
     "farmer_name": "Abdul Rahman", "village": "Malappuram, Kerala", "state": "Kerala",
     "batch_id": "KP-2025-10-A", "harvest": "October 2025",
     "description": "Traditional Malabar rice used for pathiri and Mappila cuisine. Soft, slightly sticky, ground-friendly.",
     "differentiator": "Regional heirloom rice. Grinds into silky batter.",
     "price": 340, "unit": "2 kg", "availability": "Limited batch", "stock_qty": 8,
     "image_url": "https://images.pexels.com/photos/4110257/pexels-photo-4110257.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"},
    {"slug": "toor-dal", "name": "Toor Dal", "category": "Pulses", "zone": "pulses",
     "farmer_name": "Maruti Patil", "village": "Latur, Maharashtra", "state": "Maharashtra",
     "batch_id": "TD-2025-12-A", "harvest": "December 2025",
     "description": "Sun-dried split toor dal from dryland Marathwada farms. Minimal polishing.",
     "differentiator": "Cooks quickly, keeps a thick body in sambar and varan.",
     "price": 230, "unit": "1 kg", "availability": "Available now", "stock_qty": 50,
     "image_url": "https://images.pexels.com/photos/34940646/pexels-photo-34940646.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"},
    {"slug": "moong-dal", "name": "Moong Dal", "category": "Pulses", "zone": "pulses",
     "farmer_name": "Kiran Jadhav", "village": "Jalna, Maharashtra", "state": "Maharashtra",
     "batch_id": "MD-2025-11-A", "harvest": "November 2025",
     "description": "Yellow split moong, sun-dried on the farm. Light and digestible.",
     "differentiator": "Clean taste, cooks in 15 minutes. For khichdi and light dals.",
     "price": 175, "unit": "1 kg", "availability": "Available now", "stock_qty": 45,
     "image_url": "https://images.pexels.com/photos/1537169/pexels-photo-1537169.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"},
    {"slug": "guntur-red-chilli-powder", "name": "Guntur Red Chilli Powder", "category": "Spices", "zone": "spices",
     "farmer_name": "Rajesh Kumar", "village": "Guntur, Andhra Pradesh", "state": "Andhra Pradesh",
     "batch_id": "GRC-2025-12-A", "harvest": "December 2025",
     "description": "Sun-dried Guntur Sannam chillies, stone-ground at the village mill. Bold heat and deep red colour.",
     "differentiator": "Sharper heat than Kashmiri. Defining flavour of Andhra cooking.",
     "price": 320, "unit": "500 g", "availability": "Available now", "stock_qty": 35,
     "image_url": "https://images.pexels.com/photos/5107129/pexels-photo-5107129.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"},
    {"slug": "turmeric-powder", "name": "Salem Turmeric Powder", "category": "Spices", "zone": "spices",
     "farmer_name": "Saraswathi Amma", "village": "Erode, Tamil Nadu", "state": "Tamil Nadu",
     "batch_id": "TP-2025-11-A", "harvest": "November 2025",
     "description": "Erode turmeric rhizomes, boiled, sun-dried and stone-ground. High curcumin content.",
     "differentiator": "Deep mustard colour, earthy aroma. No added colourants.",
     "price": 210, "unit": "500 g", "availability": "Available now", "stock_qty": 40,
     "image_url": "https://images.pexels.com/photos/4198019/pexels-photo-4198019.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"},
    {"slug": "natural-jaggery", "name": "Natural Jaggery", "category": "Sweeteners", "zone": "jaggery",
     "farmer_name": "Shivkumar Bhosale", "village": "Kolhapur, Maharashtra", "state": "Maharashtra",
     "batch_id": "JG-2025-12-A", "harvest": "December 2025",
     "description": "Open-pan, wood-fire cooked sugarcane jaggery. Grainy, dark amber blocks.",
     "differentiator": "Deep molasses flavour. No sulphur, no chemical clarifiers.",
     "price": 140, "unit": "1 kg", "availability": "Available now", "stock_qty": 60,
     "image_url": "https://images.pexels.com/photos/35766359/pexels-photo-35766359.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"},
    {"slug": "raw-forest-honey", "name": "Raw Forest Honey", "category": "Honey", "zone": "honey",
     "farmer_name": "Pradeep Gowda", "village": "Chikmagalur, Karnataka", "state": "Karnataka",
     "batch_id": "FH-2025-10-A", "harvest": "October 2025",
     "description": "Wild forest honey collected by tribal beekeepers from the Western Ghats. Unfiltered, unheated.",
     "differentiator": "Dark, multi-floral, slightly smoky. Crystallises naturally in winter.",
     "price": 485, "unit": "500 g", "availability": "Limited batch", "stock_qty": 18,
     "image_url": "https://images.unsplash.com/photo-1525695768470-d4da43aaa5d5?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NjA1NjZ8MHwxfHNlYXJjaHw0fHxyYXclMjBuYXR1cmFsJTIwaG9uZXklMjBqYXIlMjBmYXJtfGVufDB8fHx8MTc3Njg3MDQyMXww&ixlib=rb-4.1.0&q=85"},
]

DEFAULT_SETTINGS = {
    "free_delivery_threshold": 999,
    "delivery_fee": 60,
    "whatsapp_number": "+917842938998",
}


async def seed_products() -> None:
    if await db.products.count_documents({}) == 0:
        docs = [{"id": str(uuid.uuid4()), "is_active": True, **p} for p in SEED_PRODUCTS]
        await db.products.insert_many(docs)
        logger.info(f"Seeded {len(docs)} products")


async def seed_settings() -> None:
    if await db.settings.count_documents({}) == 0:
        await db.settings.insert_one({"id": "singleton", **DEFAULT_SETTINGS})
        logger.info("Seeded default settings")


async def seed_admin() -> None:
    existing = await db.users.find_one({"username": ADMIN_USERNAME})
    if existing is None:
        await db.users.insert_one({
            "id": str(uuid.uuid4()),
            "username": ADMIN_USERNAME,
            "password_hash": hash_password(ADMIN_PASSWORD),
            "role": "admin",
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        logger.info(f"Seeded admin user '{ADMIN_USERNAME}'")
    elif not verify_password(ADMIN_PASSWORD, existing["password_hash"]):
        await db.users.update_one(
            {"username": ADMIN_USERNAME},
            {"$set": {"password_hash": hash_password(ADMIN_PASSWORD)}},
        )
        logger.info(f"Rotated password for admin user '{ADMIN_USERNAME}'")


async def ensure_indexes() -> None:
    await db.users.create_index("username", unique=True)
    await db.login_attempts.create_index("identifier")
    await db.products.create_index("slug", unique=True)
    await db.products.create_index("id", unique=True)
    await db.orders.create_index("id", unique=True)
    await db.orders.create_index([("created_at", -1)])
    # Mongo auto-prunes rate-limit events after the window ends.
    await db.rate_limit_events.create_index("expires_at", expireAfterSeconds=0)
    await db.rate_limit_events.create_index([("bucket", 1), ("ip", 1), ("created_at", -1)])


# ---------- Lifespan ----------
@asynccontextmanager
async def lifespan(app: FastAPI):
    await ensure_indexes()
    await seed_products()
    await seed_settings()
    await seed_admin()
    # One-shot backfill_orders has been removed from startup now that prod data is migrated.
    # Run `python -m scripts.migrate_orders` manually if you ever import legacy data again.
    yield
    client.close()


app = FastAPI(title="From The Farmer API", lifespan=lifespan)

# Trust X-Forwarded-For / X-Real-IP from the ingress so request.client.host is the real client.
# This lets brute-force lockouts and audit logs key on the actual caller rather than the proxy pod IP.
app.add_middleware(ProxyHeadersMiddleware, trusted_hosts="*")


# ---------- Security headers (CSP etc) ----------
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=()",
        )
        # Loose CSP appropriate for a public shopping site with Pexels/Unsplash imagery.
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "img-src 'self' https: data:; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com data:; "
            "script-src 'self'; "
            "connect-src 'self' https:; "
            "frame-ancestors 'none'; "
            "base-uri 'self'",
        )
        return response


app.add_middleware(SecurityHeadersMiddleware)

# CORS — explicit origins + credentials (no wildcard with credentials).
if CORS_ORIGINS == ["*"]:
    allowed = ["*"]
    allow_credentials = False
else:
    allowed = CORS_ORIGINS
    allow_credentials = True

app.add_middleware(
    CORSMiddleware,
    allow_credentials=allow_credentials,
    allow_origins=allowed,
    allow_methods=["*"],
    allow_headers=["*"],
)

api_router = APIRouter(prefix="/api")


# ---------- Public routes ----------
@api_router.get("/")
async def root():
    return {"message": "From The Farmer API", "status": "ok"}


@api_router.get("/products", response_model=List[Product])
async def list_products(
    request: Request,
    zone: Optional[str] = None,
    category: Optional[str] = None,
    include_inactive: bool = False,
):
    q: dict = {}
    if include_inactive:
        # Protected: only admin can list inactive products.
        try:
            await get_current_admin(request)
        except HTTPException as exc:
            raise exc
    else:
        q["is_active"] = True
    if zone:
        q["zone"] = zone
    if category:
        q["category"] = category
    items = await db.products.find(q, {"_id": 0}).to_list(200)
    return items


@api_router.get("/products/{slug}", response_model=Product)
async def get_product(slug: str):
    item = await db.products.find_one({"slug": slug}, {"_id": 0})
    if not item:
        raise HTTPException(status_code=404, detail="Product not found")
    return item


@api_router.get("/settings", response_model=Settings)
async def get_settings():
    s = await db.settings.find_one({"id": "singleton"}, {"_id": 0, "id": 0})
    if not s:
        raise HTTPException(status_code=404, detail="Settings not found")
    return s


@api_router.post("/orders/request", response_model=OrderRequest)
async def create_order_request(payload: OrderRequestCreate, request: Request):
    ip = request.client.host if request.client else "unknown"
    await rate_limit_check(
        ip=ip,
        bucket="orders_request",
        limit=ORDER_RATE_LIMIT_MAX,
        window_seconds=ORDER_RATE_LIMIT_WINDOW_SECONDS,
    )

    if not payload.items:
        raise HTTPException(status_code=400, detail="Cart cannot be empty")

    product_ids = [i.product_id for i in payload.items]
    products = await db.products.find(
        {"id": {"$in": product_ids}}, {"_id": 0}
    ).to_list(len(product_ids))
    pmap = {p["id"]: p for p in products}

    missing = [pid for pid in product_ids if pid not in pmap]
    if missing:
        raise HTTPException(status_code=400, detail=f"Unknown product(s): {missing}")

    inactive = [p["name"] for p in products if not p.get("is_active", True)]
    if inactive:
        raise HTTPException(status_code=400, detail=f"Inactive product(s): {inactive}")

    items: List[dict] = []
    subtotal = 0
    for i in payload.items:
        p = pmap[i.product_id]
        line = {
            "product_id": p["id"],
            "name": p["name"],
            "price": int(p["price"]),
            "quantity": i.quantity,
            "unit": p["unit"],
        }
        subtotal += line["price"] * line["quantity"]
        items.append(line)

    settings_doc = await db.settings.find_one({"id": "singleton"}, {"_id": 0, "id": 0}) or DEFAULT_SETTINGS
    threshold = int(settings_doc["free_delivery_threshold"])
    fee = int(settings_doc["delivery_fee"])
    delivery_fee = 0 if subtotal >= threshold else fee
    total = subtotal + delivery_fee

    order = {
        "id": str(uuid.uuid4()),
        "customer_name": payload.customer_name.strip(),
        "phone": payload.phone.strip(),
        "address": payload.address.strip(),
        "notes": (payload.notes or "").strip(),
        "items": items,
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "total": total,
        "status": "requested",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.orders.insert_one({**order})
    logger.info(
        "[ftf-event] order_created id=%s total=%d items=%d",
        order["id"], order["total"], len(items),
    )
    return order


@api_router.get(
    "/orders/{order_id}",
    response_model=OrderRequest,
    dependencies=[Depends(get_current_admin)],
)
async def get_order(order_id: str):
    item = await db.orders.find_one({"id": order_id}, {"_id": 0})
    if not item:
        raise HTTPException(status_code=404, detail="Order not found")
    if "subtotal" not in item:
        item["subtotal"] = item.get("total", 0)
    if "delivery_fee" not in item:
        item["delivery_fee"] = 0
    return item


# ---------- Auth routes ----------
def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=JWT_COOKIE,
        value=token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=JWT_TTL_HOURS * 3600,
        path="/",
    )


def _clear_session_cookie(response: Response) -> None:
    response.delete_cookie(key=JWT_COOKIE, path="/")


@api_router.post("/auth/login", response_model=AdminMe)
async def auth_login(payload: LoginInput, request: Request, response: Response):
    ip = request.client.host if request.client else "unknown"
    username = payload.username.strip().lower()

    await bf_check(ip, username)

    user = await db.users.find_one({"username": username})
    if not user or not verify_password(payload.password, user["password_hash"]):
        await bf_register_failure(ip, username)
        logger.warning("[ftf-event] login_failed ip=%s username=%s", ip, username)
        raise HTTPException(status_code=401, detail="Invalid username or password")

    await bf_clear(ip, username)
    token = create_access_token(user["id"], user["username"])
    _set_session_cookie(response, token)
    logger.info("[ftf-event] login_success ip=%s username=%s user_id=%s", ip, username, user["id"])
    return {"id": user["id"], "username": user["username"], "role": user.get("role", "admin")}


@api_router.post("/auth/logout")
async def auth_logout(response: Response):
    _clear_session_cookie(response)
    return {"ok": True}


@api_router.get("/auth/me", response_model=AdminMe)
async def auth_me(current: dict = Depends(get_current_admin)):
    return {"id": current["id"], "username": current["username"], "role": current.get("role", "admin")}


# ---------- Admin-protected routes ----------
@api_router.patch("/products/{product_id}", response_model=Product, dependencies=[Depends(get_current_admin)])
async def update_product(product_id: str, payload: ProductUpdate):
    update = {k: v for k, v in payload.model_dump().items() if v is not None}
    if not update:
        raise HTTPException(status_code=400, detail="No fields to update")
    result = await db.products.find_one_and_update(
        {"id": product_id},
        {"$set": update},
        projection={"_id": 0},
        return_document=True,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Product not found")
    return result


@api_router.patch("/settings", response_model=Settings, dependencies=[Depends(get_current_admin)])
async def update_settings(payload: SettingsUpdate):
    update = {k: v for k, v in payload.model_dump().items() if v is not None}
    if not update:
        raise HTTPException(status_code=400, detail="No fields to update")
    await db.settings.update_one(
        {"id": "singleton"},
        {"$set": update, "$setOnInsert": {"id": "singleton"}},
        upsert=True,
    )
    s = await db.settings.find_one({"id": "singleton"}, {"_id": 0, "id": 0})
    return s


@api_router.get(
    "/admin/orders",
    response_model=List[OrderRequest],
    dependencies=[Depends(get_current_admin)],
)
async def admin_list_orders(status: Optional[str] = None, limit: int = 100):
    q: dict = {}
    if status:
        q["status"] = status
    items = (
        await db.orders.find(q, {"_id": 0})
        .sort("created_at", -1)
        .to_list(limit)
    )
    for o in items:
        if "subtotal" not in o:
            o["subtotal"] = o.get("total", 0)
        if "delivery_fee" not in o:
            o["delivery_fee"] = 0
    return items


@api_router.patch(
    "/admin/orders/{order_id}/status",
    response_model=OrderRequest,
    dependencies=[Depends(get_current_admin)],
)
async def admin_update_order_status(order_id: str, payload: OrderStatusUpdate):
    result = await db.orders.find_one_and_update(
        {"id": order_id},
        {"$set": {"status": payload.status}},
        projection={"_id": 0},
        return_document=True,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Order not found")
    if "subtotal" not in result:
        result["subtotal"] = result.get("total", 0)
    if "delivery_fee" not in result:
        result["delivery_fee"] = 0
    logger.info(
        "[ftf-event] order_status_changed id=%s status=%s",
        result["id"], result["status"],
    )
    return result


app.include_router(api_router)
