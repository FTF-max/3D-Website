from fastapi import FastAPI, APIRouter, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from pathlib import Path
from datetime import datetime, timezone
import os
import uuid
import logging

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")

app = FastAPI(title="From The Farmer API")
api_router = APIRouter(prefix="/api")

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


# ---------- Auth ----------
async def verify_admin(x_admin_token: Optional[str] = Header(default=None)):
    if not ADMIN_TOKEN:
        raise HTTPException(status_code=500, detail="Admin token not configured")
    if not x_admin_token or x_admin_token != ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return True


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


async def seed():
    if await db.products.count_documents({}) == 0:
        docs = [{"id": str(uuid.uuid4()), "is_active": True, **p} for p in SEED_PRODUCTS]
        await db.products.insert_many(docs)
        logger.info(f"Seeded {len(docs)} products")
    if await db.settings.count_documents({}) == 0:
        await db.settings.insert_one({"id": "singleton", **DEFAULT_SETTINGS})
        logger.info("Seeded default settings")


# ---------- Public Routes ----------
@api_router.get("/")
async def root():
    return {"message": "From The Farmer API", "status": "ok"}


@api_router.get("/products", response_model=List[Product])
async def list_products(
    zone: Optional[str] = None,
    category: Optional[str] = None,
    include_inactive: bool = False,
    x_admin_token: Optional[str] = Header(default=None),
):
    q = {}
    if include_inactive:
        # Protected: only admin can list inactive products.
        if not ADMIN_TOKEN or x_admin_token != ADMIN_TOKEN:
            raise HTTPException(status_code=401, detail="Unauthorized")
    else:
        q["is_active"] = True
    if zone:
        q["zone"] = zone
    if category:
        q["category"] = category
    items = await db.products.find(q, {"_id": 0}).to_list(100)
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
async def create_order_request(payload: OrderRequestCreate):
    if not payload.items:
        raise HTTPException(status_code=400, detail="Cart cannot be empty")

    # Re-fetch authoritative prices from DB — ignore any client-supplied price.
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
    return order


@api_router.get("/orders/{order_id}", response_model=OrderRequest)
async def get_order(order_id: str):
    item = await db.orders.find_one({"id": order_id}, {"_id": 0})
    if not item:
        raise HTTPException(status_code=404, detail="Order not found")
    return item


# ---------- Admin Routes (protected) ----------
@api_router.post("/admin/login")
async def admin_login(_: bool = Depends(verify_admin)):
    return {"ok": True}


@api_router.patch("/products/{product_id}", response_model=Product, dependencies=[Depends(verify_admin)])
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


@api_router.patch("/settings", response_model=Settings, dependencies=[Depends(verify_admin)])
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


@api_router.get("/admin/orders", response_model=List[OrderRequest], dependencies=[Depends(verify_admin)])
async def admin_list_orders(status: Optional[str] = None, limit: int = 100):
    q = {}
    if status:
        q["status"] = status
    items = (
        await db.orders.find(q, {"_id": 0})
        .sort("created_at", -1)
        .to_list(limit)
    )
    # Back-fill subtotal/delivery_fee for legacy orders missing those fields.
    for o in items:
        if "subtotal" not in o:
            o["subtotal"] = o.get("total", 0)
        if "delivery_fee" not in o:
            o["delivery_fee"] = 0
    return items


@api_router.patch(
    "/admin/orders/{order_id}/status",
    response_model=OrderRequest,
    dependencies=[Depends(verify_admin)],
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
    return result


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def on_startup():
    await seed()


@app.on_event("shutdown")
async def on_shutdown():
    client.close()
