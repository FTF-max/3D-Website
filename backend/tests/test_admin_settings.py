"""Tests for new admin/settings/products PATCH endpoints (iteration 2)"""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://farm-to-table-330.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{API}/auth/login", json={"username": "admin", "password": "fromthefarmer-2026"})
    assert r.status_code == 200, f"admin login failed: {r.status_code} {r.text}"
    return s


# ----- Products list filter (active vs inactive) -----
def test_products_active_only_count(session):
    r = session.get(f"{API}/products")
    assert r.status_code == 200
    data = r.json()
    # By default only active. State of DB may vary, ensure all active
    assert all(p.get("is_active", True) is True for p in data)


def test_products_include_inactive_returns_all_11(session):
    r = session.get(f"{API}/products", params={"include_inactive": "true"})
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 11
    # Required new fields
    for p in data:
        assert "stock_qty" in p
        assert "is_active" in p


# ----- Settings GET -----
def test_get_settings_defaults(session):
    r = session.get(f"{API}/settings")
    assert r.status_code == 200
    s = r.json()
    assert "free_delivery_threshold" in s
    assert "delivery_fee" in s
    assert "whatsapp_number" in s
    # Whatsapp number must include country code
    assert s["whatsapp_number"].startswith("+91")


# ----- Settings PATCH -----
def test_patch_settings_updates_and_persists(session):
    # Read original
    orig = session.get(f"{API}/settings").json()
    try:
        r = session.patch(f"{API}/settings", json={"delivery_fee": 75})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["delivery_fee"] == 75
        # GET to verify persistence
        again = session.get(f"{API}/settings").json()
        assert again["delivery_fee"] == 75
        # Other fields unchanged
        assert again["free_delivery_threshold"] == orig["free_delivery_threshold"]
        assert again["whatsapp_number"] == orig["whatsapp_number"]
    finally:
        # Restore
        session.patch(f"{API}/settings", json={"delivery_fee": orig["delivery_fee"]})


def test_patch_settings_empty_body_400(session):
    r = session.patch(f"{API}/settings", json={})
    assert r.status_code == 400


# ----- Products PATCH -----
def test_patch_product_stock_and_active(session):
    # Use sona-masoori-rice slug to find id
    p = session.get(f"{API}/products/sona-masoori-rice").json()
    pid = p["id"]
    orig_stock = p.get("stock_qty", 0)
    orig_active = p.get("is_active", True)
    orig_price = p["price"]
    try:
        r = session.patch(f"{API}/products/{pid}", json={"stock_qty": 0, "is_active": False})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["stock_qty"] == 0
        assert body["is_active"] is False
        # Verify it is now excluded from default list
        listing = session.get(f"{API}/products").json()
        assert all(x["id"] != pid for x in listing)
        # And present in include_inactive list
        listing_all = session.get(f"{API}/products", params={"include_inactive": "true"}).json()
        match = [x for x in listing_all if x["id"] == pid]
        assert match and match[0]["is_active"] is False and match[0]["stock_qty"] == 0
    finally:
        # Restore
        session.patch(f"{API}/products/{pid}",
                      json={"stock_qty": orig_stock, "is_active": orig_active, "price": orig_price})


def test_patch_product_invalid_id_404(session):
    r = session.patch(f"{API}/products/non-existent-id-xyz", json={"price": 100})
    assert r.status_code == 404


def test_patch_product_empty_body_400(session):
    p = session.get(f"{API}/products/toor-dal").json()
    r = session.patch(f"{API}/products/{p['id']}", json={})
    assert r.status_code == 400
