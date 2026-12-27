"""Builds your affiliate link from a product URL using the templates in config.yaml."""
import os
import re
from urllib.parse import quote, urlparse


def build(product_url: str, cfg: dict) -> str | None:
    rules = cfg.get("affiliate_links") or {}
    host = urlparse(product_url).netloc.lower()
    template = next((t for dom, t in rules.items() if dom != "default" and dom in host), None)
    template = template or rules.get("default")
    if not template:
        return None  # you'll paste the link in your approval reply
    link = template.replace("{url_enc}", quote(product_url, safe="")).replace("{url}", product_url)

    def env(m):
        val = os.environ.get(m.group(1), "")
        if not val:
            raise RuntimeError(f"affiliate template needs secret {m.group(1)}")
        return val

    return re.sub(r"\{([A-Z0-9_]+)\}", env, link)
