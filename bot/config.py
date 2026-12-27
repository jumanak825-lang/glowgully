"""Settings, paths and secrets."""
import os
import shutil
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
STATE_FILE = ROOT / "state" / "drafts.json"
DOCS = ROOT / "docs"
FONTS = ROOT / "assets" / "fonts"
MUSIC = ROOT / "assets" / "music"


def _load_dotenv() -> None:
    """Local runs read secrets from .env; GitHub Actions passes them as env vars."""
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()


def load() -> dict:
    with open(ROOT / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def secret(name: str, required: bool = True) -> str:
    val = os.environ.get(name, "").strip()
    if required and not val:
        raise RuntimeError(f"Missing secret {name} (set it in GitHub secrets or .env)")
    return val


def ffmpeg_exe() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg  # bundled binary for local Windows runs

    return imageio_ffmpeg.get_ffmpeg_exe()
