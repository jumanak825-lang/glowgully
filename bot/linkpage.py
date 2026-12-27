"""Builds the link-in-bio website (docs/index.html, free on GitHub Pages) from posted drafts.

Design: 'Marquee lights' (Night rose palette, Bodoni Moda + Jost). Features: search by reel number/name,
category chips, price/brand filters, sort, saved items (on the visitor's device), share, quick view with
brand facts and the reel link, deep links (#item-12), jump-to-number, random pick, load more, SEO tags.
"""
import json
import os
import re
from datetime import datetime, timezone
from html import escape
from pathlib import Path

from .config import DOCS

TEMPLATE = Path(__file__).with_name("site_template.html")


def _clean(text: str, cfg: dict) -> str | None:
    """Drop anything that trips the banned-claims list, and stale price lines."""
    if not text:
        return None
    if any(re.search(p, text, re.I) for p in cfg["banned_claims"]):
        return None
    if re.search(r"₹|\bRs\.?\s?\d|\bMRP\b|% off", text, re.I):
        return None
    return text.strip()


def _site_url(cfg: dict) -> str:
    if cfg.get("site_url"):
        return cfg["site_url"]
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if "/" in repo:
        owner, name = repo.split("/", 1)
        return f"https://{owner.lower()}.github.io/{name}/"
    return ""


def site_products(state: dict, cfg: dict) -> list[dict]:
    out = []
    for d in state["drafts"].values():
        if d["status"] != "posted":
            continue
        p = d["product"]
        posted = d.get("posted") or d.get("created")
        out.append({
            "n": d["number"],
            "name": p["product_name"],
            "brand": p["brand"],
            "cat": (p.get("category") or "").split("|")[0].strip().capitalize() or None,
            "price": p.get("price_inr"),
            "img": d.get("image_url"),
            "link": d["affiliate_link"],
            "url": p.get("product_url"),
            "reel": d.get("permalink"),
            "posted": posted,
            "checked": datetime.fromisoformat(posted).strftime("%d %b %Y") if posted else None,
            "why": _clean(p.get("trend_evidence", ""), cfg),
            "facts": [f for f in (_clean(x, cfg) for x in p.get("key_facts", [])) if f][:5],
        })
    return sorted(out, key=lambda x: x["n"], reverse=True)


def render(products: list[dict], cfg: dict, extra_head: str = "") -> str:
    name = cfg["page_name"]
    ig = cfg.get("instagram_handle", "").lstrip("@")
    ig_url = f"https://www.instagram.com/{ig}/" if ig else "https://www.instagram.com/"
    url = _site_url(cfg)
    updated = datetime.now(timezone.utc).strftime("%d %b %Y")
    jsonld = {
        "@context": "https://schema.org", "@type": "ItemList", "name": f"{name} - shop the reels",
        "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": p["name"],
                             "url": p.get("url") or p["link"]} for i, p in enumerate(products[:50])],
    }
    noscript = "".join(
        f'<p><a href="{escape(p["link"])}" rel="sponsored nofollow">No. {p["n"]}: {escape(p["name"])} '
        f'({escape(p["brand"])})</a></p>' for p in products) or "<p>First picks coming soon.</p>"

    def js(obj) -> str:  # safe inside <script>
        return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")

    html = TEMPLATE.read_text(encoding="utf-8")
    for key, val in {
        "__EXTRA_HEAD__": extra_head,
        "__NAME__": escape(name),
        "__INITIALS__": escape("".join(w[0] for w in name.split()[:2]).upper()),
        "__OG_IMAGE__": escape(products[0]["img"] if products and products[0].get("img") else ""),
        "__SITE_URL__": escape(url),
        "__IG_URL__": escape(ig_url),
        "__IG__": escape(ig or "instagram"),
        "__UPDATED__": updated,
        "__NOSCRIPT__": noscript,
        "__JSONLD__": js(jsonld),
        "__DATA__": js(products),
    }.items():
        html = html.replace(key, val)
    palette = cfg.get("site_palette", "frame")
    return html.replace('<body class="__PALETTE__">', f'<body class="pal-{escape(palette)}" data-updated="{updated}">', 1)


def build(state: dict, cfg: dict) -> None:
    DOCS.mkdir(exist_ok=True)
    (DOCS / "index.html").write_text(render(site_products(state, cfg), cfg), encoding="utf-8")
