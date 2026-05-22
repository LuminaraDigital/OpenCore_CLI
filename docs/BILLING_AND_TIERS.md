# Billing, tiers, and monetisation

## What ships in-repo today

| Capability | Status |
|------------|--------|
| **Native CMS** (`LUMINARA_CMS_MODE=native`) | Membership **tiers** and posts in local SQLite — suitable for drafts, gates, and agency workflows |
| **Ghost monetisation tools** | `ghost_monetisation` — MRR reports, tier sync when **external Ghost + Stripe** are configured |
| **Stripe checkout in Luminara Desktop** | **Not shipped** — no Payment Element, Checkout Session, or webhook handler in this repo |

## Paid tiers — choose a strategy

### A. Native CMS only (in-house / internal)

- Use native CMS for content and tier **metadata**.
- Do **not** advertise card payments or self-serve subscriptions.
- HEARTBEAT / cron can still run content and intel jobs.

### B. Public blog + real payments (Ghost + Stripe)

1. Host Ghost (VPS or Ghost(Pro)).
2. Connect **Stripe in Ghost Admin → Settings → Membership**.
3. Set in `~/.luminara/.env`:

   ```env
   LUMINARA_CMS_MODE=ghost   # or auto with GHOST_URL set
   GHOST_URL=https://blog.luminaradigital.io
   GHOST_ADMIN_API_KEY=...
   ```

4. Webhooks: `docs/GHOST_MEMBER_WEBHOOKS.md`, `docs/GHOST_MONETISATION.md`.

### C. Future: first-party billing

Would require a new integration (e.g. Stripe Billing + customer portal) — not present in OpenCore CLI today. Track as a product decision before external paid launch.

## Customer-facing messaging

| OK to say | Avoid until built |
|-----------|-------------------|
| "Membership tiers in CMS" | "Subscribe with card in the app" |
| "Weekly MRR report via Ghost" (if Ghost+Stripe live) | "Native app checkout" |
| "Agency uses your existing Stripe in Ghost" | "We process payments" (without Ghost/Stripe) |

See `docs/ENGINEERING_BEFORE_CUSTOMERS.md` for release gates.
