"""Carousel slides (1080x1350, 4:5 - the tallest size Instagram feed shows) in the Bordeaux & blush look.
Same script as the reel: hook, 3 points, call to action."""
from pathlib import Path

from PIL import ImageDraw

from . import theme

W, H = 1080, 1350


def make_slides(item: dict, product_img, out_dir: Path, cfg: dict, seed: str = "") -> list[Path]:
    s = item["script"]
    slides = [("hook", s["hook"])] + [("point", p) for p in s["points"]] + [("cta", s["cta"])]
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, (kind, text) in enumerate(slides):
        img = theme.background(W, H)
        draw = ImageDraw.Draw(img)
        if kind == "hook":
            theme.card(img, product_img, item["brand"], (170, 160, 910, 820), radius=10)
            font, lines = theme.fit(draw, text, 920, 250, 96, 52)
            theme.text_lines(img, lines, font, 880)
            sw = theme.sans(32)
            draw.text((W - 80 - draw.textlength("Swipe  >", font=sw), 1165), "Swipe  >", font=sw, fill=theme.ROSE_BOT)
        elif kind == "point":
            theme.card(img, product_img, item["brand"], (230, 160, 850, 760), radius=10)
            theme.pill(img, str(i), 850, theme.sans(38, bold=True), pad_x=22, pad_y=8)
            font, lines = theme.fit(draw, text, 920, 250, 78, 46, face=theme.sans)
            theme.text_lines(img, lines, font, 915, color=theme.BLUSH)
        else:
            theme.card(img, product_img, item["brand"], (230, 160, 850, 760), radius=10)
            font, lines = theme.fit(draw, text, 920, 200, 86, 50)
            end = theme.text_lines(img, lines, font, 835)
            theme.pill(img, "Link in bio", end + 75, theme.sans(48, bold=True), pad_x=46, pad_y=16)
        # Disclosure ON the image itself, every slide (ASCI)
        theme.pill(img, cfg["disclosure_slide"], 78, theme.sans(28), rose=False, pad_x=28, pad_y=10)
        theme.footer(img, 1225, item["brand"], item.get("price_inr"), 32)
        theme.dots(img, 1295, len(slides), i, gap=28)
        path = out_dir / f"{i + 1}.jpg"
        img.save(path, "JPEG", quality=90, optimize=True)  # Instagram API requires JPEG
        paths.append(path)
    return paths
