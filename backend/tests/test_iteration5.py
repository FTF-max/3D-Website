"""Iteration 5 backend tests:
1. GET /api/orders/{id} now requires admin cookie
2. ProxyHeadersMiddleware: brute-force lockout keys on real client IP via X-Forwarded-For
3. lifespan no longer calls backfill_orders
4. Structured [ftf-event] log lines for login + order lifecycle
5. Standalone migrate_orders.py still runnable
"""
import os
import re
import subprocess
import time
import uuid
import pytest
import requests

BASE_URL = os.environ.get(
    "REACT_APP_BACKEND_URL", "https://farm-to-table-330.preview.emergentagent.com"
).rstrip("/")
API = f"{BASE_URL}/api"
ADMIN_USER = "admin"
ADMIN_PASS = "fromthefarmer-2026"
LOG_FILE = "/var/log/supervisor/backend.err.log"


# ---------- helpers ----------
def _admin_session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{API}/auth/login", json={"username": ADMIN_USER, "password": ADMIN_PASS})
    assert r.status_code == 200, f"Admin login failed: {r.status_code} {r.text}"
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


@pytest.fixture(scope="module")
def admin():
    return _admin_session()


# ---------- (1) GET /api/orders/{id} auth ----------
class TestOrderByIdAuth:
    def _create_order(self, admin):
        sona = requests.get(f"{API}/products/sona-masoori-rice").json()
        payload = {
            "customer_name": "TEST_Iter5_OrderAuth",
            "phone": "9999900001",
            "address": "Iter5 test address, Bengaluru 560001",
            "notes": "auth test",
            "items": [{"product_id": sona["id"], "quantity": 1}],
        }
        r = requests.post(f"{API}/orders/request", json=payload)
        assert r.status_code == 200, r.text
        return r.json()

    def test_unauth_get_order_returns_401(self, admin):
        order = self._create_order(admin)
        r = requests.get(f"{API}/orders/{order['id']}")
        assert r.status_code == 401, f"expected 401 got {r.status_code} body={r.text}"

    def test_auth_get_order_returns_200_with_breakdown(self, admin):
        order = self._create_order(admin)
        r = admin.get(f"{API}/orders/{order['id']}")
        assert r.status_code == 200, r.text
        body = r.json()
        for k in ("subtotal", "delivery_fee", "total"):
            assert k in body, f"missing {k} in response"
        assert body["total"] == body["subtotal"] + body["delivery_fee"]
        assert body["id"] == order["id"]

    def test_auth_get_nonexistent_returns_404(self, admin):
        r = admin.get(f"{API}/orders/nonexistent-{uuid.uuid4()}")
        assert r.status_code == 404


# ---------- (2) ProxyHeadersMiddleware brute-force lockout ----------
class TestProxyHeadersBruteForce:
    def test_xff_keyed_lockout_429_on_6th(self):
        ip = f"5.6.7.{(int(time.time()) % 250) + 1}"
        username = f"TEST_xff_{uuid.uuid4().hex[:6]}"
        headers = {"Content-Type": "application/json", "X-Forwarded-For": ip}
        statuses = []
        for i in range(6):
            r = requests.post(
                f"{API}/auth/login",
                json={"username": username, "password": "wrong-pw"},
                headers=headers,
            )
            statuses.append(r.status_code)
        assert statuses[:5] == [401] * 5, f"expected 5x401 got {statuses}"
        assert statuses[5] == 429, f"expected 429 on 6th, got {statuses}"

    def test_lockout_is_per_ip_not_per_username(self):
        # Lock out username from one XFF
        ip_locked = f"6.7.8.{(int(time.time()) % 250) + 1}"
        username = f"TEST_perip_{uuid.uuid4().hex[:6]}"
        for _ in range(5):
            requests.post(
                f"{API}/auth/login",
                json={"username": username, "password": "wrong"},
                headers={"Content-Type": "application/json", "X-Forwarded-For": ip_locked},
            )
        # 6th from same IP -> 429
        r_locked = requests.post(
            f"{API}/auth/login",
            json={"username": username, "password": "wrong"},
            headers={"Content-Type": "application/json", "X-Forwarded-For": ip_locked},
        )
        assert r_locked.status_code == 429, f"expected lockout, got {r_locked.status_code}"
        # Same username, DIFFERENT IP -> should NOT be 429 (still 401 for wrong pw)
        ip_other = f"9.10.11.{(int(time.time()) % 250) + 1}"
        r_other = requests.post(
            f"{API}/auth/login",
            json={"username": username, "password": "wrong"},
            headers={"Content-Type": "application/json", "X-Forwarded-For": ip_other},
        )
        assert r_other.status_code == 401, f"expected 401 from new IP, got {r_other.status_code}"


