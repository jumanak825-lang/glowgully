"""Turns a script + product image into a 9:16 Reel (1080x1920, H.264/AAC) with Pillow + ffmpeg.

CPU-only and light: each scene is one designed still frame with a slow zoom, cut to its voiceover.
"""
import random
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

from . import theme, tts
from .config import MUSIC, ffmpeg_exe

W, H, FPS = 1080, 1920, 30


def scene_image(product_img, text, kind, idx, total, brand, price, disclosure) -> Image.Image:
    """One reel frame in the Night rose look. idx = scene position (0 = hook, 1-3 = points, last = cta).
    Everything sits inside the Reels safe zone (Instagram's UI covers the top and bottom)."""
    img = theme.background(W, H)
    theme.card(img, product_img, brand, (170, 400, 910, 1060), radius=12)
    draw = ImageDraw.Draw(img)

    # Legal disclosure - visible for the whole reel (ASCI / CCPA)
    theme.pill(img, disclosure, 300, theme.sans(32), rose=False)

    if kind == "point":
        theme.pill(img, str(idx), 1150, theme.sans(40, bold=True), pad_x=24, pad_y=8)
        font, lines = theme.fit(draw, text, 860, 250, 76, 48, face=theme.sans)
        theme.text_lines(img, lines, font, 1215, color=theme.BLUSH)
    elif kind == "hook":
        font, lines = theme.fit(draw, text, 860, 330, 100, 58)
        theme.text_lines(img, lines, font, 1120)
    else:  # cta
        font, lines = theme.fit(draw, text, 860, 200, 86, 54)
        end = theme.text_lines(img, lines, font, 1115)
        theme.pill(img, "Link in bio", end + 75, theme.sans(48, bold=True), pad_x=46, pad_y=16)

    theme.footer(img, 1490, brand, price, 36)
    theme.dots(img, 1575, total, idx)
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
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        clips, total = [], 0.0
        for i, ((kind, text), vo) in enumerate(zip(scenes, s["voiceover"])):
            png, mp3, mp4 = td / f"s{i}.png", td / f"s{i}.mp3", td / f"s{i}.mp4"
            scene_image(product_img, text, kind, i, len(scenes), item["brand"], item.get("price_inr"),
                        cfg["disclosure_video"]).save(png)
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
