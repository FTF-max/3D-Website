"""Iteration 6 backend tests — public rate-limit on POST /api/orders/request.

Covers:
1. 30 valid orders/hour per client IP return 200, 31st returns 429.
2. Per-IP isolation: a different X-Forwarded-For is unaffected.
3. Mongo has TTL index on db.rate_limit_events.expires_at + compound (bucket,ip,created_at).
4. Rate-limit triggers BEFORE payload validation (empty items yield 429 when capped).
5. [ftf-event] rate_limited log line emitted with expected format.
6. Rate-limit does NOT affect admin endpoints (PATCH products/settings, GET admin orders).
7. Rate-limit does NOT affect public read endpoints (GET products, settings).
8. POST /api/auth/login NOT affected by this limiter (still governed by brute-force).
9. Iteration-5 intact: admin cookie required on GET /api/orders/{id}; CSP present.
10. Module-level env-var read verified by code inspection.
11. Cleanup: TEST_* orders + test rate_limit_events pruned.
"""
import os
import re
import time
import asyncio
import pytest
import requests
from motor.motor_asyncio import AsyncIOMotorClient

BASE_URL = os.environ.get(
    "REACT_APP_BACKEND_URL", "https://farm-to-table-330.preview.emergentagent.com"
).rstrip("/")
API = f"{BASE_URL}/api"
ADMIN_USER = "admin"
ADMIN_PASS = "fromthefarmer-2026"
LOG_FILE = "/var/log/supervisor/backend.err.log"

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "test_database")


# ---------------- helpers ----------------
def _xff_headers(ip: str) -> dict:
    return {"X-Forwarded-For": ip, "Content-Type": "application/json"}


def _admin_session():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"username": ADMIN_USER, "password": ADMIN_PASS})
    assert r.status_code == 200, f"admin login failed: {r.status_code} {r.text}"
    return s


def _read_log_tail(n_bytes: int = 20000) -> str:
    try:
        with open(LOG_FILE, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - n_bytes))
            return f.read().decode("utf-8", errors="replace")
    except FileNotFoundError:
        return ""


def _sona_product_id() -> str:
    r = requests.get(f"{API}/products/sona-masoori-rice")
    assert r.status_code == 200, r.text
    return r.json()["id"]


def _reset_ip(ip: str):
    """Remove any rate_limit_events for a synthetic IP so a test starts fresh."""
    async def _run():
        client = AsyncIOMotorClient(MONGO_URL)
        db = client[DB_NAME]
        await db.rate_limit_events.delete_many({"ip": ip})
        client.close()
    asyncio.get_event_loop().run_until_complete(_run()) if False else asyncio.run(_run())


def _order_payload(product_id: str, name_suffix: str) -> dict:
    return {
        "customer_name": f"TEST_Iter6_{name_suffix}",
        "phone": "9999900006",
        "address": "Iter6 rate-limit test, Bengaluru 560001",
        "notes": "iter6 rl",
        "items": [{"product_id": product_id, "quantity": 1}],
    }


@pytest.fixture(scope="module")
def product_id():
    return _sona_product_id()


@pytest.fixture(scope="module")
def admin():
    return _admin_session()


# ---------------- (1) 30 OK + 31st 429 ----------------
class TestRateLimitThreshold:
    def test_30_allowed_31st_blocked(self, product_id):
        ip = "11.22.33.55"
        _reset_ip(ip)
        for i in range(30):
            payload = _order_payload(product_id, f"Threshold_{i}")
            r = requests.post(f"{API}/orders/request", json=payload, headers=_xff_headers(ip))
            assert r.status_code == 200, f"req {i+1}/30 failed: {r.status_code} {r.text}"
        # 31st should be 429
        r = requests.post(
            f"{API}/orders/request",
            json=_order_payload(product_id, "Threshold_31"),
            headers=_xff_headers(ip),
        )
        assert r.status_code == 429, f"expected 429, got {r.status_code} {r.text}"
        body = r.json()
        assert body.get("detail") == "Too many requests. Please try again later."


# ---------------- (2) per-IP isolation ----------------
class TestPerIpIsolation:
    def test_other_ip_unaffected(self, product_id):
        ip = "22.33.44.55"
        _reset_ip(ip)
        r = requests.post(
            f"{API}/orders/request",
            json=_order_payload(product_id, "OtherIp"),
            headers=_xff_headers(ip),
        )
        assert r.status_code == 200, f"other-IP first req should pass: {r.status_code} {r.text}"


