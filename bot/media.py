"""Fetches the official product image from the brand's own product page."""
import io
import re
from html import unescape
from urllib.parse import urljoin

import requests
from PIL import Image

UA = {"User-Agent": "Mozilla/5.0 (compatible; BeautyFindsBot/1.0; product preview)"}


def _shopify_image(url: str) -> str | None:
    """Most Indian D2C beauty brands run on Shopify, which offers /products/<handle>.json."""
    m = re.search(r"(https?://[^/]+/(?:[^/]+/)?products/[^/?#]+)", url)
    if not m:
        return None
    try:
        r = requests.get(m.group(1) + ".json", headers=UA, timeout=20)
        if r.ok:
            imgs = r.json().get("product", {}).get("images", [])
            if imgs:
                return imgs[0]["src"]
    except (requests.RequestException, ValueError):
        pass
    return None


def _og_image(url: str) -> str | None:
    r = requests.get(url, headers=UA, timeout=20)
    r.raise_for_status()
    for pat in (
        r'<meta[^>]+property=["\']og:image(?::secure_url)?["\'][^>]+content=["\']([^"\']+)',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image',
    ):
        m = re.search(pat, r.text, re.I)
        if m:
            return urljoin(url, unescape(m.group(1)))
    return None


def product_image(url: str) -> tuple[Image.Image | None, str | None]:
    """Returns (image, image_url); (None, None) if nothing usable - the video then uses a text card."""
    for finder in (_shopify_image, _og_image):
        try:
            img_url = finder(url)
            if not img_url:
                continue
            if img_url.startswith("//"):
                img_url = "https:" + img_url
            r = requests.get(img_url, headers=UA, timeout=30)
            r.raise_for_status()
            img = Image.open(io.BytesIO(r.content))
            img.load()
            if min(img.size) >= 300:
                return img.convert("RGBA"), img_url
        except Exception:  # any network/parse problem -> try next method
            continue
    return None, None
