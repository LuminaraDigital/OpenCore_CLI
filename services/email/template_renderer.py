"""Responsive Luminara outreach HTML templates (email-client safe).

Inspired by table-based patterns from:
- https://github.com/ckissi/responsive-html-email-templates
- https://github.com/FullSphere/free-html-email-template
- https://github.com/atomjoy/proton (product/newsletter cards)
- https://github.com/nirajrajgor/email-templates (promotional layouts)

Note: True 3D/WebGL/JS are not supported in email. We use gradients, shadows,
and :hover on links/CTAs/cards (Apple Mail, iOS Mail, Gmail web).
"""

from __future__ import annotations

import html
import re
from typing import Any, Dict, List, Optional

from services.email.luminara_branded_email import (
    BRAND_NAME,
    BRAND_URL,
    BG,
    CARD,
    GOLD,
    GOLD_LIGHT,
    MUTED,
)

TEMPLATE_IDS = ("outreach_pro", "outreach_minimal", "outreach_features")


def list_templates() -> List[Dict[str, str]]:
    return [
        {
            "id": "outreach_3d",
            "name": "3D Interactive — hero + product cards",
            "description": "Black/gold hero band, hover-lift service cards, stats row, dual CTA (recommended)",
        },
        {
            "id": "outreach_pro",
            "name": "Pro — hook + features + CTA",
            "description": "Hook callout, three tiles, social proof, glowing CTA",
        },
        {
            "id": "outreach_promo",
            "name": "Promo offer strip",
            "description": "Bold gold offer banner + letter body (sales campaigns)",
        },
        {
            "id": "outreach_features",
            "name": "Features grid",
            "description": "Three Luminara capability tiles with hover lift",
        },
        {
            "id": "outreach_minimal",
            "name": "Minimal letter",
            "description": "Clean serif letter — maximum client compatibility",
        },
    ]


def _esc(text: str, *, quote: bool = False) -> str:
    return html.escape((text or "").strip(), quote=quote)


def _para(text: str) -> str:
    if not text:
        return ""
    if "<p" in text.lower():
        return text
    return (
        f"<p style='margin:0 0 14px;color:#e8e8e8;font-size:15px;line-height:1.65;'>"
        f"{_esc(text).replace(chr(10), '<br />')}</p>"
    )


def _mso_open() -> str:
    return "<!--[if mso]><table role='presentation' width='600'><tr><td><![endif]-->"


def _mso_close() -> str:
    return "<!--[if mso]></td></tr></table><![endif]-->"


def _head_styles() -> str:
    return f"""<style type="text/css">
    body {{ margin:0;padding:0; }}
    .lm-cta:hover {{
      filter: brightness(1.1);
      box-shadow: 0 8px 28px rgba(201,162,39,0.55) !important;
      transform: translateY(-1px);
    }}
    .lm-link:hover {{ color: {GOLD_LIGHT} !important; }}
    .lm-card:hover {{
      border-color: rgba(201,162,39,0.45) !important;
      box-shadow: 0 14px 36px rgba(0,0,0,0.5) !important;
    }}
    .lm-tile:hover {{
      background: #1c1c1c !important;
      border-color: rgba(201,162,39,0.5) !important;
    }}
    .lm-product:hover {{
      transform: translateY(-3px);
      border-color: rgba(232,197,71,0.55) !important;
      box-shadow: 0 18px 42px rgba(0,0,0,0.55), 0 0 24px rgba(201,162,39,0.2) !important;
    }}
    .lm-stat:hover {{
      background: #1a1810 !important;
      border-color: rgba(201,162,39,0.45) !important;
    }}
    .lm-ghost-cta:hover {{
      background: rgba(201,162,39,0.12) !important;
      border-color: {GOLD_LIGHT} !important;
      color: {GOLD_LIGHT} !important;
    }}
    .lm-promo-band:hover {{
      filter: brightness(1.06);
      box-shadow: 0 12px 36px rgba(201,162,39,0.35) !important;
    }}
    @media only screen and (max-width: 620px) {{
      .lm-stack {{ display:block !important; width:100% !important; }}
      .lm-pad {{ padding-left:20px !important; padding-right:20px !important; }}
    }}
  </style>"""