# ---------------- (3) TTL + compound indexes exist ----------------
class TestRateLimitIndexes:
    def test_ttl_and_compound_indexes(self):
        async def _run():
            client = AsyncIOMotorClient(MONGO_URL)
            db = client[DB_NAME]
            info = await db.rate_limit_events.index_information()
            client.close()
            return info

        info = asyncio.run(_run())
        # TTL index on expires_at w/ expireAfterSeconds=0
        ttl = [v for v in info.values() if v.get("key") == [("expires_at", 1)]]
        assert ttl, f"no TTL index on expires_at; have: {list(info.keys())}"
        assert ttl[0].get("expireAfterSeconds") == 0, f"expireAfterSeconds != 0: {ttl[0]}"
        # compound (bucket,ip,created_at desc)
        compound = [
            v for v in info.values()
            if v.get("key") == [("bucket", 1), ("ip", 1), ("created_at", -1)]
        ]
        assert compound, f"no compound index on (bucket,ip,created_at); have: {list(info.values())}"


# ---------------- (4) rate-limit fires before payload validation ----------------
class TestRateLimitBeforeValidation:
    def test_empty_cart_returns_429_when_capped(self, product_id):
        ip = "33.44.55.66"
        _reset_ip(ip)
        # fill to cap
        for i in range(30):
            r = requests.post(
                f"{API}/orders/request",
                json=_order_payload(product_id, f"BeforeVal_{i}"),
                headers=_xff_headers(ip),
            )
            assert r.status_code == 200, f"setup req {i+1} failed: {r.status_code}"
        # now send an invalid payload — empty items[] would normally be 400
        bad = {
            "customer_name": "TEST_Iter6_BadAfterCap",
            "phone": "9999900006",
            "address": "nowhere",
            "notes": "",
            "items": [],
        }
        r = requests.post(f"{API}/orders/request", json=bad, headers=_xff_headers(ip))
        assert r.status_code == 429, f"expected 429 before validation, got {r.status_code} {r.text}"
        assert r.json().get("detail") == "Too many requests. Please try again later."


# ---------------- (5) [ftf-event] log line ----------------
class TestRateLimitLogLine:
    def test_event_log_format(self, product_id):
        ip = "44.55.66.77"
        _reset_ip(ip)
        for i in range(30):
            r = requests.post(
                f"{API}/orders/request",
                json=_order_payload(product_id, f"LogLine_{i}"),
                headers=_xff_headers(ip),
            )
            assert r.status_code == 200
        # trigger 429
        r = requests.post(
            f"{API}/orders/request",
            json=_order_payload(product_id, "LogLine_trigger"),
            headers=_xff_headers(ip),
        )
        assert r.status_code == 429
        time.sleep(1.0)  # allow log flush
        log = _read_log_tail(30000)
        pattern = re.compile(
            rf"\[ftf-event\] rate_limited bucket=orders_request ip={re.escape(ip)} count=\d+ limit=30"
        )
        assert pattern.search(log), (
            f"expected rate_limited log line for ip={ip} not found. "
            f"Tail snippet:\n{log[-3000:]}"
        )


# ---------------- (6) admin endpoints not capped ----------------
class TestAdminEndpointsNotCapped:
    def test_admin_endpoints_ignore_rate_limit(self, admin, product_id):
        # Use the same IP for admin calls — admin endpoints should not consume/check the bucket.
        ip = "55.66.77.88"
        _reset_ip(ip)
        # exhaust public bucket for this IP first
        for i in range(30):
            r = requests.post(
                f"{API}/orders/request",
                json=_order_payload(product_id, f"AdminProbe_{i}"),
                headers=_xff_headers(ip),
            )
            assert r.status_code == 200
        # public is now capped
        r = requests.post(
            f"{API}/orders/request",
            json=_order_payload(product_id, "AdminProbe_trigger"),
            headers=_xff_headers(ip),
        )
        assert r.status_code == 429
        # admin endpoints — add the same XFF to prove per-IP bucket is not shared
        xff = {"X-Forwarded-For": ip}
        # capture current delivery_fee so we restore it after mutation
        orig = requests.get(f"{API}/settings").json()
        orig_fee = int(orig["delivery_fee"])
        r = admin.get(f"{API}/admin/orders", headers=xff)
        assert r.status_code == 200, f"GET /api/admin/orders failed: {r.status_code} {r.text}"
        r = admin.patch(f"{API}/settings", json={"delivery_fee": orig_fee + 1}, headers=xff)
        assert r.status_code == 200, f"PATCH /api/settings failed: {r.status_code} {r.text}"
        # restore original delivery_fee so other tests aren't polluted
        admin.patch(f"{API}/settings", json={"delivery_fee": orig_fee}, headers=xff)
        # products listing + patch
        r = admin.get(f"{API}/products?include_inactive=true", headers=xff)
        assert r.status_code == 200
        pid = r.json()[0]["id"]
        r = admin.patch(f"{API}/products/{pid}", json={"is_active": True}, headers=xff)
        assert r.status_code == 200, f"PATCH /api/products/{{id}} failed: {r.status_code} {r.text}"


