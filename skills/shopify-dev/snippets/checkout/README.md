# Checkout extensions

Scaffold with Shopify CLI from your app directory:

```bash
shopify app generate extension --template checkout_ui
shopify app generate extension --template function
shopify app generate extension --template post_purchase
```

| Type | Use |
|------|-----|
| **Function** | Discount rules, shipping, payment customization (Rust → Wasm) |
| **Checkout UI** | Custom fields, upsell banners, B2B PO number |
| **Post-purchase** | One-click upsell after payment |

Docs: https://shopify.dev/docs/apps/build/checkout

Deploy: `shopify app deploy` — extensions version with app releases.