def _shell(preheader: str, body_rows: str) -> str:
    pre = _esc(preheader or "A note from Luminara Digital")
    return f"""<!DOCTYPE html>
<html lang="en" xmlns="http://www.w3.org/1999/xhtml">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="color-scheme" content="dark light" />
  <meta name="supported-color-schemes" content="dark light" />
  <title>{_esc(BRAND_NAME)}</title>
  {_head_styles()}
</head>
<body style="margin:0;padding:0;background:{BG};font-family:Georgia,'Times New Roman',Times,serif;">
  <div style="display:none;max-height:0;overflow:hidden;mso-hide:all;font-size:1px;color:{BG};">
    {pre}
  </div>
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background:{BG};">
    <tr>
      <td align="center" class="lm-pad" style="padding:36px 16px;">
        {_mso_open()}
        <table role="presentation" width="600" cellspacing="0" cellpadding="0" border="0"
               style="max-width:600px;width:100%;">
          <tr>
            <td align="center" style="padding-bottom:28px;">
              <div style="font-size:11px;letter-spacing:0.35em;text-transform:uppercase;color:{MUTED};">
                Outreach
              </div>
              <a href="{BRAND_URL}" class="lm-link"
                 style="display:inline-block;margin-top:8px;color:{GOLD};font-size:26px;font-weight:700;
                        letter-spacing:0.04em;text-decoration:none;
                        text-shadow:0 2px 12px rgba(201,162,39,0.4),0 4px 0 rgba(0,0,0,0.8);">
                {_esc(BRAND_NAME)}
              </a>
              <table role="presentation" align="center" cellspacing="0" cellpadding="0" style="margin-top:12px;">
                <tr>
                  <td style="height:3px;width:100px;background:linear-gradient(90deg,transparent,{GOLD},{GOLD_LIGHT},{GOLD},transparent);border-radius:2px;"></td>
                </tr>
              </table>
            </td>
          </tr>
          {body_rows}
          <tr>
            <td align="center" style="padding:28px 12px 8px;font-size:11px;color:{MUTED};line-height:1.6;">
              <a href="{BRAND_URL}" class="lm-link" style="color:{GOLD};text-decoration:none;">luminaradigital.io</a>
              · SEO · Paid media · Websites · Measurable growth
            </td>
          </tr>
        </table>
        {_mso_close()}
      </td>
    </tr>
  </table>
</body>
</html>"""


def _hook_block(hook: str) -> str:
    if not hook:
        return ""
    return f"""
    <tr>
      <td style="padding-bottom:20px;">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" class="lm-card"
               style="background:linear-gradient(135deg,#1a1810 0%,{CARD} 55%);
                      border:1px solid rgba(201,162,39,0.35);border-left:4px solid {GOLD};
                      border-radius:10px;box-shadow:0 10px 32px rgba(0,0,0,0.4);">
          <tr>
            <td style="padding:18px 22px;">
              <div style="font-size:10px;letter-spacing:0.2em;text-transform:uppercase;color:{GOLD};margin-bottom:8px;">
                What we noticed
              </div>
              <p style="margin:0;color:#f5f5f5;font-size:16px;line-height:1.55;font-style:italic;">
                {_esc(hook)}
              </p>
            </td>
          </tr>
        </table>
      </td>
    </tr>"""


def _feature_tiles() -> str:
    tiles = [
        ("Local SEO", "Rank where buyers search"),
        ("Paid media", "Ads that pay back"),
        ("Web & CRO", "Sites that convert"),
    ]
    cells = []
    for title, sub in tiles:
        cells.append(f"""
        <td class="lm-stack lm-tile" width="33%" valign="top"
            style="padding:6px;background:#121212;border:1px solid rgba(201,162,39,0.2);
                   border-radius:8px;text-align:center;">
          <div style="font-size:13px;font-weight:700;color:{GOLD};margin-bottom:6px;">{title}</div>
          <div style="font-size:11px;color:{MUTED};line-height:1.4;">{sub}</div>
        </td>""")
    return f"""
    <tr>
      <td style="padding:16px 0 20px;">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
          <tr>{"".join(cells)}</tr>
        </table>
      </td>
    </tr>"""


