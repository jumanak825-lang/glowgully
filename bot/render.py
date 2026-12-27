"""Turns a script + product image into a 9:16 Reel (1080x1920, H.264/AAC) with Pillow + ffmpeg.

CPU-only and light: each scene is one designed still frame with a slow zoom, cut to its voiceover.
"""
import random
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import tts
from .config import FONTS, MUSIC, ffmpeg_exe

W, H, FPS = 1080, 1920, 30
INK = (33, 30, 41)
PALETTES = [  # (top, bottom, accent)
    ((255, 229, 236), (255, 194, 209), (214, 51, 108)),
    ((241, 228, 255), (215, 196, 242), (111, 66, 193)),
    ((227, 246, 245), (186, 232, 232), (17, 122, 139)),
    ((255, 241, 224), (255, 214, 165), (200, 90, 20)),
    ((236, 243, 255), (199, 218, 255), (40, 90, 200)),
]


def _font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / ("Poppins-Bold.ttf" if bold else "Poppins-SemiBold.ttf")), size)


def _wrap(draw, text: str, font, max_w: int) -> list[str]:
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


def _fit(draw, text, max_w, max_h, start, minimum, bold=True):
    size = start
    while size > minimum:
        font = _font(size, bold)
        lines = _wrap(draw, text, font, max_w)
        if len(lines) * size * 1.22 <= max_h and all(draw.textlength(l, font=font) <= max_w for l in lines):
            return font, lines
        size -= 4
    font = _font(minimum, bold)
    return font, _wrap(draw, text, font, max_w)


def _centered(draw, lines, font, top, fill, spacing=1.22):
    y = top
    for line in lines:
        w = draw.textlength(line, font=font)
        draw.text(((W - w) / 2, y), line, font=font, fill=fill)
        y += font.size * spacing
    return y


def _pill(draw, text, cy, font, bg, fg, pad_x=34, pad_y=16):
    w = draw.textlength(text, font=font)
    box = ((W - w) / 2 - pad_x, cy - font.size / 2 - pad_y, (W + w) / 2 + pad_x, cy + font.size / 2 + pad_y + 6)
    draw.rounded_rectangle(box, radius=(box[3] - box[1]) / 2, fill=bg)
    draw.text(((W - w) / 2, box[1] + pad_y - 2), text, font=font, fill=fg)


def _background(top, bottom) -> Image.Image:
    mask = Image.linear_gradient("L").resize((W, H))
    return Image.composite(Image.new("RGB", (W, H), bottom), Image.new("RGB", (W, H), top), mask)


def _card(base: Image.Image, product: Image.Image | None, brand: str, accent) -> None:
    x0, y0, x1, y1 = 160, 390, 920, 1070  # inside the Reels safe zone
    shadow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(shadow).rounded_rectangle((x0 + 10, y0 + 24, x1 + 10, y1 + 24), 56, fill=90)
    base.paste(Image.new("RGB", (W, H), (120, 80, 100)), (0, 0), shadow.filter(ImageFilter.GaussianBlur(28)))
    draw = ImageDraw.Draw(base)
    draw.rounded_rectangle((x0, y0, x1, y1), 56, fill=(255, 255, 255))
    if product is not None:
        img = product.copy()
        img.thumbnail((x1 - x0 - 90, y1 - y0 - 90), Image.LANCZOS)
        px = x0 + (x1 - x0 - img.width) // 2
        py = y0 + (y1 - y0 - img.height) // 2
        base.paste(img, (px, py), img)
    else:  # no image available: brand name card
        font, lines = _fit(draw, brand, x1 - x0 - 120, 420, 130, 60)
        block = len(lines) * font.size * 1.22
        _centered(draw, lines, font, (y0 + y1) / 2 - block / 2, accent)


