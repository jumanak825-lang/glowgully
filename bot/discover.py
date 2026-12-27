"""The 'agent': researches in-demand products and writes a compliant Reel script for each."""
from datetime import date

from . import compliance, llm

RULES = """STRICT RULES (Indian law - Consumer Protection Act 2019, CCPA endorsement guidelines,
ASCI code, Drugs & Magic Remedies Act, Cosmetics Rules 2020):
- We are a CURATION page, not a reviewer. Never use first-person usage claims
  ("I tried", "I use", "my skin", "my favourite", "holy grail for me").
- No medical/drug claims: never say cure, treat, heal, prevent disease, remove permanently,
  regrow hair, stop hair fall, etc. Describe what the product IS and what the BRAND says it is for.
- No fairness / whitening / skin-lightening language at all.
- Never use: guaranteed, 100%, miracle, overnight, no side effects, chemical-free, toxin-free,
  clinically proven/tested, dermatologist/doctor recommended, best/#1 in India, cheapest.
- Never invent prices, discounts, ingredients or results. Every fact must come from the
  brand's official product page. If the price is unclear, use null.
- Say "trending", "popular" or "best-selling" only if your trend evidence supports it.
- Clean, punchy, friendly English. No emojis in on-screen text or voiceover."""

SCHEMA = """{
  "brand": "Brand name",
  "product_name": "Exact product name",
  "product_url": "https://<brand's own website>/<product page>",
  "price_inr": 499,
  "category": "serum | sunscreen | moisturiser | cleanser | lip | ...",
  "trend_evidence": "one sentence on why it's in demand right now",
  "trend_sources": ["https://...", "https://..."],
  "key_facts": ["3-5 facts copied faithfully from the official page"],
  "script": {
    "hook": "on-screen text, max 7 words, scroll-stopping",
    "points": ["on-screen text, max 8 words", "...", "..."],
    "cta": "on-screen text, max 7 words",
    "voiceover": ["hook line", "point 1 line", "point 2 line", "point 3 line",
                  "cta line - must say the link is in bio"]
  },
  "caption": "2-4 short Instagram lines, 1-3 emojis ok, no links, no hashtags",
  "hashtags": ["#8 to 12 relevant hashtags"]
}"""


def research(cfg: dict, used: list[str]) -> list[dict]:
    n = cfg["candidates_per_run"]
    prompt = f"""You are the research and copywriting engine for an Instagram Reels page that recommends
{cfg['niche']} products to shoppers in {cfg['market']}. Today is {date.today():%d %B %Y}.

TASK
1. Use web search to find {n} {cfg['niche']} products that are in high demand right now in {cfg['market']}
   (bestseller lists, current sale-event rankings, Google Trends, recent "most bought" articles, seasonal needs).
2. Only choose products from these brands (they run affiliate programmes): {', '.join(cfg['brands'])}.
3. Do NOT choose any of these already-covered products: {'; '.join(used) or 'none yet'}.
4. Prefer variety (different brands and categories).
5. For each product, open its page on the BRAND'S OWN official website (not Amazon/Nykaa/Flipkart)
   and take the facts and price only from that page.
6. Write a 20-25 second Reel script for each: hook, 3 benefit points, call to action.
   Each voiceover line is ONE sentence of at most 18 words.

{RULES}

OUTPUT: only a JSON array of {n} objects, no other text. Each object:
{SCHEMA}"""
    items = llm.extract_json(llm.ask(prompt, tools=["WebSearch", "WebFetch"], max_turns=40))
    if isinstance(items, dict):
        items = [items]
    return items


def rewrite(item: dict, problems: list[str]) -> dict:
    import json

    problem_list = "\n".join("- " + p for p in problems)
    prompt = f"""This Instagram Reel script for an Indian beauty affiliate page breaks our rules.
Problems found:
{problem_list}

{RULES}

Rewrite ONLY the "script", "caption" and "hashtags" fields to fix every problem while keeping the same
facts and structure (3 points, 5 voiceover lines). Return the full corrected JSON object only.

{json.dumps(item, ensure_ascii=False, indent=2)}"""
    return llm.extract_json(llm.ask(prompt, max_turns=3))


def find_drafts(cfg: dict, used: list[str], log=print) -> list[dict]:
    """Research products, then keep only those that pass the compliance checks (one rewrite allowed)."""
    good = []
    for item in research(cfg, used):
        name = f"{item.get('brand')} - {item.get('product_name')}"
        if item.get("brand") not in cfg["brands"]:
            log(f"skip {name}: brand not in your list")
            continue
        problems = compliance.structure_problems(item) + compliance.violations(item, cfg)
        if problems:
            log(f"rewriting {name}: {problems}")
            try:
                item = rewrite(item, problems)
            except llm.ClaudeError as e:
                log(f"skip {name}: rewrite failed ({e})")
                continue
            problems = compliance.structure_problems(item) + compliance.violations(item, cfg)
        if problems:
            log(f"skip {name}: still non-compliant {problems}")
            continue
        good.append(item)
        if len(good) >= cfg["drafts_per_run"]:
            break
    return good