# ---------- (3) Lifespan does not run backfill ----------
class TestLifespanNoBackfill:
    def test_server_source_lifespan_only_calls_expected(self):
        with open("/app/backend/server.py") as f:
            src = f.read()
        m = re.search(r"async def lifespan\([^)]*\):(.+?)yield", src, re.DOTALL)
        assert m, "lifespan body not found"
        body = m.group(1)
        # Strip comments (lines beginning with '#') so we only inspect actual calls.
        non_comment = "\n".join(
            ln for ln in body.splitlines() if not ln.strip().startswith("#")
        )
        assert "backfill_orders(" not in non_comment, "lifespan still CALLS backfill_orders"
        for required in ("ensure_indexes", "seed_products", "seed_settings", "seed_admin"):
            assert required in non_comment, f"lifespan missing {required}"

    def test_no_recent_backfilled_log_line(self):
        log = _read_log_tail(80000)
        # there should be NO 'Back-filled N legacy order' line in recent tail.
        # Old historical lines may exist; we only check the most recent restart segment.
        # Find last 'Application startup complete' marker if any
        marker_idx = log.rfind("Application startup complete")
        recent = log[marker_idx:] if marker_idx != -1 else log
        assert "Back-filled" not in recent, "Found 'Back-filled' line after latest restart"


# ---------- (4) Structured ftf-event logs ----------
class TestFtfEventLogs:
    def test_login_failed_log(self):
        ip = f"7.7.7.{(int(time.time()) % 240) + 5}"
        username = f"TEST_evlogfail_{uuid.uuid4().hex[:6]}"
        before = len(_read_log_tail(80000))
        r = requests.post(
            f"{API}/auth/login",
            json={"username": username, "password": "wrong"},
            headers={"Content-Type": "application/json", "X-Forwarded-For": ip},
        )
        assert r.status_code == 401
        time.sleep(0.5)
        log = _read_log_tail(80000)[max(0, before - 2000):]
        # Server lowercases usernames before logging
        pat = re.compile(rf"\[ftf-event\] login_failed ip=\S+ username={re.escape(username.lower())}")
        assert pat.search(log), f"login_failed event not found. tail={log[-2000:]!r}"

    def test_login_locked_log_on_5th(self):
        ip = f"8.8.8.{(int(time.time()) % 240) + 5}"
        username = f"TEST_evlock_{uuid.uuid4().hex[:6]}"
        for _ in range(5):
            requests.post(
                f"{API}/auth/login",
                json={"username": username, "password": "wrong"},
                headers={"Content-Type": "application/json", "X-Forwarded-For": ip},
            )
        time.sleep(0.5)
        log = _read_log_tail(120000)
        pat = re.compile(
            rf"\[ftf-event\] login_locked ip=\S+ username={re.escape(username.lower())} failures=5"
        )
        assert pat.search(log), "login_locked event not found"

    def test_login_success_log(self):
        ip = f"9.9.9.{(int(time.time()) % 240) + 5}"
        s = requests.Session()
        r = s.post(
            f"{API}/auth/login",
            json={"username": ADMIN_USER, "password": ADMIN_PASS},
            headers={"Content-Type": "application/json", "X-Forwarded-For": ip},
        )
        assert r.status_code == 200
        time.sleep(0.5)
        log = _read_log_tail(80000)
        pat = re.compile(rf"\[ftf-event\] login_success ip=\S+ username={ADMIN_USER} user_id=\S+")
        assert pat.search(log), "login_success event not found"

    def test_order_created_log(self, admin):
        sona = requests.get(f"{API}/products/sona-masoori-rice").json()
        payload = {
            "customer_name": "TEST_Iter5_EventLog",
            "phone": "9999900002",
            "address": "Iter5 evlog addr, Bengaluru 560001",
            "notes": "evlog",
            "items": [{"product_id": sona["id"], "quantity": 1}],
        }
        r = requests.post(f"{API}/orders/request", json=payload)
        assert r.status_code == 200
        oid = r.json()["id"]
        total = r.json()["total"]
        time.sleep(0.5)
        log = _read_log_tail(80000)
        pat = re.compile(
            rf"\[ftf-event\] order_created id={re.escape(oid)} total={total} items=1"
        )
        assert pat.search(log), f"order_created event not found for {oid}"
        pytest.shared_order_id_iter5 = oid

    def test_order_status_changed_log(self, admin):
        oid = getattr(pytest, "shared_order_id_iter5", None)
        assert oid, "need order id from prev test"
        r = admin.patch(
            f"{API}/admin/orders/{oid}/status", json={"status": "confirmed"}
        )
        assert r.status_code == 200, r.text
        time.sleep(0.5)
        log = _read_log_tail(80000)
        pat = re.compile(
            rf"\[ftf-event\] order_status_changed id={re.escape(oid)} status=confirmed"
        )
        assert pat.search(log), "order_status_changed event not found"