def scene_image(product_img, text, kind, idx, total, brand, price, disclosure, palette) -> Image.Image:
    """idx = scene position (0 = hook, 1-3 = points, last = cta)."""
    top, bottom, accent = palette
    img = _background(top, bottom)
    _card(img, product_img, brand, accent)
    draw = ImageDraw.Draw(img)

    # Legal disclosure - visible for the whole reel (ASCI / CCPA)
    _pill(draw, disclosure, 300, _font(32, False), (30, 28, 36), (255, 255, 255))

    # Main on-screen text
    if kind == "point":
        _pill(draw, f"{idx}", 1140, _font(40), accent, (255, 255, 255), pad_x=26, pad_y=10)
        font, lines = _fit(draw, text, 840, 260, 80, 48)
        _centered(draw, lines, font, 1200, INK)
    elif kind == "hook":
        font, lines = _fit(draw, text, 840, 330, 96, 56)
        _centered(draw, lines, font, 1120, INK)
    else:  # cta
        font, lines = _fit(draw, text, 840, 200, 84, 52)
        end = _centered(draw, lines, font, 1110, INK)
        _pill(draw, "Link in bio", end + 50, _font(50), accent, (255, 255, 255), pad_x=46, pad_y=18)

    # Brand + price footer
    footer = brand + (f"   |   Rs. {price:,}" if isinstance(price, (int, float)) and price else "")
    f = _font(36, False)
    draw.text(((W - draw.textlength(footer, font=f)) / 2, 1490), footer, font=f, fill=(70, 60, 75))

    # Progress dots (above Instagram's caption overlay)
    for i in range(total):
        cx = W / 2 + (i - (total - 1) / 2) * 30
        active = i == idx
        r = 8 if active else 5
        draw.ellipse((cx - r, 1575 - r, cx + r, 1575 + r), fill=accent if active else (255, 255, 255))
    return img


def _run(args: list[str]) -> None:
    proc = subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", *args], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {proc.stderr[-1500:]}")


def _scene_clip(png: Path, audio: Path, dur: float, out: Path) -> None:
    frames = int(dur * FPS)
    zoom = (
        f"scale={W * 2}:{H * 2},"
        f"zoompan=z='1+0.045*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        f":d={frames}:s={W}x{H}:fps={FPS},format=yuv420p"
    )
    _run([
        "-i", str(png), "-i", str(audio),
        "-filter_complex", f"[0:v]{zoom}[v];[1:a]adelay=150|150,apad,aresample=48000[a]",
        "-map", "[v]", "-map", "[a]", "-t", f"{dur:.3f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-ar", "48000",
        str(out),
    ])


def make_reel(item: dict, product_img, out_path: Path, cfg: dict, seed: str = "") -> float:
    """Renders the reel; returns its duration in seconds."""
    s = item["script"]
    scenes = [("hook", s["hook"])] + [("point", p) for p in s["points"]] + [("cta", s["cta"])]
    palette = random.Random(seed or item["product_name"]).choice(PALETTES)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        clips, total = [], 0.0
        for i, ((kind, text), vo) in enumerate(zip(scenes, s["voiceover"])):
            png, mp3, mp4 = td / f"s{i}.png", td / f"s{i}.mp3", td / f"s{i}.mp4"
            scene_image(product_img, text, kind, i, len(scenes), item["brand"], item.get("price_inr"),
                        cfg["disclosure_video"], palette).save(png)
            tts.speak(vo, mp3, cfg["tts_voice"], cfg["tts_rate"])
            dur = max(2.0, tts.duration(mp3) + 0.55)
            _scene_clip(png, mp3, dur, mp4)
            clips.append(mp4)
            total += dur
        listing = td / "list.txt"
        listing.write_text("".join(f"file '{c.as_posix()}'\n" for c in clips), encoding="utf-8")
        joined = td / "joined.mp4"
        _run(["-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", "-movflags", "+faststart", str(joined)])

        tracks = sorted(MUSIC.glob("*.mp3"))
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if tracks:  # optional royalty-free background music you drop into assets/music
            music = random.Random(seed).choice(tracks)
            _run([
                "-i", str(joined), "-stream_loop", "-1", "-i", str(music),
                "-filter_complex",
                f"[1:a]volume=0.12,afade=t=out:st={max(0, total - 1.2):.2f}:d=1.2[m];"
                "[0:a][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                "-ar", "48000", "-t", f"{total:.3f}", "-movflags", "+faststart", str(out_path),
            ])
        else:
            joined.replace(out_path)
    return total