def _cta_block(label: str, url: str) -> str:
    if not url:
        url = f"{BRAND_URL}/contact"
    if not label:
        label = "Book a 15-minute call"
    return f"""
    <tr>
      <td align="center" style="padding:8px 0 4px;">
        <a href="{_esc(url, quote=True)}" class="lm-cta"
           style="display:inline-block;padding:16px 32px;background:linear-gradient(180deg,{GOLD_LIGHT} 0%,{GOLD} 55%,#a8861e 100%);
                  color:#0a0a0a;font-weight:700;font-size:15px;text-decoration:none;border-radius:10px;
                  box-shadow:0 4px 0 #6d5a14,0 8px 24px rgba(201,162,39,0.45);">
          {_esc(label)}
        </a>
      </td>
    </tr>"""


def _social_proof_block(text: str) -> str:
    if not text:
        return ""
    return f"""
    <tr>
      <td style="padding:12px 0;">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0"
               style="background:#0f0f0f;border-radius:8px;border:1px dashed rgba(201,162,39,0.3);">
          <tr>
            <td style="padding:14px 18px;font-size:14px;color:#d4d4d4;line-height:1.5;">
              <span style="color:{GOLD};font-size:18px;line-height:0;">“</span>
              {_esc(text)}
              <span style="color:{GOLD};font-size:18px;">”</span>
            </td>
          </tr>
        </table>
      </td>
    </tr>"""


def _hero_3d_band(business_name: str) -> str:
    who = _esc(business_name or "your business")
    return f"""
    <tr>
      <td style="padding-bottom:22px;">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" class="lm-promo-band"
               style="background:linear-gradient(145deg,#1f1a0d 0%,#141414 40%,#0d0d0d 100%);
                      border:1px solid rgba(201,162,39,0.35);border-radius:14px;
                      box-shadow:0 16px 48px rgba(0,0,0,0.55),inset 0 1px 0 rgba(232,197,71,0.15);">
          <tr>
            <td align="center" style="padding:28px 24px 22px;">
              <div style="font-size:10px;letter-spacing:0.28em;text-transform:uppercase;color:{MUTED};">
                Growth partner for local business
              </div>
              <div style="margin-top:12px;font-size:22px;font-weight:700;color:#fafafa;line-height:1.35;">
                Built for <span style="color:{GOLD_LIGHT};text-shadow:0 0 20px rgba(201,162,39,0.35);">{who}</span>
              </div>
              <table role="presentation" align="center" cellspacing="0" cellpadding="0" style="margin-top:16px;">
                <tr>
                  <td style="padding:6px 14px;background:rgba(201,162,39,0.15);border:1px solid rgba(201,162,39,0.4);
                             border-radius:20px;font-size:11px;color:{GOLD};letter-spacing:0.08em;">
                    SEO · Meta Ads · Shopify · Measurable ROI
                  </td>
                </tr>
              </table>
            </td>
          </tr>
        </table>
      </td>
    </tr>"""


