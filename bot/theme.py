"""Glow Gully 'Night rose' look, shared by reels and carousels:
deep wine background with a rose glow, rose-gold Marcellus lettering, glowing product card."""
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .config import FONTS

WINE = (28, 10, 20)
GLOW = (92, 26, 59)
PANEL = (42, 18, 32)
LINE = (77, 35, 56)
ROSE_TOP = (255, 217, 201)
ROSE_BOT = (227, 154, 152)
BLUSH = (248, 230, 234)
MUTED = (201, 163, 174)
DARK = (42, 15, 28)


def serif(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / "Marcellus-Regular.ttf"), size)


def sans(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / ("Poppins-Bold.ttf" if bold else "Poppins-SemiBold.ttf")), size)


def wrap(draw, text: str, font, max_w: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit(draw, text, max_w, max_h, start, minimum, face=serif, spacing=1.18):
    size = start
    while size > minimum:
        font = face(size)
        lines = wrap(draw, text, font, max_w)
        if len(lines) * size * spacing <= max_h and all(draw.textlength(l, font=font) <= max_w for l in lines):
            return font, lines
        size -= 4
    font = face(minimum)
    return font, wrap(draw, text, font, max_w)


def _vgrad(w: int, h: int, top=ROSE_TOP, bottom=ROSE_BOT) -> Image.Image:
    mask = Image.linear_gradient("L").resize((w, h))
    return Image.composite(Image.new("RGB", (w, h), bottom), Image.new("RGB", (w, h), top), mask)


def background(w: int, h: int) -> Image.Image:
    img = Image.new("RGB", (w, h), WINE)
    glow = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(glow)
    d.ellipse((-w * 0.35, -h * 0.28, w * 1.35, h * 0.42), fill=255)
    d.ellipse((w * 0.25, h * 0.86, w * 1.3, h * 1.25), fill=110)
    img.paste(Image.new("RGB", (w, h), GLOW), (0, 0), glow.filter(ImageFilter.GaussianBlur(w // 6)))
    return img


def text_lines(img, lines, font, top, gradient=True, color=BLUSH, spacing=1.18) -> float:
    """Centred lines; rose-gold gradient by default. Returns the y below the last line."""
    w = img.width
    draw = ImageDraw.Draw(img)
    y = top
    for line in lines:
        x = (w - draw.textlength(line, font=font)) / 2
        if gradient:
            mask = Image.new("L", img.size, 0)
            ImageDraw.Draw(mask).text((x, y), line, font=font, fill=255)
            grad = _vgrad(w, int(font.size * 1.3))
            canvas = Image.new("RGB", img.size, ROSE_BOT)
            canvas.paste(grad, (0, int(y)))
            img.paste(canvas, (0, 0), mask)
        else:
            draw.text((x, y), line, font=font, fill=color)
        y += font.size * spacing
    return y


def pill(img, text, cy, font, rose=True, pad_x=34, pad_y=14) -> None:
    """rose=True: rose-gold pill with dark text. rose=False: dark panel with rose outline."""
    draw = ImageDraw.Draw(img)
    tw = draw.textlength(text, font=font)
    x0, x1 = (img.width - tw) / 2 - pad_x, (img.width + tw) / 2 + pad_x
    y0, y1 = cy - font.size / 2 - pad_y, cy + font.size / 2 + pad_y + 6
    r = (y1 - y0) / 2
    if rose:
        mask = Image.new("L", img.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((x0, y0, x1, y1), r, fill=255)
        canvas = Image.new("RGB", img.size, ROSE_BOT)
        canvas.paste(_vgrad(int(x1 - x0) + 2, int(y1 - y0) + 2), (int(x0), int(y0)))
        img.paste(canvas, (0, 0), mask)
        fg = DARK
    else:
        draw.rounded_rectangle((x0, y0, x1, y1), r, fill=PANEL, outline=ROSE_BOT, width=3)
        fg = BLUSH
    ImageDraw.Draw(img).text(((img.width - tw) / 2, y0 + pad_y - 2), text, font=font, fill=fg)


def card(img, product, brand, box, radius=56) -> None:
    """Product on a card whose colour matches the photo's edge, with a rose-gold rim and glow."""
    x0, y0, x1, y1 = box
    glow = Image.new("L", img.size, 0)
    ImageDraw.Draw(glow).rounded_rectangle((x0 - 10, y0 - 10, x1 + 10, y1 + 10), radius + 10, fill=150)
    img.paste(Image.new("RGB", img.size, ROSE_BOT), (0, 0), glow.filter(ImageFilter.GaussianBlur(38)))
    rim = Image.new("L", img.size, 0)
    ImageDraw.Draw(rim).rounded_rectangle((x0 - 6, y0 - 6, x1 + 6, y1 + 6), radius + 6, fill=255)
    canvas = Image.new("RGB", img.size, ROSE_BOT)
    canvas.paste(_vgrad(x1 - x0 + 14, y1 - y0 + 14), (x0 - 7, y0 - 7))
    img.paste(canvas, (0, 0), rim)
    fill = (255, 255, 255)
    if product is not None:
        px = product.getpixel((3, 3))
        if len(px) < 4 or px[3] > 200:
            fill = tuple(px[:3])
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(box, radius, fill=fill)
    if product is not None:
        p = product.copy()
        p.thumbnail((x1 - x0 - 60, y1 - y0 - 60), Image.LANCZOS)
        img.paste(p, (x0 + (x1 - x0 - p.width) // 2, y0 + (y1 - y0 - p.height) // 2), p)
    else:
        draw.rounded_rectangle(box, radius, fill=PANEL)
        font, lines = fit(draw, brand, x1 - x0 - 100, (y1 - y0) - 100, 130, 50)
        text_lines(img, lines, font, (y0 + y1) / 2 - len(lines) * font.size * 0.6)


def footer(img, y, brand, price, size) -> None:
    draw = ImageDraw.Draw(img)
    text = brand + (f"   |   Rs. {price:,}" if isinstance(price, (int, float)) and price else "")
    f = sans(size)
    draw.text(((img.width - draw.textlength(text, font=f)) / 2, y), text, font=f, fill=MUTED)


def dots(img, y, total, idx, gap=30) -> None:
    draw = ImageDraw.Draw(img)
    for i in range(total):
        cx = img.width / 2 + (i - (total - 1) / 2) * gap
        r = 8 if i == idx else 5
        draw.ellipse((cx - r, y - r, cx + r, y + r), fill=ROSE_BOT if i == idx else LINE)
