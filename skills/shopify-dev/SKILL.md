---
name: shopify-dev
description: "Shopify themes, Admin API, and Storefront patterns."
version: 1.0.0
author: Luminara Digital
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [shopify, liquid, theme, admin-api, storefront, luminara]
    category: web-development
    related_skills: [luminara-agency, seo-aeo-geo, google-ads-manager]
---

# Shopify Dev Skill

Build and maintain **Shopify themes** (Liquid), **Admin API** automations (Python), **Storefront API** headless storefronts, **checkout extensions**, and **custom apps**. Ready code: `skills/shopify-dev/snippets/`.

Use `read_file`, `patch`, `search_files`, `terminal` — not `cat`/`sed`. Delegate theme-only work to `shopify-dev` employee if configured.

## When to Use

Activate when the user mentions:

- **Shopify**, **Liquid**, **theme**, **store**, **product pages**
- Admin API, Storefront API, checkout extensions, Shopify Functions, app OAuth

## Prerequisites

- Shopify store (development store or client store).
- **Theme:** Shopify CLI 3.x (`shopify theme dev`).
- **API:** Custom app in Admin → Settings → Apps (Client ID + secret) or Partners app.
- **Headless:** Storefront API access token (public, domain-scoped).
- Secrets in `.env` only — never commit `SHOPIFY_ACCESS_TOKEN`.

## Quick Reference

| Task | Section | Snippet |
|------|---------|---------|
| Theme files / Liquid | §1 | `snippets/liquid/` |
| Python automation | §2 | `snippets/python/` |
| Next.js storefront | §3 | `snippets/storefront/` |
| Checkout customisation | §4 | `snippets/checkout/` |
| Partner app | §5 | `snippets/app/` |

---

## Section 1: Theme Development

### Theme file structure

```text
theme/
├── layout/           # theme.liquid, checkout.liquid
├── templates/        # JSON templates → sections
├── sections/         # reusable + schema (header, product-main)
├── snippets/         # partials ({% render %})
├── assets/           # CSS, JS, images
├── config/           # settings_schema.json, settings_data.json
├── locales/          # translations
└── blocks/           # theme blocks (Online Store 2.0+)
```

### Liquid syntax (essentials)

| Kind | Examples |
|------|----------|
| **Objects** | `{{ product.title }}`, `{{ cart.item_count }}`, `{{ shop.url }}` |
| **Filters** | `{{ price \| money }}`, `{{ title \| escape }}`, `{{ img \| image_url: width: 800 }}` |
| **Tags** | `{% if %}`, `{% for %}`, `{% render 'snippet' %}`, `{% section 'hero' %}` |

### Section schema (settings + blocks)

Sections expose merchant-editable settings in the theme editor. Pattern:

- `settings` — section-level (heading, colour).
- `blocks` — repeatable (testimonial, feature).
- `presets` — drag-in defaults.

See `snippets/liquid/section-announcement-bar.liquid`.

### Metafields

1. **Define** in Admin → Settings → Custom data (or GraphQL `metafieldDefinitionCreate`).
2. **Namespace.key** e.g. `custom.care_instructions`.
3. **Theme:** `{{ product.metafields.custom.care_instructions }}` or dynamic source in JSON template.

Use metafields for specs, size guides, SEO extras — not hardcoded HTML in templates.

### Common snippets

| Snippet | File |
|---------|------|
| Product card | `snippets/liquid/snippet-product-card.liquid` |
| Cart drawer | `snippets/liquid/snippet-cart-drawer.liquid` |
| Announcement bar | `snippets/liquid/section-announcement-bar.liquid` |

---

## Section 2: Shopify Admin API (Python)

### Authentication modes

| Type | Use case |
|------|----------|
| **Custom app (Admin)** | Single store automation; Admin API access token |
| **Public app** | App Store; OAuth per shop |
| **Legacy private app** | Deprecated — use custom app |

Env vars: `SHOPIFY_SHOP`, `SHOPIFY_ACCESS_TOKEN`, `SHOPIFY_API_VERSION` (e.g. `2025-01`).

### Library setup

```bash
pip install ShopifyAPI>=12.0.0,<13
```

See `snippets/python/auth_session.py` for `shopify.Session` + `shopify.ShopifyResource`.

### Common operations (snippets)

| Operation | File |
|-----------|------|
| List/create/update products | `snippets/python/products_crud.py` |
| Inventory levels | `snippets/python/inventory_levels.py` |
| Create orders | `snippets/python/orders_create.py` |
| Webhooks | `snippets/python/webhooks.py` |
| GraphQL bulk | `snippets/python/graphql_bulk.py` |

**Webhooks:** verify HMAC (`X-Shopify-Hmac-Sha256`) before processing — see `webhooks.py`.

---

## Section 3: Storefront API (React / Next.js)

### Access token

1. Admin → Apps → develop app → **Storefront API** scopes.
2. Generate **Storefront access token** (public, rate-limited).
3. Env: `NEXT_PUBLIC_SHOPIFY_STORE_DOMAIN`, `NEXT_PUBLIC_SHOPIFY_STOREFRONT_TOKEN`.

### GraphQL

- Endpoint: `https://{shop}.myshopify.com/api/2025-01/graphql.json`
- Header: `X-Shopify-Storefront-Access-Token`

Queries: products, collections, cart create/update — `snippets/storefront/queries.graphql`, `storefront_client.ts`.

### Next.js commerce

- Use `@shopify/hydrogen-react` or lightweight `fetch` + generated types.
- Cart: `cartCreate` → `cartLinesAdd` → checkout URL from `cart.checkoutUrl`.
- Prefer **Storefront Cart API** over legacy Checkout API for new builds.

See `snippets/storefront/nextjs-cart-example.tsx`.

---

## Section 4: Checkout Extensions

| Extension | Purpose |
|-----------|---------|
| **Shopify Functions** | Rust/Wasm — discounts, shipping, payment customisation |
| **Checkout UI extensions** | React — fields, upsells, trust badges at checkout |
| **Post-purchase** | One-click upsell after payment |

Scaffold with Shopify CLI:

```bash
shopify app generate extension
```

Functions run server-side at checkout; UI extensions run in checkout iframe with Polaris web components.

**Docs:** https://shopify.dev/docs/apps/build/checkout

---

## Section 5: App Development

1. **Partners Dashboard** → Create app → configure URLs.
2. **OAuth** — install flow, offline token storage — `snippets/app/oauth_flask.py`.
3. **Billing API** — recurring app charges for public apps.
4. **Embedded app** — App Bridge + session tokens in Admin iframe.

Required scopes: least privilege (`read_products`, `write_orders`, etc.).

---

## Procedure

1. Identify surface: theme vs Admin API vs headless vs app.
2. Confirm store URL, API version, and scopes.
3. Copy snippet → project; replace shop-specific IDs.
4. Test on **development store** before client theme push.
5. For theme: `shopify theme dev` → review → `shopify theme push` (unpublished theme first).

## Pitfalls

- Do not edit **live** theme without backup / duplicate theme.
- Storefront token in server components only when possible; never expose Admin token to browser.
- Webhook endpoints must be HTTPS and idempotent.
- API version pin — upgrade quarterly; breaking changes in release notes.

## Verification

- [ ] Theme lint: no Liquid errors in editor / `shopify theme check`
- [ ] API: `GET /admin/api/{version}/shop.json` returns 200
- [ ] Storefront: product query returns variants + `availableForSale`
- [ ] Webhook HMAC validation passes test payload
