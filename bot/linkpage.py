"""Generates the link-in-bio page (docs/index.html, served free by GitHub Pages)."""
from html import escape

from .config import DOCS


def build(state: dict, cfg: dict) -> None:
    posted = sorted((d for d in state["drafts"].values() if d["status"] == "posted"),
                    key=lambda d: d["number"], reverse=True)
    cards = []
    for d in posted:
        p = d["product"]
        price = f"Rs. {p['price_inr']:,}" if p.get("price_inr") else ""
        img = f'<img src="{escape(d["image_url"])}" alt="" loading="lazy">' if d.get("image_url") else ""
        cards.append(f"""
    <a class="card" href="{escape(d['affiliate_link'])}" target="_blank" rel="sponsored nofollow noopener">
      <div class="thumb">{img}</div>
      <div class="info">
        <span class="num">#{d['number']}</span>
        <h2>{escape(p['product_name'])}</h2>
        <p>{escape(p['brand'])}{' &middot; ' + price if price else ''}</p>
      </div>
      <span class="go">Shop</span>
    </a>""")
    empty = '<p class="empty">First picks coming soon.</p>' if not cards else ""
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(cfg['page_name'])} - shop the reels</title>
<style>
  :root {{ --ink:#211e29; --muted:#6b6275; --bg:#fff5f8; --accent:#d6336c; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--ink); }}
  main {{ max-width:560px; margin:0 auto; padding:28px 16px 48px; }}
  h1 {{ font-size:1.6rem; margin:0 0 4px; text-align:center; }}
  .sub {{ text-align:center; color:var(--muted); margin:0 0 16px; }}
  .disclosure {{ background:#fff; border:1px solid #f1d3de; border-radius:12px; padding:10px 14px;
                 font-size:.85rem; color:var(--muted); margin-bottom:18px; }}
  .card {{ display:flex; align-items:center; gap:14px; background:#fff; border-radius:16px; padding:10px;
           margin-bottom:12px; text-decoration:none; color:inherit; box-shadow:0 2px 10px rgba(120,40,80,.08); }}
  .thumb {{ width:76px; height:76px; flex:none; border-radius:12px; overflow:hidden; background:#f6eef2; }}
  .thumb img {{ width:100%; height:100%; object-fit:cover; }}
  .info {{ flex:1; min-width:0; }}
  .num {{ font-size:.75rem; font-weight:700; color:var(--accent); }}
  h2 {{ font-size:1rem; margin:2px 0; line-height:1.25; }}
  .info p {{ margin:0; color:var(--muted); font-size:.85rem; }}
  .go {{ background:var(--accent); color:#fff; font-weight:700; font-size:.85rem; padding:8px 14px; border-radius:999px; }}
  .empty {{ text-align:center; color:var(--muted); }}
</style>
</head>
<body>
<main>
  <h1>{escape(cfg['page_name'])}</h1>
  <p class="sub">Find the product by its number in the reel</p>
  <div class="disclosure"><strong>Affiliate disclosure:</strong> links below are affiliate links. I may earn a
  commission if you buy, at no extra cost to you. Product details come from each brand's official page.
  Prices can change - check the brand's site.</div>
  {''.join(cards)}{empty}
</main>
</body>
</html>
"""
    DOCS.mkdir(exist_ok=True)
    (DOCS / "index.html").write_text(html, encoding="utf-8")