def _product_cards_row(draft: Dict[str, Any]) -> str:
    """Proton-style product/service cards with hover lift."""
    cards = draft.get("feature_cards")
    if not isinstance(cards, list) or len(cards) < 2:
        cards = [
            {
                "title": "Get found",
                "subtitle": "Local SEO & AEO",
                "metric": "↑ visibility",
            },
            {
                "title": "Convert clicks",
                "subtitle": "Paid media & CRO",
                "metric": "↓ wasted spend",
            },
            {
                "title": "Scale trust",
                "subtitle": "Web & reviews",
                "metric": "↑ consults",
            },
        ]
    cells = []
    for item in cards[:3]:
        if not isinstance(item, dict):
            continue
        title = _esc(str(item.get("title") or ""))
        sub = _esc(str(item.get("subtitle") or ""))
        metric = _esc(str(item.get("metric") or ""))
        cells.append(f"""
        <td class="lm-stack lm-product" width="33%" valign="top"
            style="padding:10px 6px;background:linear-gradient(180deg,#181818 0%,#101010 100%);
                   border:1px solid rgba(201,162,39,0.25);border-radius:10px;text-align:center;
                   box-shadow:0 8px 24px rgba(0,0,0,0.4);">
          <div style="width:40px;height:40px;margin:0 auto 10px;border-radius:50%;
                      background:linear-gradient(135deg,{GOLD_LIGHT},{GOLD});
                      box-shadow:0 4px 12px rgba(201,162,39,0.5);line-height:40px;font-size:18px;color:#0a0a0a;">◆</div>
          <div style="font-size:13px;font-weight:700;color:#f5f5f5;margin-bottom:4px;">{title}</div>
          <div style="font-size:11px;color:{MUTED};line-height:1.35;margin-bottom:8px;">{sub}</div>
          <div style="font-size:12px;font-weight:700;color:{GOLD};">{metric}</div>
        </td>""")
    if not cells:
        return ""
    return f"""
    <tr>
      <td style="padding:4px 0 18px;">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
          <tr>{"".join(cells)}</tr>
        </table>
      </td>
    </tr>"""


def _stats_row() -> str:
    stats = [
        ("30%", "avg. form-fill lift"),
        ("15 min", "strategy call"),
        ("B2B", "local focus"),
    ]
    cells = []
    for val, label in stats:
        cells.append(f"""
        <td class="lm-stack lm-stat" width="33%" align="center"
            style="padding:12px 8px;background:#0f0f0f;border:1px solid rgba(201,162,39,0.18);
                   border-radius:8px;">
          <div style="font-size:20px;font-weight:700;color:{GOLD_LIGHT};line-height:1.2;">{val}</div>
          <div style="font-size:10px;color:{MUTED};margin-top:4px;text-transform:uppercase;letter-spacing:0.06em;">{label}</div>
        </td>""")
    return f"""
    <tr>
      <td style="padding:0 0 20px;">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
          <tr>{"".join(cells)}</tr>
        </table>
      </td>
    </tr>"""


def _ghost_cta(label: str, url: str) -> str:
    if not url:
        url = BRAND_URL
    if not label:
        label = "See our work"
    return f"""
    <tr>
      <td align="center" style="padding:6px 0 12px;">
        <a href="{_esc(url, quote=True)}" class="lm-ghost-cta"
           style="display:inline-block;padding:12px 24px;border:1px solid rgba(201,162,39,0.45);
                  color:{GOLD};font-size:13px;font-weight:600;text-decoration:none;border-radius:8px;
                  background:rgba(201,162,39,0.06);">
          {_esc(label)}
        </a>
      </td>
    </tr>"""


def render_outreach_3d(draft: Dict[str, Any], *, preheader: str = "") -> str:
    """Flagship interactive layout — hero, product cards, stats, dual CTAs."""
    recipient = draft.get("business_name") or "your business"
    pre = preheader or draft.get("hook_observation") or f"Growth idea for {recipient}"
    cta_url = str(draft.get("cta_url") or BRAND_URL)
    body_inner = "".join(
        [
            _hero_3d_band(str(recipient)),
            _hook_block(str(draft.get("hook_observation") or "")),
            f"""<tr><td class="lm-card" style="background:{CARD};border:1px solid rgba(201,162,39,0.22);
                border-radius:12px;padding:26px 28px;box-shadow:0 14px 44px rgba(0,0,0,0.5);">
              {_para(draft.get("opening_line") or "")}
              {_para(draft.get("problem_connection") or "")}
              {_para(draft.get("value_proposition") or "")}
            </td></tr>""",
            _product_cards_row(draft),
            _stats_row(),
            _social_proof_block(str(draft.get("social_proof") or "")),
            _cta_block(
                str(draft.get("cta") or "Book a 15-minute call"),
                cta_url,
            ),
            _ghost_cta("View case studies", f"{BRAND_URL.rstrip('/')}/work"),
        ]
    )
    ps = draft.get("ps_line")
    if ps:
        body_inner += f"""
        <tr><td style="padding-top:12px;font-size:13px;color:{MUTED};font-style:italic;">
          P.S. {_esc(str(ps))}
        </td></tr>"""
    if not (draft.get("opening_line") or draft.get("body_markdown")):
        body_inner = f"""<tr><td>{_para(draft.get("body_markdown") or "Hello,")}</td></tr>""" + body_inner
    return _shell(pre, body_inner)


