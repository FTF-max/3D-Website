"""Iteration 4 tests: cookie-based admin auth (JWT in httpOnly cookie),
brute-force lockout, security headers, /auth/me, /auth/logout, and admin endpoints
gated via Depends(get_current_admin).
"""
import os
import time
import pytest
import requests
from pymongo import MongoClient

BASE_URL = os.environ.get(
    "REACT_APP_BACKEND_URL",
    "https://farm-to-table-330.preview.emergentagent.com",
).rstrip("/")
API = f"{BASE_URL}/api"

ADMIN_USER = "admin"
ADMIN_PASS = "fromthefarmer-2026"
COOKIE_NAME = "ftf_admin_session"


# ---------- helpers ----------
def _mongo_db():
    """Direct MongoDB handle to clean brute-force state between tests."""
    mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
    db_name = os.environ.get("DB_NAME", "test_database")
    return MongoClient(mongo_url)[db_name]


@pytest.fixture(scope="module")
def anon():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{API}/auth/login", json={"username": ADMIN_USER, "password": ADMIN_PASS})
    assert r.status_code == 200, f"admin login failed: {r.status_code} {r.text}"
    assert COOKIE_NAME in s.cookies
    return s


# ---------- Security headers ----------
def test_security_headers_present(anon):
    r = anon.get(f"{API}/")
    assert r.status_code == 200
    h = {k.lower(): v for k, v in r.headers.items()}
    assert "content-security-policy" in h
    assert h.get("x-frame-options") == "DENY"
    assert h.get("x-content-type-options") == "nosniff"
    assert "referrer-policy" in h


# ---------- /auth/login ----------
def test_login_success_sets_httponly_cookie(anon):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"username": ADMIN_USER, "password": ADMIN_PASS})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["username"] == ADMIN_USER
    assert body["role"] == "admin"
    assert "id" in body
    set_cookie = r.headers.get("set-cookie", "").lower()
    assert COOKIE_NAME in set_cookie
    assert "httponly" in set_cookie
    assert "secure" in set_cookie
    assert "samesite=lax" in set_cookie
    assert "path=/" in set_cookie


def test_login_wrong_password_401():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"username": ADMIN_USER, "password": "wrong-password"})
    assert r.status_code == 401
    assert COOKIE_NAME not in s.cookies
    # cleanup so we don't trip brute-force on real admin
    _mongo_db().login_attempts.delete_many({"identifier": {"$regex": f":{ADMIN_USER}$"}})


def test_login_validation_422():
    r = requests.post(f"{API}/auth/login", json={"username": "a", "password": "p"})
    assert r.status_code == 422


# ---------- Brute-force lockout ----------
def test_brute_force_lockout_after_5_fails():
    """
    Brute-force is keyed by `{client_ip}:{username}`. Behind the kubernetes
    ingress the request can land on different backend pods so the observed
    `request.client.host` rotates. We therefore hammer until any one IP
    accumulates 5 failures and the next request is locked (429). If we don't
    see a 429 inside 25 attempts, the lockout mechanism is broken.
    """
    fake_user = "TEST_bruteuser"
    db = _mongo_db()
    db.login_attempts.delete_many({"identifier": {"$regex": f":{fake_user.lower()}$"}})

    s = requests.Session()
    saw_429 = False
    saw_401 = 0
    for _ in range(25):
        r = s.post(f"{API}/auth/login", json={"username": fake_user, "password": "nope"})
        if r.status_code == 429:
            saw_429 = True
            break
        assert r.status_code == 401
        saw_401 += 1

    db.login_attempts.delete_many({"identifier": {"$regex": f":{fake_user.lower()}$"}})

    assert saw_429, (
        f"Expected 429 lockout within 25 attempts, only saw 401 ({saw_401}x). "
        "Brute-force key likely doesn't normalise IP behind proxy."
    )


# ---------- /auth/me ----------
def test_me_without_cookie_401(anon):
    r = requests.get(f"{API}/auth/me")
    assert r.status_code == 401


def test_me_with_cookie_200(admin):
    r = admin.get(f"{API}/auth/me")
    assert r.status_code == 200
    body = r.json()
    assert body["username"] == ADMIN_USER
    assert body["role"] == "admin"


