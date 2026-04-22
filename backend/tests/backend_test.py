"""Backend API tests for From The Farmer e-commerce app"""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://farm-to-table-330.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def admin_session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{API}/auth/login", json={"username": "admin", "password": "fromthefarmer-2026"})
    if r.status_code != 200:
        pytest.skip("Admin login failed; cannot run admin-protected tests")
    return s


# ---------- Root ----------
def test_root_status_ok(session):
    r = session.get(f"{API}/")
    assert r.status_code == 200
    data = r.json()
    assert data.get("status") == "ok"


# ---------- Products ----------
REQUIRED_FIELDS = {"id","slug","name","category","zone","farmer_name","village","state",
                   "batch_id","harvest","description","differentiator","price","unit",
                   "availability","image_url"}

def test_list_products_returns_11(session):
    r = session.get(f"{API}/products")
    assert r.status_code == 200
    items = r.json()
    assert isinstance(items, list)
    assert len(items) == 11
    for p in items:
        missing = REQUIRED_FIELDS - set(p.keys())
        assert not missing, f"Missing fields {missing} in {p.get('slug')}"

def test_filter_zone_rice(session):
    r = session.get(f"{API}/products", params={"zone": "rice"})
    assert r.status_code == 200
    items = r.json()
    assert len(items) == 5
    assert all(p["zone"] == "rice" for p in items)

def test_filter_zone_pulses(session):
    r = session.get(f"{API}/products", params={"zone": "pulses"})
    assert r.status_code == 200
    items = r.json()
    assert len(items) == 2
    assert all(p["zone"] == "pulses" for p in items)

def test_get_product_by_slug(session):
    r = session.get(f"{API}/products/sona-masoori-rice")
    assert r.status_code == 200
    p = r.json()
    assert p["slug"] == "sona-masoori-rice"
    assert p["name"] == "Sona Masoori Rice"
    assert p["price"] == 185

def test_get_product_invalid_slug_404(session):
    r = session.get(f"{API}/products/does-not-exist-xyz")
    assert r.status_code == 404


# ---------- Orders ----------
def _sample_payload(session):
    sona = session.get(f"{API}/products/sona-masoori-rice").json()
    toor = session.get(f"{API}/products/toor-dal").json()
    return {
        "customer_name": "TEST_Ravi Kumar",
        "phone": "9876543210",
        "address": "12, MG Road, Bengaluru 560001",
        "notes": "Deliver evening",
        "items": [
            {"product_id": sona["id"], "quantity": 2},
            {"product_id": toor["id"], "quantity": 1},
        ],
    }, sona["price"], toor["price"]

def test_create_order_success_and_total(session):
    payload, sp, tp = _sample_payload(session)
    r = session.post(f"{API}/orders/request", json=payload)
    assert r.status_code == 200, r.text
    o = r.json()
    assert "id" in o and o["id"]
    assert o["subtotal"] == sp*2 + tp*1
    # Under threshold 999 -> fee 60 applies
    assert o["delivery_fee"] in (0, 60)
    assert o["total"] == o["subtotal"] + o["delivery_fee"]
    assert o["status"] == "requested"
    assert o["customer_name"] == payload["customer_name"]
    pytest.shared_order_id = o["id"]

def test_get_created_order(admin_session):
    oid = getattr(pytest, "shared_order_id", None)
    assert oid, "Need order id from create test"
    # Unauth -> 401
    r_unauth = requests.get(f"{API}/orders/{oid}")
    assert r_unauth.status_code == 401
    # Auth -> 200
    r = admin_session.get(f"{API}/orders/{oid}")
    assert r.status_code == 200
    o = r.json()
    assert o["id"] == oid
    assert len(o["items"]) == 2
    assert "subtotal" in o and "delivery_fee" in o and "total" in o
    assert o["total"] == o["subtotal"] + o["delivery_fee"]

def test_create_order_empty_items_400(session):
    payload, _, _ = _sample_payload(session)
    payload["items"] = []
    r = session.post(f"{API}/orders/request", json=payload)
    assert r.status_code == 400

def test_create_order_missing_fields_422(session):
    r = session.post(f"{API}/orders/request", json={"customer_name": "X"})
    assert r.status_code == 422

def test_get_order_invalid_404(admin_session):
    r = admin_session.get(f"{API}/orders/nonexistent-id-xyz")
    assert r.status_code == 404

def test_get_order_unauth_returns_401(session):
    r = session.get(f"{API}/orders/anything-here")
    assert r.status_code == 401
