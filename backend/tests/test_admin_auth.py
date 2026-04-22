"""Iteration 3 tests: admin auth (X-Admin-Token), server-side price integrity, admin orders."""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://farm-to-table-330.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"
ADMIN_TOKEN = "ftf-admin-7842"


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def admin_session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json", "X-Admin-Token": ADMIN_TOKEN})
    return s


# ---------- /api/admin/login ----------
def test_admin_login_no_header_401(session):
    r = session.post(f"{API}/admin/login")
    assert r.status_code == 401


def test_admin_login_wrong_token_401(session):
    r = session.post(f"{API}/admin/login", headers={"X-Admin-Token": "wrong-token"})
    assert r.status_code == 401


def test_admin_login_correct_200(session):
    r = session.post(f"{API}/admin/login", headers={"X-Admin-Token": ADMIN_TOKEN})
    assert r.status_code == 200
    assert r.json() == {"ok": True}


# ---------- PATCH /api/products/{id} ----------
def test_patch_product_no_token_401(session):
    p = session.get(f"{API}/products/sona-masoori-rice").json()
    r = session.patch(f"{API}/products/{p['id']}", json={"price": p["price"]})
    assert r.status_code == 401


def test_patch_product_with_token_200(admin_session):
    p = admin_session.get(f"{API}/products/sona-masoori-rice").json()
    original = p["price"]
    r = admin_session.patch(f"{API}/products/{p['id']}", json={"price": original + 1})
    assert r.status_code == 200
    assert r.json()["price"] == original + 1
    # restore
    admin_session.patch(f"{API}/products/{p['id']}", json={"price": original})


# ---------- PATCH /api/settings ----------
def test_patch_settings_no_token_401(session):
    r = session.patch(f"{API}/settings", json={"delivery_fee": 70})
    assert r.status_code == 401


def test_patch_settings_with_token_200(admin_session):
    orig = admin_session.get(f"{API}/settings").json()
    try:
        r = admin_session.patch(f"{API}/settings", json={"delivery_fee": 77})
        assert r.status_code == 200
        assert r.json()["delivery_fee"] == 77
    finally:
        admin_session.patch(f"{API}/settings", json={"delivery_fee": orig["delivery_fee"]})


# ---------- GET /api/products?include_inactive=true ----------
def test_list_products_include_inactive_no_token_401(session):
    r = session.get(f"{API}/products", params={"include_inactive": "true"})
    assert r.status_code == 401


def test_list_products_include_inactive_with_token_200(admin_session):
    r = admin_session.get(f"{API}/products", params={"include_inactive": "true"})
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 11


# ---------- GET /api/admin/orders ----------
def test_admin_orders_no_token_401(session):
    r = session.get(f"{API}/admin/orders")
    assert r.status_code == 401


def test_admin_orders_with_token_sorted_desc(admin_session, session):
    # Create 2 orders to ensure sorting works
    sona = session.get(f"{API}/products/sona-masoori-rice").json()
    base = {
        "customer_name": "TEST_SortCheck",
        "phone": "9000011112",
        "address": "Test Addr, Blr 560001",
        "notes": "",
        "items": [{"product_id": sona["id"], "quantity": 1}],
    }
    o1 = session.post(f"{API}/orders/request", json=base).json()
    o2 = session.post(f"{API}/orders/request", json=base).json()

    r = admin_session.get(f"{API}/admin/orders")
    assert r.status_code == 200
    orders = r.json()
    assert isinstance(orders, list)
    assert len(orders) >= 2
    # Check sort desc by created_at
    for i in range(len(orders) - 1):
        assert orders[i]["created_at"] >= orders[i + 1]["created_at"]
    # Required fields
    top = orders[0]
    for f in ("id", "customer_name", "phone", "address", "items", "subtotal", "delivery_fee", "total", "status", "created_at"):
        assert f in top
    pytest.shared_order_id_for_status = o2["id"]