# ---------- /auth/logout ----------
def test_logout_clears_cookie():
    s = requests.Session()
    s.post(f"{API}/auth/login", json={"username": ADMIN_USER, "password": ADMIN_PASS})
    assert COOKIE_NAME in s.cookies
    r = s.post(f"{API}/auth/logout")
    assert r.status_code == 200
    # After delete_cookie the server returns Set-Cookie with empty value/expired
    set_cookie = r.headers.get("set-cookie", "").lower()
    assert COOKIE_NAME in set_cookie
    # Subsequent /auth/me should be 401 (requests honours expired/empty cookie)
    s.cookies.clear()  # simulate browser dropping the expired cookie
    r2 = s.get(f"{API}/auth/me")
    assert r2.status_code == 401


# ---------- Admin endpoints gated ----------
def test_patch_product_no_cookie_401(anon):
    p = anon.get(f"{API}/products/sona-masoori-rice").json()
    r = requests.patch(f"{API}/products/{p['id']}", json={"price": p["price"]})
    assert r.status_code == 401


def test_patch_product_with_cookie_200(admin, anon):
    p = anon.get(f"{API}/products/sona-masoori-rice").json()
    original = p["price"]
    r = admin.patch(f"{API}/products/{p['id']}", json={"price": original + 1})
    assert r.status_code == 200, r.text
    assert r.json()["price"] == original + 1
    admin.patch(f"{API}/products/{p['id']}", json={"price": original})  # restore


def test_patch_settings_no_cookie_401():
    r = requests.patch(f"{API}/settings", json={"delivery_fee": 70})
    assert r.status_code == 401


def test_patch_settings_with_cookie_200(admin):
    orig = admin.get(f"{API}/settings").json()
    try:
        r = admin.patch(f"{API}/settings", json={"delivery_fee": 77})
        assert r.status_code == 200
        assert r.json()["delivery_fee"] == 77
    finally:
        admin.patch(f"{API}/settings", json={"delivery_fee": orig["delivery_fee"]})


def test_list_inactive_products_no_cookie_401():
    r = requests.get(f"{API}/products", params={"include_inactive": "true"})
    assert r.status_code == 401


def test_list_inactive_products_with_cookie_200(admin):
    r = admin.get(f"{API}/products", params={"include_inactive": "true"})
    assert r.status_code == 200
    assert isinstance(r.json(), list)
    assert len(r.json()) >= 11


def test_admin_orders_no_cookie_401():
    r = requests.get(f"{API}/admin/orders")
    assert r.status_code == 401


def test_admin_orders_with_cookie_200(admin, anon):
    # create one order so list is non-empty
    sona = anon.get(f"{API}/products/sona-masoori-rice").json()
    o = anon.post(f"{API}/orders/request", json={
        "customer_name": "TEST_Iter4Cookie",
        "phone": "9000099991",
        "address": "Test Addr 4, Blr 560001",
        "notes": "",
        "items": [{"product_id": sona["id"], "quantity": 1}],
    }).json()
    r = admin.get(f"{API}/admin/orders")
    assert r.status_code == 200
    orders = r.json()
    assert any(x["id"] == o["id"] for x in orders)
    pytest.shared_oid = o["id"]


def test_admin_update_status_no_cookie_401():
    oid = getattr(pytest, "shared_oid", None)
    assert oid
    r = requests.patch(f"{API}/admin/orders/{oid}/status", json={"status": "confirmed"})
    assert r.status_code == 401


def test_admin_update_status_with_cookie_200(admin):
    oid = getattr(pytest, "shared_oid", None)
    assert oid
    r = admin.patch(f"{API}/admin/orders/{oid}/status", json={"status": "confirmed"})
    assert r.status_code == 200
    assert r.json()["status"] == "confirmed"


# ---------- Server-side price integrity (regression) ----------
def test_order_request_ignores_client_price(anon):
    sona = anon.get(f"{API}/products/sona-masoori-rice").json()
    real_price = sona["price"]
    r = anon.post(f"{API}/orders/request", json={
        "customer_name": "TEST_PriceTamperIter4",
        "phone": "9000088881",
        "address": "Bogus Addr, City 560001",
        "notes": "",
        "items": [{"product_id": sona["id"], "price": 1, "quantity": 2}],
    })
    assert r.status_code == 200, r.text
    o = r.json()
    assert o["subtotal"] == real_price * 2
    assert o["items"][0]["price"] == real_price
