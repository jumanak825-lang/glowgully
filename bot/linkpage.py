"""Generates the link-in-bio page (docs/index.html, served free by GitHub Pages) in the Night rose look."""
from html import escape

from .config import DOCS

CSS = """
:root{color-scheme:dark;--bg:#1c0a14;--panel:#2a1220;--line:#4d2338;--ink:#f8e6ea;--muted:#c9a3ae;--rose:#e39a98;--rose2:#ffd9c9}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:radial-gradient(circle at 50% 0,#5c1a3b 0,transparent 60%) no-repeat,var(--bg);background-size:100% 700px,auto;color:var(--ink);font:16px/1.5 "DM Sans",system-ui,sans-serif;min-height:100vh}
main{max-width:560px;margin:0 auto;padding:48px 16px 40px}
header{text-align:center}
.mark{width:72px;height:72px;margin:0 auto 14px;border-radius:50%;display:grid;place-items:center;border:1.5px solid var(--rose);box-shadow:0 0 24px rgba(227,154,152,.35);font:400 26px Marcellus,Georgia,serif;color:var(--rose2)}
h1{font:400 clamp(40px,11vw,52px)/1.05 Marcellus,Georgia,serif;margin:0;background:linear-gradient(180deg,var(--rose2),var(--rose));-webkit-background-clip:text;background-clip:text;color:transparent}
.sub{color:var(--muted);margin:6px 0 18px}
.disc{border:1px solid var(--line);border-radius:14px;padding:10px 14px;font-size:14px;color:var(--muted);margin-bottom:16px}
.disc b{color:var(--ink)}
#q{width:100%;font:16px "DM Sans",sans-serif;color:var(--ink);background:var(--panel);border:1px solid var(--line);border-radius:999px;padding:12px 18px;margin-bottom:18px}
#q::placeholder{color:var(--muted)}
#q:focus,.card:focus-visible{outline:2px solid var(--rose);outline-offset:2px}
.card{display:flex;align-items:center;gap:14px;background:var(--panel);border:1px solid var(--line);border-radius:20px;padding:12px;margin-bottom:12px;text-decoration:none;color:inherit;transition:border-color .2s}
.card:hover{border-color:var(--rose)}
.card.new{border-color:var(--rose);box-shadow:0 0 28px -8px rgba(227,154,152,.45)}
.thumb{width:64px;height:64px;flex:none;border-radius:50%;overflow:hidden;background:#fff;box-shadow:0 0 0 2px var(--rose),0 0 22px rgba(227,154,152,.4)}
.thumb img{width:100%;height:100%;object-fit:cover;display:block}
.info{flex:1}
.num{font:400 14px Marcellus,serif;color:var(--rose2)}
.tag{font:700 11px "DM Sans",sans-serif;color:#2a0f1c;background:var(--rose);border-radius:999px;padding:2px 8px;margin-left:6px;vertical-align:1px}
h2{font-size:15px;font-weight:700;margin:2px 0;line-height:1.25}
.info p{margin:0;color:var(--muted);font-size:14px}
.go{flex:none;background:linear-gradient(135deg,var(--rose2),var(--rose));color:#2a0f1c;font-weight:700;font-size:14px;padding:10px 16px;border-radius:999px}
.empty,.none{text-align:center;color:var(--muted);padding:24px 0}
.none{display:none}
footer{text-align:center;color:var(--muted);font-size:13px;margin-top:28px}
@media(prefers-reduced-motion:reduce){.card{transition:none}}
"""

SEARCH_JS = """
{const q=document.getElementById('q'),cards=[...document.querySelectorAll('.card')],none=document.querySelector('.none');
q&&q.addEventListener('input',()=>{const v=q.value.trim().toLowerCase().replace(/^#/,'');let shown=0;
cards.forEach(c=>{const hit=!v||c.dataset.n===v||c.dataset.s.includes(v);c.hidden=!hit;if(hit)shown++});
none.style.display=shown?'none':'block'})}
"""


def build(state: dict, cfg: dict) -> None:
    posted = sorted((d for d in state["drafts"].values() if d["status"] == "posted"),
                    key=lambda d: d["number"], reverse=True)
    cards = []
    for i, d in enumerate(posted):
        p = d["product"]
        price = f"&#8377;{p['price_inr']:,}" if p.get("price_inr") else ""
        img = f'<img src="{escape(d["image_url"])}" alt="" loading="lazy">' if d.get("image_url") else ""
        search = escape(f"{p['brand']} {p['product_name']}".lower())
        cards.append(f"""
  <a class="card{' new' if i == 0 else ''}" href="{escape(d['affiliate_link'])}" target="_blank" rel="sponsored nofollow noopener" data-n="{d['number']}" data-s="{search}">
    <div class="thumb">{img}</div>
    <div class="info">
      <span class="num">No. {d['number']}</span>{'<span class="tag">Latest</span>' if i == 0 else ''}
      <h2>{escape(p['product_name'])}</h2>
      <p>{escape(p['brand'])}{' &middot; ' + price if price else ''}</p>
    </div>
    <span class="go">Shop</span>
  </a>""")
    name = escape(cfg["page_name"])
    initials = "".join(w[0] for w in cfg["page_name"].split()[:2]).upper()
    body = (
        '<input id="q" type="search" placeholder="Search a reel number or product" aria-label="Search products">'
        + "".join(cards) + '<p class="none">No match - check the number in the reel.</p>'
        if cards else '<p class="empty">First picks coming soon.</p>'
    )
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name} - shop the reels</title>
<meta name="description" content="{name}: every beauty product from our reels, numbered, with shop links.">
<meta name="theme-color" content="#1c0a14">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,400;9..40,700&family=Marcellus&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
<main>
  <header>
    <div class="mark">{escape(initials)}</div>
    <h1>{name}</h1>
    <p class="sub">Every product from our reels. Find yours by its number.</p>
  </header>
  <div class="disc"><b>Affiliate disclosure:</b> these are affiliate links. I may earn a commission if you buy,
  at no extra cost to you. Product details come from each brand's official page; prices can change.</div>
  {body}
  <footer>{name} &middot; Trending beauty, picked from the reels</footer>
</main>
<script>{SEARCH_JS}</script>
</body>
</html>
"""
    DOCS.mkdir(exist_ok=True)
    (DOCS / "index.html").write_text(html, encoding="utf-8")
