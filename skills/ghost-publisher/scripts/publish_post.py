#!/usr/bin/env python3
"""CLI helper — publish to Ghost CMS (loads ~/.luminara/.env when present)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[3]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))


def _load_env() -> None:
    for key in ("LUMINARA_HOME", "OPENCORE_HOME", "HERMES_HOME"):
        import os

        raw = os.environ.get(key)
        if raw:
            env_file = Path(raw).expanduser() / ".env"
            if env_file.is_file():
                for line in env_file.read_text(encoding="utf-8").splitlines():
                    s = line.strip()
                    if not s or s.startswith("#") or "=" not in s:
                        continue
                    k, _, v = s.partition("=")
                    k = k.strip()
                    v = v.strip().strip("'\"")
                    if k and k not in os.environ:
                        os.environ[k] = v
            break
    else:
        default = Path.home() / ".luminara" / ".env"
        if default.is_file():
            import os

            for line in default.read_text(encoding="utf-8").splitlines():
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, _, v = s.partition("=")
                k, v = k.strip(), v.strip().strip("'\"")
                if k and k not in os.environ:
                    os.environ[k] = v


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish to Luminara Ghost CMS")
    parser.add_argument("--title", required=True)
    parser.add_argument("--html", default="")
    parser.add_argument("--html-file", default="")
    parser.add_argument("--tags", default="", help="Comma-separated tags")
    parser.add_argument(
        "--action",
        choices=["draft", "publish", "schedule"],
        default="draft",
    )
    parser.add_argument("--visibility", default="public", choices=["public", "members", "paid"])
    parser.add_argument("--published-at", default="", help="ISO8601 for schedule")
    parser.add_argument("--meta-title", default="")
    parser.add_argument("--meta-description", default="")
    parser.add_argument("--feature-image", default="")
    args = parser.parse_args()

    _load_env()
    from services.ghost_cms.client import GhostCmsClient, GhostCmsError

    html = args.html
    if args.html_file:
        html = Path(args.html_file).read_text(encoding="utf-8")
    if not html.strip():
        print("error: provide --html or --html-file", file=sys.stderr)
        return 1

    tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    client = GhostCmsClient()
    try:
        if args.action == "publish":
            data = client.publish_post(
                title=args.title,
                html=html,
                tags=tags,
                visibility=args.visibility,
                meta_title=args.meta_title,
                meta_description=args.meta_description,
                feature_image=args.feature_image,
            )
        elif args.action == "schedule":
            if not args.published_at:
                print("error: --published-at required for schedule", file=sys.stderr)
                return 1
            data = client.create_post(
                title=args.title,
                html=html,
                tags=tags,
                status="scheduled",
                visibility=args.visibility,
                published_at=args.published_at,
                meta_title=args.meta_title,
                meta_description=args.meta_description,
                feature_image=args.feature_image,
            )
        else:
            data = client.create_post(
                title=args.title,
                html=html,
                tags=tags,
                status="draft",
                visibility=args.visibility,
                meta_title=args.meta_title,
                meta_description=args.meta_description,
                feature_image=args.feature_image,
            )
    except GhostCmsError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    posts = data.get("posts") or []
    if posts:
        p = posts[0]
        print(f"ok id={p.get('id')} status={p.get('status')} url={p.get('url')}")
    else:
        print(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
