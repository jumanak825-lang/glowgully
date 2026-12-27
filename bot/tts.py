"""Free English voiceover with Microsoft neural voices (edge-tts). No GPU needed."""
import asyncio
import re
import subprocess
from pathlib import Path

import edge_tts

from .config import ffmpeg_exe


async def _save(text: str, voice: str, rate: str, path: Path) -> None:
    await edge_tts.Communicate(text, voice, rate=rate).save(str(path))


def speak(text: str, path: Path, voice: str, rate: str, retries: int = 3) -> None:
    for attempt in range(retries):
        try:
            asyncio.run(_save(text, voice, rate, path))
            if path.exists() and path.stat().st_size > 1000:
                return
        except Exception:
            if attempt == retries - 1:
                raise


def duration(path: Path) -> float:
    """Media duration in seconds (parsed from ffmpeg, so no ffprobe needed)."""
    out = subprocess.run([ffmpeg_exe(), "-i", str(path)], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", out)
    if not m:
        raise RuntimeError(f"could not read duration of {path}")
    h, mnt, s = m.groups()
    return int(h) * 3600 + int(mnt) * 60 + float(s)
