# From The Farmer — PRD

## Original Problem Statement
Immersive farm-to-consumer e-commerce site. Hybrid cinematic hero + 2.5D scroll zones (Rice, Pulses, Spices, Jaggery, Honey). Single-farmer traceability. Earth-tone aesthetic. Guest-first, WhatsApp-based ordering. "Know who grew it."

## User Personas
- Trust buyer — wants traceable everyday food
- Heritage/diaspora buyer — regional Indian grains (Navara, Kujipathiri)
- Discovery shopper — converts emotionally from the farm-visit feel

## Core Requirements (Static)
- Cinematic hero, 5 scroll zones, farmer-traceable product cards
- Cart with configurable delivery logic
- WhatsApp-based ordering (no payment gateway yet)
- `/admin` panel (no auth, MVP) for inventory + settings
- Earth tones, Cormorant Garamond + Manrope

## Implementation Log

### 2026-02-22 · MVP Launch Pass 1
- FastAPI + MongoDB: `/api/products`, `/api/products/{slug}`, `/api/orders/request`, `/api/orders/{id}`
- 11 seeded single-farmer products (5 rice, 2 pulses, 2 spices, 1 jaggery, 1 honey)
- CSS + framer-motion cinematic hero (R3F replaced due to visual-edits conflict)
- 5 scroll zones, Shop with zone filters, Product detail, Cart sidebar
- Initial "Request to Order" dialog
- Tests: 100% backend & frontend (iteration_1)

### 2026-02-22 · MVP Launch Pass 2 (this pass)
- **Stock & visibility**: `stock_qty` + `is_active` on products. Default list filters active; `?include_inactive=true` for admin. "Out of stock" badge + disabled Add button; availability labels ("Available now" / "Limited batch") shown instead of exact stock.
- **Settings singleton**: `/api/settings` (GET + PATCH). Default `free_delivery_threshold=999`, `delivery_fee=60`, `whatsapp_number=+917842938998`.
- **WhatsApp order flow**: replaces checkout. Name/Phone/Address form → opens `https://wa.me/<digits>?text=<encoded message>` with structured item list, subtotal, delivery, grand total, customer details. Order also POSTed to `/api/orders/request` in the background. Popup-safe: `window.open` called synchronously before any await.
- **Cart delivery logic**: live subtotal, delivery fee (or "Free" when subtotal ≥ threshold), grand total line, "add ₹X for free delivery" hint.
- **/admin (no auth)**: settings form (threshold / fee / WhatsApp) + products table with inline edit of price / stock_qty / is_active and save per row.
- **Visual quality**: zone overlay opacity reduced (~55% → ~38%); card background softened to #FAF7F2 with subtle shadow; jaggery zone background swapped for a cleaner scene (no human figure).
- Tests: 100% backend (19/19) & frontend (iteration_2). Only post-test tweak: made `window.open` synchronous for Safari popup-block safety.

## Backlog (Post-MVP)
### P0 (before real payments)
- Server-side price re-computation on order (currently uses client price)
- Admin auth (at minimum a shared-secret header)

### P1 (growth)
- WhatsApp Business API → automated confirmation replies
- Razorpay / Stripe when moving beyond WhatsApp
- Order-tracking link with OTP
- Admin: incoming orders view + status updates
- Harvest calendar landing strip with seasonal scarcity

### P2 (delight)
- Ambient audio toggle
- "Meet the farmer" short video per product

## Status
**MVP launch-ready.** Site supports: browse real products, add to cart, configurable delivery, WhatsApp order with structured message, quick inventory + settings control via `/admin`.