# ---------------- (7) public reads not capped ----------------
class TestPublicReadsNotCapped:
    def test_public_reads_uncapped(self):
        ip = "66.77.88.99"
        _reset_ip(ip)
        xff = {"X-Forwarded-For": ip}
        # >30 hits to public GETs must all pass
        for _ in range(35):
            r = requests.get(f"{API}/products", headers=xff)
            assert r.status_code == 200
        for _ in range(35):
            r = requests.get(f"{API}/products/farm-to-table-330", headers=xff)
            # either 200 or 404 — both mean the read endpoint itself isn't rate-limited
            assert r.status_code in (200, 404), r.status_code
        for _ in range(35):
            r = requests.get(f"{API}/settings", headers=xff)
            assert r.status_code == 200


# ---------------- (8) login not affected by this limiter ----------------
class TestLoginNotAffectedByOrderLimiter:
    def test_login_uses_brute_force_not_order_limit(self):
        ip = "77.88.99.10"
        _reset_ip(ip)
        xff = {"X-Forwarded-For": ip, "Content-Type": "application/json"}
        # Valid logins would just succeed — the interesting test is that the
        # *order* bucket doesn't impact login. Send 10 successful logins from the same IP.
        # We intentionally use the real admin creds so we don't trip brute-force.
        for _ in range(10):
            r = requests.post(
                f"{API}/auth/login",
                json={"username": ADMIN_USER, "password": ADMIN_PASS},
                headers=xff,
            )
            assert r.status_code == 200, f"login blocked unexpectedly: {r.status_code} {r.text}"
        # And the bucket for orders_request on this IP is still empty.
        # (one order request should pass)
        pid = _sona_product_id()
        r = requests.post(
            f"{API}/orders/request",
            json=_order_payload(pid, "LoginIsolation"),
            headers={"X-Forwarded-For": ip, "Content-Type": "application/json"},
        )
        assert r.status_code == 200, f"order after many logins failed: {r.status_code} {r.text}"


# ---------------- (9) iter-5 still intact ----------------
class TestIter5Intact:
    def test_get_order_requires_admin_cookie(self, admin, product_id):
        # Create an order via admin to have a known id
        r = requests.post(
            f"{API}/orders/request",
            json=_order_payload(product_id, "Iter5Recheck"),
            headers=_xff_headers("88.99.10.11"),
        )
        assert r.status_code == 200
        oid = r.json()["id"]
        # public read denied
        r = requests.get(f"{API}/orders/{oid}")
        assert r.status_code == 401, r.status_code
        # admin allowed
        r = admin.get(f"{API}/orders/{oid}")
        assert r.status_code == 200
        body = r.json()
        for k in ("subtotal", "delivery_fee", "total"):
            assert k in body, f"missing {k} in order body"

    def test_csp_header_present(self):
        r = requests.get(f"{API}/products")
        csp = r.headers.get("content-security-policy")
        assert csp, f"CSP header missing; headers={dict(r.headers)}"
        assert "default-src" in csp.lower()


# ---------------- (10) env-var read at module load ----------------
class TestEnvVarOverrideCodeShape:
    def test_module_reads_env_on_import(self):
        # Source-level inspection; the module is already imported by the running server,
        # but we can assert the constants expression exists in source so a future edit
        # that removes the env read would fail CI.
        with open("/app/backend/server.py", "r", encoding="utf-8") as f:
            src = f.read()
        assert 'os.environ.get("ORDER_RATE_LIMIT_MAX"' in src
        assert 'os.environ.get("ORDER_RATE_LIMIT_WINDOW_SECONDS"' in src
        assert "ORDER_RATE_LIMIT_MAX = int(" in src
        assert "ORDER_RATE_LIMIT_WINDOW_SECONDS = int(" in src


# ---------------- (11) cleanup test-generated data ----------------
class TestCleanup:
    def test_cleanup_test_orders_and_events(self):
        async def _run():
            client = AsyncIOMotorClient(MONGO_URL)
            db = client[DB_NAME]
            o_res = await db.orders.delete_many({"customer_name": {"$regex": "^TEST_Iter6_"}})
            # clean all synthetic IPs used in this file
            ips = [
                "11.22.33.55", "22.33.44.55", "33.44.55.66", "44.55.66.77",
                "55.66.77.88", "66.77.88.99", "77.88.99.10", "88.99.10.11",
            ]
            rl_res = await db.rate_limit_events.delete_many({"ip": {"$in": ips}})
            client.close()
            return o_res.deleted_count, rl_res.deleted_count

        o_n, rl_n = asyncio.run(_run())
        print(f"cleanup: removed {o_n} TEST_ orders, {rl_n} rate_limit_events")
        assert o_n >= 0
        assert rl_n >= 0
