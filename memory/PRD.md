# From The Farmer — PRD

## Original Problem Statement
Create an immersive farm-to-consumer shopping website for "From The Farmer" where users feel like they've visited a real Indian farm and are buying directly from there. Authentic, calm, grounded. Hybrid 3D hero + 2.5D scroll zones for Rice, Pulses, Spices, Jaggery, Honey. Clean UI overlays. Earth tones. Realistic (not cartoon). Guest-first "Request to Order" — no payment, phone as primary identifier. Key messaging: "Know who grew it."

## User Personas
- **Everyday trust buyer** — wants traceable food, willing to pay fair prices for single-farmer/single-batch quality.
- **Diaspora / gift buyer** — looking for regional Indian heritage grains (Navara, Kujipathiri) not found in modern supermarkets.
- **Discovery shopper** — drawn in by the immersive farm visit, converts on emotional trust.

## Core Requirements (Static)
- Cinematic hero ("walking into paddy field at golden hour")
- 5 scroll-driven zones, each with farmer-traceable products
- Product card: name, farmer, village, batch, harvest, price, unit, differentiator
- Product detail page with "Know your farmer" layout
- Cart sidebar with qty controls
- Request-to-Order form (name / phone / address / notes) — no payment
- Earth-tone palette, Cormorant Garamond + Manrope typography

## Implemented (2026-02-22)
- ✅ FastAPI backend with 11 seeded products (5 rice, 2 pulses, 2 spices, 1 jaggery, 1 honey)
- ✅ `/api/products`, `/api/products?zone=`, `/api/products/{slug}`, `/api/orders/request`, `/api/orders/{id}`
- ✅ CSS + framer-motion parallax hero (switched from R3F due to visual-edits conflict — still cinematic)
- ✅ 5 scroll zones with crossfading AI-generated farm backgrounds
- ✅ Shop grid with zone filters, ProductDetail with farmer panel
- ✅ Cart (localStorage-persisted) + Shadcn Sheet sidebar
- ✅ Request-to-Order dialog with confirmation screen
- ✅ Earth-tone design system, Cormorant Garamond + Manrope
- ✅ 100% backend & frontend test pass (testing_agent_v3 iteration 1)

## Prioritized Backlog
### P0 (blocking trust)
- Server-side price re-computation on order (currently trusts client prices)
- Migrate `@app.on_event` to FastAPI lifespan

### P1 (growth)
- Optional OTP verification for order tracking
- WhatsApp order confirmation link
- True 3D R3F hero behind a feature flag (safe in production build)
- Admin view for incoming order requests

### P2 (delight)
- Background ambient audio toggle (crickets / distant farm)
- Instagram-style "meet the farmer" reels per product
- Seasonal harvest calendar landing section

## Next Tasks
- Stripe/Razorpay integration when going live
- Real farmer onboarding flow
- Image CDN for Pexels hot-links