def render_outreach_promo(draft: Dict[str, Any], *, preheader: str = "") -> str:
    """Promotional strip + letter (nirajrajgor promotional-offer style)."""
    offer = _esc(
        str(draft.get("promo_headline") or "New client slots — strategy call this month")
    )
    pre = preheader or offer
    main = "".join(
        [
            _para(draft.get("opening_line") or ""),
            _para(draft.get("problem_connection") or draft.get("value_proposition") or ""),
            _para(draft.get("body_markdown") or ""),
        ]
    )
    body = f"""
    <tr>
      <td class="lm-promo-band" style="padding-bottom:20px;">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0"
               style="background:linear-gradient(90deg,#3d3208 0%,{GOLD} 45%,#a8861e 100%);
                      border-radius:12px;box-shadow:0 10px 32px rgba(201,162,39,0.35);">
          <tr>
            <td align="center" style="padding:22px 20px;">
              <div style="font-size:11px;letter-spacing:0.2em;text-transform:uppercase;color:#0a0a0a;opacity:0.75;">
                Limited availability
              </div>
              <div style="margin-top:8px;font-size:20px;font-weight:700;color:#0a0a0a;line-height:1.35;">
                {offer}
              </div>
            </td>
          </tr>
        </table>
      </td>
    </tr>
    <tr><td class="lm-card" style="background:{CARD};border-radius:12px;padding:24px 26px;
        border:1px solid rgba(201,162,39,0.2);">{main}</td></tr>
    {_social_proof_block(str(draft.get("social_proof") or ""))}
    {_cta_block(str(draft.get("cta") or "Claim your slot"), str(draft.get("cta_url") or BRAND_URL))}
    """
    return _shell(pre, body)


def render_outreach_pro(draft: Dict[str, Any], *, preheader: str = "") -> str:
    recipient = draft.get("business_name") or "your business"
    pre = preheader or draft.get("hook_observation") or f"Idea for {recipient}"
    body_inner = "".join(
        [
            _hook_block(str(draft.get("hook_observation") or "")),
            f"""<tr><td class="lm-card" style="background:{CARD};border:1px solid rgba(201,162,39,0.22);
                border-radius:12px;padding:28px 30px;box-shadow:0 12px 40px rgba(0,0,0,0.45);">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                <tr><td>
                  {_para(draft.get("opening_line") or "")}
                  {_para(draft.get("problem_connection") or "")}
                  {_para(draft.get("value_proposition") or "")}
                </td></tr>
              </table>
            </td></tr>""",
            _feature_tiles(),
            _social_proof_block(str(draft.get("social_proof") or "")),
            _cta_block(
                str(draft.get("cta") or "Book a quick call"),
                str(draft.get("cta_url") or BRAND_URL),
            ),
        ]
    )
    ps = draft.get("ps_line")
    if ps:
        body_inner += f"""
        <tr><td style="padding-top:16px;font-size:13px;color:{MUTED};font-style:italic;">
          P.S. {_esc(str(ps))}
        </td></tr>"""
    if not (draft.get("opening_line") or draft.get("body_markdown")):
        body_inner = f"""<tr><td>{_para(draft.get("body_markdown") or "Hello,")}</td></tr>""" + body_inner
    return _shell(pre, body_inner)


