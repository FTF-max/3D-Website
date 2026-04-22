from fastapi import FastAPI, APIRouter, HTTPException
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

app = FastAPI(title="From The Farmer API")
api_router = APIRouter(prefix="/api")

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


# ---------- Models ----------
class Product(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    slug: str
    name: str
    category: str  # Rice, Pulses, Spices, Sweeteners, Honey
    zone: str      # rice, pulses, spices, jaggery, honey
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
    items: List[OrderItem]


class OrderRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    customer_name: str
    phone: str
    address: str
    notes: str
    items: List[OrderItem]
    total: int
    status: str
    created_at: str


# ---------- Seed data ----------
SEED_PRODUCTS: List[dict] = [
    {
        "id": str(uuid.uuid4()),
        "slug": "sona-masoori-rice",
        "name": "Sona Masoori Rice",
        "category": "Rice",
        "zone": "rice",
        "farmer_name": "Venkatesh Reddy",
        "village": "Nalgonda, Telangana",
        "state": "Telangana",
        "batch_id": "SM-2025-11-A",
        "harvest": "November 2025",
        "description": "Everyday medium-grain staple. Light, non-sticky, cooks fluffy — the rice most South Indian homes eat daily.",
        "differentiator": "Balanced softness. Best for plain rice, curd rice, sambar rice.",
        "price": 185,
        "unit": "5 kg",
        "availability": "In season",
        "image_url": "https://images.pexels.com/photos/8251404/pexels-photo-8251404.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
    },
    {
        "id": str(uuid.uuid4()),
        "slug": "navara-rice",
        "name": "Navara Rice",
        "category": "Rice",
        "zone": "rice",
        "farmer_name": "Ramachandran Nair",
        "village": "Palakkad, Kerala",
        "state": "Kerala",
        "batch_id": "NV-2025-10-A",
        "harvest": "October 2025",
        "description": "Rare traditional red rice variety used for over 2,000 years in Kerala, including in Ayurveda.",
        "differentiator": "Nutty, medicinal heritage grain. Small harvest, cooked slow.",
        "price": 620,
        "unit": "1 kg",
        "availability": "Limited harvest",
        "image_url": "https://images.pexels.com/photos/4110251/pexels-photo-4110251.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
    },
    {
        "id": str(uuid.uuid4()),
        "slug": "mysore-mallige-rice",
        "name": "Mysore Mallige Rice",
        "category": "Rice",
        "zone": "rice",
        "farmer_name": "Siddalingappa",
        "village": "Mandya, Karnataka",
        "state": "Karnataka",
        "batch_id": "MM-2025-12-A",
        "harvest": "December 2025",
        "description": "Short-grain aromatic rice named after the jasmine of Mysore. Soft, fragrant, a Sunday-meal rice.",
        "differentiator": "Floral aroma. Pairs with bisi bele bath and coconut curries.",
        "price": 295,
        "unit": "5 kg",
        "availability": "In season",
        "image_url": "https://images.pexels.com/photos/33680474/pexels-photo-33680474.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
    },
    {
        "id": str(uuid.uuid4()),
        "slug": "narayana-kamini-rice",
        "name": "Narayana Kamini Rice",
        "category": "Rice",
        "zone": "rice",
        "farmer_name": "Sujatha Devi",
        "village": "East Godavari, Andhra Pradesh",
        "state": "Andhra Pradesh",
        "batch_id": "NK-2025-11-A",
        "harvest": "November 2025",
        "description": "Slender, polished Andhra rice variety. Light body, separates well after cooking.",
        "differentiator": "Ideal for everyday meals, biryani, pulao. Less starch than Basmati.",
        "price": 225,
        "unit": "5 kg",
        "availability": "In season",
        "image_url": "https://images.pexels.com/photos/4110256/pexels-photo-4110256.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
    },
    {
        "id": str(uuid.uuid4()),
        "slug": "kujipathiri-rice",
        "name": "Kujipathiri Rice",
        "category": "Rice",
        "zone": "rice",
        "farmer_name": "Abdul Rahman",
        "village": "Malappuram, Kerala",
        "state": "Kerala",
        "batch_id": "KP-2025-10-A",
        "harvest": "October 2025",
        "description": "Traditional Malabar rice used for pathiri and Mappila cuisine. Soft, slightly sticky, ground-friendly.",
        "differentiator": "Regional heirloom rice. Grinds into silky batter.",
        "price": 340,
        "unit": "2 kg",
        "availability": "Seasonal batch",
        "image_url": "https://images.pexels.com/photos/4110257/pexels-photo-4110257.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
    },
    {
        "id": str(uuid.uuid4()),
        "slug": "toor-dal",
        "name": "Toor Dal",
        "category": "Pulses",
        "zone": "pulses",
        "farmer_name": "Maruti Patil",
        "village": "Latur, Maharashtra",
        "state": "Maharashtra",
        "batch_id": "TD-2025-12-A",
        "harvest": "December 2025",
        "description": "Sun-dried split toor dal from dryland Marathwada farms. Minimal polishing.",
        "differentiator": "Cooks quickly, keeps a thick body in sambar and varan.",
        "price": 230,
        "unit": "1 kg",
        "availability": "In season",
        "image_url": "https://images.pexels.com/photos/34940646/pexels-photo-34940646.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
    },
    {
        "id": str(uuid.uuid4()),
        "slug": "moong-dal",
        "name": "Moong Dal",
        "category": "Pulses",
        "zone": "pulses",
        "farmer_name": "Kiran Jadhav",
        "village": "Jalna, Maharashtra",
        "state": "Maharashtra",
        "batch_id": "MD-2025-11-A",
        "harvest": "November 2025",
        "description": "Yellow split moong, sun-dried on the farm. Light and digestible.",
        "differentiator": "Clean taste, cooks in 15 minutes. For khichdi and light dals.",
        "price": 175,
        "unit": "1 kg",
        "availability": "In season",
        "image_url": "https://images.pexels.com/photos/1537169/pexels-photo-1537169.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
    },
    {
        "id": str(uuid.uuid4()),
        "slug": "guntur-red-chilli-powder",
        "name": "Guntur Red Chilli Powder",
        "category": "Spices",
        "zone": "spices",
        "farmer_name": "Rajesh Kumar",
        "village": "Guntur, Andhra Pradesh",
        "state": "Andhra Pradesh",
        "batch_id": "GRC-2025-12-A",
        "harvest": "December 2025",
        "description": "Sun-dried Guntur Sannam chillies, stone-ground at the village mill. Bold heat and deep red colour.",
        "differentiator": "Sharper heat than Kashmiri. Defining flavour of Andhra cooking.",
        "price": 320,
        "unit": "500 g",
        "availability": "Fresh batch",
        "image_url": "https://images.pexels.com/photos/5107129/pexels-photo-5107129.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
    },
    {
        "id": str(uuid.uuid4()),
        "slug": "turmeric-powder",
        "name": "Salem Turmeric Powder",
        "category": "Spices",
        "zone": "spices",
        "farmer_name": "Saraswathi Amma",
        "village": "Erode, Tamil Nadu",
        "state": "Tamil Nadu",
        "batch_id": "TP-2025-11-A",
        "harvest": "November 2025",
        "description": "Erode turmeric rhizomes, boiled, sun-dried and stone-ground. High curcumin content.",
        "differentiator": "Deep mustard colour, earthy aroma. No added colourants.",
        "price": 210,
        "unit": "500 g",
        "availability": "In stock",
        "image_url": "https://images.pexels.com/photos/4198019/pexels-photo-4198019.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
    },
    {
        "id": str(uuid.uuid4()),
        "slug": "natural-jaggery",
        "name": "Natural Jaggery",
        "category": "Sweeteners",
        "zone": "jaggery",
        "farmer_name": "Shivkumar Bhosale",
        "village": "Kolhapur, Maharashtra",
        "state": "Maharashtra",
        "batch_id": "JG-2025-12-A",
        "harvest": "December 2025",
        "description": "Open-pan, wood-fire cooked sugarcane jaggery. Grainy, dark amber blocks.",
        "differentiator": "Deep molasses flavour. No sulphur, no chemical clarifiers.",
        "price": 140,
        "unit": "1 kg",
        "availability": "Fresh batch",
        "image_url": "https://images.pexels.com/photos/35766359/pexels-photo-35766359.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
    },
    {
        "id": str(uuid.uuid4()),
        "slug": "raw-forest-honey",
        "name": "Raw Forest Honey",
        "category": "Honey",
        "zone": "honey",
        "farmer_name": "Pradeep Gowda",
        "village": "Chikmagalur, Karnataka",
        "state": "Karnataka",
        "batch_id": "FH-2025-10-A",
        "harvest": "October 2025",
        "description": "Wild forest honey collected by tribal beekeepers from the Western Ghats. Unfiltered, unheated.",
        "differentiator": "Dark, multi-floral, slightly smoky. Crystallises naturally in winter.",
        "price": 485,
        "unit": "500 g",
        "availability": "Limited harvest",
        "image_url": "https://images.unsplash.com/photo-1525695768470-d4da43aaa5d5?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NjA1NjZ8MHwxfHNlYXJjaHw0fHxyYXclMjBuYXR1cmFsJTIwaG9uZXklMjBqYXIlMjBmYXJtfGVufDB8fHx8MTc3Njg3MDQyMXww&ixlib=rb-4.1.0&q=85",
    },
]


async def seed_products():
    count = await db.products.count_documents({})
    if count == 0:
        await db.products.insert_many([{**p} for p in SEED_PRODUCTS])
        logger.info(f"Seeded {len(SEED_PRODUCTS)} products")


# ---------- Routes ----------
@api_router.get("/")
async def root():
    return {"message": "From The Farmer API", "status": "ok"}


@api_router.get("/products", response_model=List[Product])
async def list_products(zone: Optional[str] = None, category: Optional[str] = None):
    q = {}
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


@api_router.post("/orders/request", response_model=OrderRequest)
async def create_order_request(payload: OrderRequestCreate):
    if not payload.items:
        raise HTTPException(status_code=400, detail="Cart cannot be empty")
    total = sum(i.price * i.quantity for i in payload.items)
    order = {
        "id": str(uuid.uuid4()),
        "customer_name": payload.customer_name.strip(),
        "phone": payload.phone.strip(),
        "address": payload.address.strip(),
        "notes": (payload.notes or "").strip(),
        "items": [i.model_dump() for i in payload.items],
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
    await seed_products()


@app.on_event("shutdown")
async def on_shutdown():
    client.close()
