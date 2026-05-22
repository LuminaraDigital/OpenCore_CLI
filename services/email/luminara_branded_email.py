"""Luminara Digital branded HTML + plain-text wrappers for every outbound email."""

from __future__ import annotations

import html
import re
from typing import Optional, Tuple

BRAND_NAME = "Luminara Digital"
BRAND_URL = "https://luminaradigital.io"
GOLD = "#C9A227"
GOLD_LIGHT = "#E8C547"
BG = "#0a0a0a"
CARD = "#141414"
MUTED = "#9ca3af"


def _markdownish_to_html(body: str) -> str:
    """Lightweight body formatting — keeps dependencies out of the send path."""
    text = (body or "").strip()
    if not text:
        return "<p style='margin:0;color:#e5e5e5;'> </p>"
    if "<p" in text.lower() or "<div" in text.lower():
        return text
    escaped = html.escape(text)
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", escaped) if p.strip()]
    if not paragraphs:
        paragraphs = [escaped]
    parts = []
    for p in paragraphs:
        p_html = p.replace("\n", "<br />")
        parts.append(
            f"<p style='margin:0 0 14px;color:#e5e5e5;font-size:15px;line-height:1.65;'>{p_html}</p>"
        )
    return "".join(parts)


def wrap_html_email(
    body: str,
    *,
    preview_line: Optional[str] = None,
    cta_label: Optional[str] = None,
    cta_url: Optional[str] = None,
) -> str:
    """Black + gold Luminara shell with email-safe CSS (hover on links/CTA where supported)."""
    inner = _markdownish_to_html(body)
    preheader = html.escape(preview_line or "Personal outreach from Luminara Digital")
    cta_block = ""
    if cta_url and cta_label:
        safe_url = html.escape(cta_url, quote=True)
        safe_label = html.escape(cta_label)
        cta_block = f"""
        <tr>
          <td align="center" style="padding:8px 0 20px;">
            <a href="{safe_url}" class="luminara-cta"
               style="display:inline-block;padding:14px 28px;background:linear-gradient(180deg,{GOLD_LIGHT},{GOLD});
                      color:#0a0a0a;font-weight:700;font-size:14px;text-decoration:none;border-radius:8px;
                      box-shadow:0 4px 14px rgba(201,162,39,0.45),0 2px 0 #8a7018;">
              {safe_label}
            </a>
          </td>
        </tr>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="color-scheme" content="dark" />
  <title>{html.escape(BRAND_NAME)}</title>
  <style type="text/css">
    .luminara-cta:hover {{
      filter: brightness(1.08);
      box-shadow: 0 6px 20px rgba(201,162,39,0.55) !important;
    }}
    .luminara-link:hover {{ color: {GOLD_LIGHT} !important; text-decoration: underline !important; }}
    .luminara-card:hover {{ box-shadow: 0 12px 40px rgba(0,0,0,0.55), 0 0 0 1px rgba(201,162,39,0.15) !important; }}
  </style>
</head>
<body style="margin:0;padding:0;background:{BG};font-family:Georgia,'Times New Roman',serif;">
  <div style="display:none;max-height:0;overflow:hidden;mso-hide:all;">{preheader}</div>
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:{BG};">
    <tr>
      <td align="center" style="padding:32px 16px;">
        <table role="presentation" width="600" cellspacing="0" cellpadding="0" style="max-width:600px;width:100%;">
          <tr>
            <td align="center" style="padding-bottom:24px;">
              <a href="{BRAND_URL}" class="luminara-link"
                 style="color:{GOLD};font-size:22px;font-weight:700;letter-spacing:0.06em;text-decoration:none;
                        text-shadow:0 2px 8px rgba(201,162,39,0.35);">
                {html.escape(BRAND_NAME)}
              </a>
              <div style="height:3px;width:72px;margin:10px auto 0;background:linear-gradient(90deg,transparent,{GOLD},transparent);"></div>
            </td>
          </tr>
          <tr>
            <td class="luminara-card"
                style="background:{CARD};border:1px solid rgba(201,162,39,0.25);border-radius:12px;padding:28px 32px;
                       box-shadow:0 8px 32px rgba(0,0,0,0.45),0 1px 0 rgba(201,162,39,0.12) inset;">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                <tr><td>{inner}</td></tr>
                {cta_block}
              </table>
            </td>
          </tr>
          <tr>
            <td align="center" style="padding:24px 8px 8px;font-size:11px;color:{MUTED};line-height:1.5;">
              Sent via <a href="{BRAND_URL}" class="luminara-link" style="color:{GOLD};text-decoration:none;">{html.escape(BRAND_NAME)}</a>
              · AI-assisted outreach for Australian SMBs
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def wrap_plain_email(body: str) -> str:
    """Plain-text footer so non-HTML clients still show Luminara branding."""
    text = (body or "").strip()
    footer = (
        f"\n\n—\n{BRAND_NAME}\n{BRAND_URL}\n"
        "AI-assisted marketing & outreach · luminaradigital.io"
    )
    if footer.strip() in text:
        return text
    return f"{text}{footer}"


def prepare_branded_email(
    body: str,
    *,
    preview_line: Optional[str] = None,
    cta_label: Optional[str] = None,
    cta_url: Optional[str] = None,
    template_id: Optional[str] = None,
    draft_struct: Optional[dict] = None,
    business_name: str = "",
) -> Tuple[str, str]:
    """Return (plain_text, html) for multipart send."""
    plain = wrap_plain_email(body)
    if template_id and template_id != "plain" and (draft_struct or body):
        from services.email.template_renderer import (
            draft_from_email_draft_obj,
            render_outreach_template,
        )

        struct = draft_from_email_draft_obj(
            draft_struct or {"body_markdown": body},
            business_name=business_name,
        )
        if cta_label:
            struct["cta"] = cta_label
        if cta_url:
            struct["cta_url"] = cta_url
        html_out = render_outreach_template(
            struct,
            template_id=template_id,
            preheader=preview_line or "",
        )
    else:
        html_out = wrap_html_email(
            body,
            preview_line=preview_line,
            cta_label=cta_label,
            cta_url=cta_url,
        )
    return plain, html_out