# ---------- (5) migrate_orders.py still runnable ----------
class TestMigrateScript:
    def test_migrate_orders_script_runs_clean(self):
        result = subprocess.run(
            ["python", "-m", "scripts.migrate_orders"],
            cwd="/app/backend",
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0, f"stdout={result.stdout}\nstderr={result.stderr}"
        assert "done. migrated" in result.stdout


# ---------- (6) Iteration-4 admin endpoints regression ----------
class TestIter4AdminRegression:
    def test_list_inactive_products_requires_auth(self, admin):
        r_unauth = requests.get(f"{API}/products", params={"include_inactive": "true"})
        assert r_unauth.status_code == 401
        r = admin.get(f"{API}/products", params={"include_inactive": "true"})
        assert r.status_code == 200

    def test_admin_list_orders(self, admin):
        r = admin.get(f"{API}/admin/orders")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_patch_settings(self, admin):
        # Read current
        cur = requests.get(f"{API}/settings").json()
        new_fee = cur["delivery_fee"] + 1
        try:
            r = admin.patch(f"{API}/settings", json={"delivery_fee": new_fee})
            assert r.status_code == 200
            assert r.json()["delivery_fee"] == new_fee
        finally:
            admin.patch(f"{API}/settings", json={"delivery_fee": cur["delivery_fee"]})

    def test_patch_product(self, admin):
        sona = requests.get(f"{API}/products/sona-masoori-rice").json()
        orig = sona["price"]
        try:
            r = admin.patch(f"{API}/products/{sona['id']}", json={"price": orig + 1})
            assert r.status_code == 200
            assert r.json()["price"] == orig + 1
        finally:
            admin.patch(f"{API}/products/{sona['id']}", json={"price": orig})


# ---------- (7) Security headers regression ----------
class TestSecurityHeaders:
    def test_headers_present_on_root(self):
        r = requests.get(f"{API}/")
        for h in (
            "Content-Security-Policy",
            "X-Frame-Options",
            "X-Content-Type-Options",
            "Referrer-Policy",
        ):
            assert h in r.headers, f"missing header {h}"
        assert r.headers["X-Frame-Options"] == "DENY"
        assert r.headers["X-Content-Type-Options"] == "nosniff"


# ---------- (8) Server-side price integrity ----------
class TestPriceIntegrity:
    def test_client_supplied_price_ignored(self):
        sona = requests.get(f"{API}/products/sona-masoori-rice").json()
        payload = {
            "customer_name": "TEST_Iter5_Tamper",
            "phone": "9999900003",
            "address": "Iter5 tamper addr 560001",
            "notes": "tamper",
            "items": [{"product_id": sona["id"], "quantity": 1, "price": 1}],
        }
        r = requests.post(f"{API}/orders/request", json=payload)
        assert r.status_code == 200
        body = r.json()
        assert body["items"][0]["price"] == sona["price"]
        assert body["subtotal"] == sona["price"]