# ---------- PATCH /api/admin/orders/{id}/status ----------
def test_admin_update_order_status_confirmed(admin_session):
    oid = getattr(pytest, "shared_order_id_for_status", None)
    assert oid
    r = admin_session.patch(f"{API}/admin/orders/{oid}/status", json={"status": "confirmed"})
    assert r.status_code == 200
    assert r.json()["status"] == "confirmed"
    # verify persisted
    got = admin_session.get(f"{API}/admin/orders").json()
    matched = [o for o in got if o["id"] == oid]
    assert matched and matched[0]["status"] == "confirmed"


def test_admin_update_order_status_invalid_422(admin_session):
    oid = getattr(pytest, "shared_order_id_for_status", None)
    assert oid
    r = admin_session.patch(f"{API}/admin/orders/{oid}/status", json={"status": "foo"})
    assert r.status_code == 422


def test_admin_update_order_status_no_token_401(session):
    oid = getattr(pytest, "shared_order_id_for_status", None)
    assert oid
    r = session.patch(f"{API}/admin/orders/{oid}/status", json={"status": "confirmed"})
    assert r.status_code == 401


# ---------- SERVER-SIDE PRICE INTEGRITY ----------
def test_order_request_ignores_client_price(session):
    sona = session.get(f"{API}/products/sona-masoori-rice").json()
    real_price = sona["price"]
    payload = {
        "customer_name": "TEST_PriceTamper",
        "phone": "9000000000",
        "address": "Bogus Addr, City 560001",
        "notes": "",
        # Try to spoof price=1 — OrderItemInput should strip extras, server uses DB price
        "items": [{"product_id": sona["id"], "price": 1, "quantity": 2}],
    }
    r = session.post(f"{API}/orders/request", json=payload)
    assert r.status_code == 200, r.text
    o = r.json()
    assert o["subtotal"] == real_price * 2, f"expected {real_price*2}, got {o['subtotal']}"
    # item in response uses DB price
    assert o["items"][0]["price"] == real_price
    # delivery fee: subtotal(real)=370 < 999 -> fee=60 from default settings
    settings = session.get(f"{API}/settings").json()
    expected_fee = 0 if o["subtotal"] >= settings["free_delivery_threshold"] else settings["delivery_fee"]
    assert o["delivery_fee"] == expected_fee
    assert o["total"] == o["subtotal"] + o["delivery_fee"]


def test_order_request_unknown_product_400(session):
    r = session.post(f"{API}/orders/request", json={
        "customer_name": "TEST_Unknown",
        "phone": "9000000001",
        "address": "Any, City 560001",
        "notes": "",
        "items": [{"product_id": "totally-bogus-id-xyz", "quantity": 1}],
    })
    assert r.status_code == 400


def test_order_request_inactive_product_400(admin_session, session):
    p = session.get(f"{API}/products/moong-dal").json()
    pid = p["id"]
    try:
        # Make inactive via admin
        r = admin_session.patch(f"{API}/products/{pid}", json={"is_active": False})
        assert r.status_code == 200
        # Try to order
        r2 = session.post(f"{API}/orders/request", json={
            "customer_name": "TEST_InactiveOrder",
            "phone": "9000000002",
            "address": "Addr, City 560001",
            "notes": "",
            "items": [{"product_id": pid, "quantity": 1}],
        })
        assert r2.status_code == 400
    finally:
        # restore
        admin_session.patch(f"{API}/products/{pid}", json={"is_active": True})


def test_order_response_has_new_fields(session):
    sona = session.get(f"{API}/products/sona-masoori-rice").json()
    r = session.post(f"{API}/orders/request", json={
        "customer_name": "TEST_FieldsCheck",
        "phone": "9000000003",
        "address": "Addr, City 560001",
        "notes": "",
        "items": [{"product_id": sona["id"], "quantity": 1}],
    })
    assert r.status_code == 200
    for f in ("subtotal", "delivery_fee", "total"):
        assert f in r.json()
