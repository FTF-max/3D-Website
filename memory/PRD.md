# From The Farmer — PRD

## Original Problem Statement
Immersive farm-to-consumer e-commerce site. Cinematic hero + 2.5D scroll zones (Rice, Pulses, Spices, Jaggery, Honey). Single-farmer traceability. WhatsApp-based ordering. Earth tones. "Know who grew it."

## User Personas
- Trust buyer · Heritage/diaspora buyer · Discovery shopper

## Core Requirements (Static)
- Cinematic hero + 5 scroll zones + farmer-traceable products
- Cart with configurable delivery
- WhatsApp-based guest checkout
- `/admin` for inventory + settings + orders
- Server-side price integrity
- Earth tones, Cormorant Garamond + Manrope

## Implementation Log

### 2026-02-22 · Pass 1 (MVP creation)
- FastAPI + Mongo + 11 seeded single-farmer products
- CSS + framer-motion cinematic hero, 5 scroll zones, Shop, Product detail, Cart
- 100% tests (iteration_1)

### 2026-02-22 · Pass 2 (launch-ready)
- `stock_qty` + `is_active` + "Out of stock" handling
- Configurable settings (threshold / fee / WhatsApp number)
- WhatsApp order flow (popup-safe, synchronous `window.open`)
- Public `/admin` (no auth) for inventory + settings
- Visual polish (reduced overlays, soft cards, jaggery bg swap)
- 100% tests (iteration_2)

### 2026-02-22 · Pass 3 (hardening)
- **Shared-secret admin auth** via `X-Admin-Token` header. Env var `ADMIN_TOKEN=ftf-admin-7842`. Login screen on `/admin`, token persisted in localStorage (`ftf_admin_token_v1`), sign-out available. Protected: `PATCH /api/products/{id}`, `PATCH /api/settings`, `GET /api/products?include_inactive=true`, `GET /api/admin/orders`, `PATCH /api/admin/orders/{id}/status`.
- **Server-side price integrity**: `POST /api/orders/request` now takes only `{product_id, quantity}` per item. Backend re-fetches price from DB, rejects unknown or inactive products, computes `subtotal`, `delivery_fee`, `total` from settings. Client-supplied prices are ignored. WhatsApp message uses server-returned numbers (opens blank tab synchronously first so Safari popup-blocker is happy).
- **Incoming-orders view** on `/admin`: OrderCard per order with customer, phone (tel: link), address, notes, line items, subtotal/delivery/total, status pill, and Confirm / Delivered / Cancel buttons. `PATCH /api/admin/orders/{id}/status` (allowed: requested | confirmed | delivered | cancelled). Refresh button.
- 100% tests (iteration_3): 37/37 backend + full frontend.

## Status
**Launch-ready for real users.** Admin can sign in with shared token, process WhatsApp orders inline, and the backend is tamper-proof on pricing.

## Backlog
### P0 (before scaling)
- Migrate `@app.on_event` → FastAPI `lifespan`
- Move token to httpOnly cookie + CSP (reduces XSS blast radius)
- One-shot migration script to back-fill legacy orders with `subtotal`/`delivery_fee`

### P1 (growth)
- Proper admin user table + short-lived JWT (so rotation doesn't need re-deploy)
- WhatsApp Business API for automated two-way confirmation
- Razorpay/Stripe when outgrowing WhatsApp-first
- Order-tracking deep link with phone OTP
- "Today's harvest" admin-editable homepage banner

### P2 (delight)
- Ambient audio toggle
- "Meet the farmer" video per product
- Seasonal scarcity ("Only 42 sacks left in this batch") automatic from stock_qty

## Credentials (MVP)
- Admin token: `ftf-admin-7842` (set in `/app/backend/.env`)
- Rotate by editing `ADMIN_TOKEN` and restarting backend; admins will need to sign in again.
