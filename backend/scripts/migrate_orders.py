"""One-shot migration: back-fill legacy orders missing subtotal/delivery_fee.

Run from /app/backend:
    python -m scripts.migrate_orders
"""

import asyncio
import os
from pathlib import Path
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

ROOT_DIR = Path(__file__).parent.parent
load_dotenv(ROOT_DIR / ".env")


async def main() -> None:
    client = AsyncIOMotorClient(os.environ["MONGO_URL"])
    db = client[os.environ["DB_NAME"]]

    settings = await db.settings.find_one({"id": "singleton"}, {"_id": 0}) or {
        "free_delivery_threshold": 999,
        "delivery_fee": 60,
    }
    threshold = int(settings["free_delivery_threshold"])
    default_fee = int(settings["delivery_fee"])

    cursor = db.orders.find(
        {
            "$or": [
                {"subtotal": {"$exists": False}},
                {"delivery_fee": {"$exists": False}},
            ]
        },
        {"_id": 0},
    )
    total = 0
    async for order in cursor:
        items = order.get("items", [])
        subtotal = sum(int(i.get("price", 0)) * int(i.get("quantity", 0)) for i in items)
        # Preserve the original `total` — work out the delivery_fee that fits.
        legacy_total = int(order.get("total", subtotal))
        delivery_fee = legacy_total - subtotal
        if delivery_fee < 0:
            # Legacy order's "total" was really just the subtotal.
            delivery_fee = 0 if subtotal >= threshold else default_fee
            legacy_total = subtotal + delivery_fee
        await db.orders.update_one(
            {"id": order["id"]},
            {
                "$set": {
                    "subtotal": subtotal,
                    "delivery_fee": delivery_fee,
                    "total": legacy_total,
                }
            },
        )
        total += 1
        print(f"migrated order {order['id'][:8]} subtotal={subtotal} delivery={delivery_fee} total={legacy_total}")

    print(f"done. migrated {total} order(s).")
    client.close()


if __name__ == "__main__":
    asyncio.run(main())
