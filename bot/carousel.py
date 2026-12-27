"""Carousel slides (1080x1350, 4:5 - the tallest size Instagram feed shows). Same script as the reel."""
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from .render import INK, PALETTES, _centered, _fit, _font, _pill

W, H = 1080, 1350


def _bg(top, bottom) -> Image.Image:
    mask = Image.linear_gradient("L").resize((W, H))
    return Image.composite(Image.new("RGB", (W, H), bottom), Image.new("RGB", (W, H), top), mask)


def _card(base, product, brand, accent, box) -> None:
    x0, y0, x1, y1 = box
    shadow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(shadow).rounded_rectangle((x0 + 8, y0 + 18, x1 + 8, y1 + 18), 48, fill=80)
    base.paste(Image.new("RGB", (W, H), (120, 80, 100)), (0, 0), shadow.filter(ImageFilter.GaussianBlur(24)))
    draw = ImageDraw.Draw(base)
    draw.rounded_rectangle(box, 48, fill=(255, 255, 255))
    if product is not None:
        img = product.copy()
        img.thumbnail((x1 - x0 - 70, y1 - y0 - 70), Image.LANCZOS)
        base.paste(img, (x0 + (x1 - x0 - img.width) // 2, y0 + (y1 - y0 - img.height) // 2), img)
    else:
        font, lines = _fit(draw, brand, x1 - x0 - 100, (y1 - y0) - 100, 120, 50)
        _centered(draw, lines, font, (y0 + y1) / 2 - len(lines) * font.size * 0.61, accent)


def _footer(draw, brand, price, idx, total, accent) -> None:
    footer = brand + (f"   |   Rs. {price:,}" if isinstance(price, (int, float)) and price else "")
    f = _font(32, False)
    draw.text(((W - draw.textlength(footer, font=f)) / 2, 1235), footer, font=f, fill=(70, 60, 75))
    for i in range(total):
        cx = W / 2 + (i - (total - 1) / 2) * 28
        r = 7 if i == idx else 5
        draw.ellipse((cx - r, 1300 - r, cx + r, 1300 + r), fill=accent if i == idx else (255, 255, 255))


def make_slides(item: dict, product_img, out_dir: Path, cfg: dict, seed: str = "") -> list[Path]:
    s = item["script"]
    top, bottom, accent = random.Random(seed or item["product_name"]).choice(PALETTES)
    slides = [("hook", s["hook"])] + [("point", p) for p in s["points"]] + [("cta", s["cta"])]
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, (kind, text) in enumerate(slides):
        img = _bg(top, bottom)
        draw = ImageDraw.Draw(img)
        if kind == "hook":
            _card(img, product_img, item["brand"], accent, (150, 150, 930, 830))
            draw = ImageDraw.Draw(img)
            font, lines = _fit(draw, text, 900, 250, 92, 50)
            _centered(draw, lines, font, 880, INK)
            sw = _font(34)
            draw.text((W - 80 - draw.textlength("Swipe  >", font=sw), 1160), "Swipe  >", font=sw, fill=accent)
        elif kind == "point":
            _card(img, product_img, item["brand"], accent, (200, 150, 880, 790))
            draw = ImageDraw.Draw(img)
            _pill(draw, str(i), 870, _font(40), accent, (255, 255, 255), pad_x=26, pad_y=10)
            font, lines = _fit(draw, text, 900, 250, 84, 46)
            _centered(draw, lines, font, 935, INK)
        else:
            _card(img, product_img, item["brand"], accent, (200, 150, 880, 790))
            draw = ImageDraw.Draw(img)
            font, lines = _fit(draw, text, 900, 200, 84, 48)
            end = _centered(draw, lines, font, 850, INK)
            _pill(draw, "Link in bio", end + 60, _font(52), accent, (255, 255, 255), pad_x=48, pad_y=20)
        # Disclosure ON the image itself, every slide (ASCI)
        _pill(draw, cfg["disclosure_slide"], 75, _font(30, False), (30, 28, 36), (255, 255, 255))
        _footer(draw, item["brand"], item.get("price_inr"), i, len(slides), accent)
        path = out_dir / f"{i + 1}.jpg"
        img.save(path, "JPEG", quality=88, optimize=True)  # Instagram API requires JPEG
        paths.append(path)
    return paths
