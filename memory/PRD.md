# From The Farmer — PRD

## Original Problem Statement
Immersive farm-to-consumer e-commerce site. Cinematic hero + 2.5D scroll zones (Rice, Pulses, Spices, Jaggery, Honey). Single-farmer traceability. WhatsApp-based ordering. Earth tones. "Know who grew it."

## User Personas
- Trust buyer · Heritage/diaspora buyer · Discovery shopper

## Core Requirements (Static)
- Cinematic hero + 5 scroll zones + farmer-traceable products
- Cart with configurable delivery
- WhatsApp-based guest checkout
- `/admin` for inventory + settings + orders (proper auth)
- Server-side price integrity
- Earth tones, Cormorant Garamond + Manrope

## Implementation Log

### Pass 1 — MVP creation
- FastAPI + Mongo + 11 seeded products, cinematic hero, 5 zones, Shop, Product detail, Cart.
- 100% tests (iteration_1).

### Pass 2 — Launch-ready
- `stock_qty` + `is_active`, configurable settings, WhatsApp order flow, public `/admin`, visual polish.
- 100% tests (iteration_2).

### Pass 3 — Hardening part 1
- `X-Admin-Token` shared-secret auth on `/admin`
- Server-side price re-compute on `POST /api/orders/request`
- Incoming-orders view with status updates
- 100% tests (iteration_3).

### Pass 4 — Hardening part 2 (current)
- **FastAPI lifespan**: replaced deprecated `@app.on_event` with a single `asynccontextmanager` that runs `ensure_indexes`, `seed_products`, `seed_settings`, `seed_admin`, `backfill_orders` on startup.
- **Proper admin auth** (via integration_playbook_expert_v2):
  - `users` collection, bcrypt password hashing (`$2b$` hashes verified in tests)
  - `POST /api/auth/login` → HS256 JWT (24h TTL) issued as **httpOnly, Secure, SameSite=Lax** cookie `ftf_admin_session`
  - `POST /api/auth/logout`, `GET /api/auth/me`
  - All admin routes now use `Depends(get_current_admin)` — token is never exposed to JavaScript
  - Brute-force protection: 5 failed attempts / 15-minute lockout, keyed on real client IP (reads `X-Forwarded-For` / `X-Real-IP` so it's stable behind the multi-pod ingress)
  - Admin seeded from env (`ADMIN_USERNAME` / `ADMIN_PASSWORD`); seeded creds documented in `/app/memory/test_credentials.md`
- **Security headers middleware**: `Content-Security-Policy`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Permissions-Policy`.
- **CORS**: explicit origins when `allow_credentials=True` (wildcard + credentials is unsafe and browser-blocked).
- **Legacy order migration**: startup `backfill_orders` back-fills `subtotal` / `delivery_fee` on any pre-iteration-2 documents (idempotent); plus standalone `/app/backend/scripts/migrate_orders.py` for one-shot runs.
- **Frontend**: axios `withCredentials: true` everywhere; `Admin.jsx` now uses username + password login + `authMe()` on mount; no more localStorage token; `Admin · <username>` in header; sign-out hits `/api/auth/logout`.
- **Tests**: iteration_4 — 38/38 backend + 100% frontend. Post-test fix: brute-force IP detection now honours `X-Forwarded-For` (verified locally: 6th attempt returns 429).

### Pass 5 — Tightening (current)
- **PII fix**: `GET /api/orders/{order_id}` is now admin-only (`Depends(get_current_admin)`). Public callers can no longer read customer name/phone/address with just an order id.
- **Reliable brute-force lockout**: mounted `uvicorn.middleware.proxy_headers.ProxyHeadersMiddleware` so `request.client.host` becomes the real client IP (via `X-Forwarded-For`). Removed the ad-hoc `_client_ip` helper. Verified: 6th attempt now reliably returns 429 (was flaky in iter-4). Also: lockout now resets after `locked_until` expires (fresh 5-strike grace window).
- **Dropped startup `backfill_orders`**: lifespan only runs `ensure_indexes`, `seed_products`, `seed_settings`, `seed_admin` now. Boot is O(1). Standalone `/app/backend/scripts/migrate_orders.py` kept for any future legacy import.
- **Structured event logs**: consistent `[ftf-event]` prefix for `login_success`, `login_failed`, `login_locked`, `order_created`, `order_status_changed`. Ready for Datadog/Sentry/CloudWatch filtering when observability is plugged in.
- **Tests**: iteration_5 — **58/58 backend** (frontend skipped by request — no frontend changes). Per-IP-not-per-username lockout isolation explicitly verified.

## Backlog
### P0 (before first launch event)
- None remaining — shippable as-is.

### P1 (growth)
- Gate `GET /api/orders/{order_id}` behind admin (currently any UUID holder can read customer PII)
- WhatsApp Business API for two-way auto-confirmation
- Razorpay / Stripe when ready for paid checkout
- Order-tracking deep link with phone OTP
- Admin "new order" browser notification + sound (poll every 15s)
- "Today's harvest" admin-editable homepage banner

### P2 (delight)
- Ambient audio toggle
- "Meet the farmer" video per product
- Seasonal scarcity cues from `stock_qty`

## Admin credentials (MVP)
- Username: `admin`
- Password: `fromthefarmer-2026`
- Rotate via `/app/backend/.env` → `ADMIN_PASSWORD` then `sudo supervisorctl restart backend` (seed auto-updates the hash).
- Invalidate all existing sessions via `JWT_SECRET` rotation (same env file, same restart).