def render_outreach_features(draft: Dict[str, Any], *, preheader: str = "") -> str:
    pre = preheader or draft.get("hook_observation") or "How Luminara helps local businesses grow"
    main = _para(draft.get("value_proposition") or draft.get("body_markdown") or "")
    body = _hook_block(str(draft.get("hook_observation") or "")) + f"""
    <tr><td class="lm-card" style="background:{CARD};border-radius:12px;padding:24px;
        border:1px solid rgba(201,162,39,0.2);">{main}</td></tr>
    """ + _feature_tiles() + _cta_block(str(draft.get("cta") or "Let's talk"), str(draft.get("cta_url") or BRAND_URL))
    return _shell(pre, body)


def render_outreach_minimal(draft: Dict[str, Any], *, preheader: str = "") -> str:
    from services.email.luminara_branded_email import wrap_html_email

    body = draft.get("body_markdown") or "\n\n".join(
        filter(
            None,
            [
                draft.get("opening_line"),
                draft.get("problem_connection"),
                draft.get("value_proposition"),
                draft.get("social_proof"),
                draft.get("cta"),
            ],
        )
    )
    return wrap_html_email(
        str(body),
        preview_line=preheader or str(draft.get("hook_observation") or ""),
        cta_label=str(draft.get("cta") or "")[:40] or None,
        cta_url=str(draft.get("cta_url") or BRAND_URL) or None,
    )


def draft_from_email_draft_obj(draft: Any, *, business_name: str = "") -> Dict[str, Any]:
    """Build render dict from EmailDraft dataclass or dict."""
    if isinstance(draft, dict):
        d = dict(draft)
    else:
        d = {
            "subject_variants": getattr(draft, "subject_variants", []),
            "opening_line": getattr(draft, "opening_line", ""),
            "problem_connection": getattr(draft, "problem_connection", ""),
            "value_proposition": getattr(draft, "value_proposition", ""),
            "social_proof": getattr(draft, "social_proof", ""),
            "cta": getattr(draft, "cta", ""),
            "body_markdown": getattr(draft, "body_markdown", ""),
            "hook_observation": getattr(draft, "hook_observation", ""),
            "ps_line": getattr(draft, "ps_line", ""),
        }
    if business_name:
        d["business_name"] = business_name
    return d


def parse_draft_from_markdown(markdown: str, business_name: str = "") -> Dict[str, Any]:
    """Best-effort struct from stored lead.email_draft markdown."""
    text = markdown or ""
    subjects: List[str] = []
    m = re.search(r"## Subject variants\s*\n(.*?)(?:\n## |\Z)", text, re.S | re.I)
    if m:
        for line in m.group(1).strip().splitlines():
            line = re.sub(r"^\d+\.\s*", "", line.strip())
            if line:
                subjects.append(line)
    body = re.sub(r"## Subject variants\s*\n.*?(?=\n\n|\Z)", "", text, flags=re.S | re.I).strip()
    ps = None
    ps_m = re.search(r"P\.S\.\s*(.+)$", body, re.I | re.M)
    if ps_m:
        ps = ps_m.group(1).strip()
        body = body[: ps_m.start()].strip()
    return {
        "subject_variants": subjects,
        "body_markdown": body,
        "business_name": business_name,
        "ps_line": ps,
        "opening_line": "",
        "problem_connection": "",
        "value_proposition": "",
        "social_proof": "",
        "cta": "Reply to this email",
        "hook_observation": "",
    }


def render_outreach_template(
    draft: Dict[str, Any],
    *,
    template_id: str = "outreach_3d",
    preheader: str = "",
) -> str:
    tid = (template_id or "outreach_3d").strip().lower()
    if tid == "outreach_3d":
        return render_outreach_3d(draft, preheader=preheader)
    if tid == "outreach_promo":
        return render_outreach_promo(draft, preheader=preheader)
    if tid == "outreach_features":
        return render_outreach_features(draft, preheader=preheader)
    if tid == "outreach_minimal":
        return render_outreach_minimal(draft, preheader=preheader)
    if tid == "outreach_pro":
        return render_outreach_pro(draft, preheader=preheader)
    return render_outreach_3d(draft, preheader=preheader)
