# Luminara HTML email templates

Outbound sends use **multipart** email: plain text + branded HTML.

## Templates (built-in)

| ID | Use case |
|----|----------|
| **`outreach_3d`** | **Default** — hero band, hook card, proton-style product cards with hover lift, stats row, dual CTA |
| `outreach_pro` | Hook callout, three tiles, social proof, glowing CTA |
| `outreach_promo` | Bold gold offer strip + letter (campaigns / scarcity) |
| `outreach_features` | Capability grid + shorter body |
| `outreach_minimal` | Simple letter — widest client support |

Switch per lead:

- **Leads → AI draft** — pick template before Generate
- **Leads → HTML email preview** — change template after draft
- Chat: *“Use the 3D interactive HTML template for this lead”*

## Design system (black & gold)

- Background `#0a0a0a`, card `#141414`, gold `#C9A227` / `#E8C547`
- Table-based 600px layout (Outlook-safe MSO snippets)
- **Interactive** (where supported): `:hover` on CTA, ghost button, product cards, stats, promo band
- **“3D”** via layered shadows, inset highlights, gradient CTAs — not WebGL/JS

### Client support

| Effect | Apple Mail / iOS | Gmail (web) | Outlook desktop |
|--------|------------------|-------------|-----------------|
| Hover lift on cards | Yes | Yes | No (static) |
| Gradient CTA glow | Yes | Mostly | Flat fallback |
| Dark background | Yes | Yes | Partial |

Always sends a **plain-text** part for clients that strip HTML.

## Inspiration repos (patterns only)

Layouts follow responsive table techniques from these projects (not vendored in-tree):

1. [ckissi/responsive-html-email-templates](https://github.com/ckissi/responsive-html-email-templates)
2. [FullSphere/free-html-email-template](https://github.com/FullSphere/free-html-email-template)
3. [atomjoy/proton](https://github.com/atomjoy/proton) — product/newsletter card rows
4. [nirajrajgor/email-templates](https://github.com/nirajrajgor/email-templates) — promotional offer strip

To add layouts, extend `services/email/template_renderer.py` and register in `list_templates()`.

## API

- `GET /leads/email-templates` — list templates
- `GET /leads/{id}/email-html?template_id=outreach_3d` — preview HTML
- `POST /leads/{id}/email-template` — `{ "template_id": "outreach_3d" }`
- `POST /leads/{id}/draft-email` — optional `email_template_id` in body

## Code path

```
EmailDraft → draft_struct in lead meta
  → render_outreach_template() in template_renderer.py
  → prepare_branded_email() in luminara_branded_email.py
  → EmailExecutor multipart send
```

Default template on **AI draft** is `outreach_3d`.

## Custom feature cards (optional)

Pass in `draft_struct.feature_cards` as JSON:

```json
[
  {"title": "SEO", "subtitle": "Maps + AEO", "metric": "↑ calls"},
  {"title": "Meta Ads", "subtitle": "ROAS focus", "metric": "↓ CPL"},
  {"title": "Site CRO", "subtitle": "Speed + UX", "metric": "↑ leads"}
]
```

The AI personaliser can be extended later to fill this from Business DNA.
