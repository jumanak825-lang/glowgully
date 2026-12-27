"""Gives carousel slides public URLs: pushes them to media/<id>/ in your public repo (raw.githubusercontent.com).
Instagram copies the images when publishing, so they're deleted again afterwards."""
import os
import shutil
import subprocess
import time
from pathlib import Path

import requests

from .config import ROOT


def _git(*args) -> None:
    subprocess.run(["git", "-c", "user.name=insta-bot", "-c", "user.email=insta-bot@users.noreply.github.com",
                    *args], cwd=ROOT, check=True)


def host_slides(draft_id: str, slides: list[Path]) -> list[str]:
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo:
        raise RuntimeError("carousel posting needs to run on GitHub Actions (public image hosting)")
    branch = os.environ.get("GITHUB_REF_NAME", "main")
    dest = ROOT / "media" / draft_id
    dest.mkdir(parents=True, exist_ok=True)
    for p in slides:
        shutil.copy(p, dest / p.name)
    _git("add", str(dest))
    _git("commit", "-q", "-m", f"Host carousel {draft_id}")
    _git("pull", "-q", "--rebase", "--autostash")
    _git("push", "-q")
    urls = [f"https://raw.githubusercontent.com/{repo}/{branch}/media/{draft_id}/{p.name}" for p in slides]
    for url in urls:  # wait until every image is publicly reachable
        for _ in range(30):
            r = requests.head(url, timeout=20)
            if r.ok and r.headers.get("content-type", "").startswith("image/"):
                break
            time.sleep(5)
        else:
            raise RuntimeError(f"image never became public: {url}")
    return urls


def cleanup(draft_id: str) -> None:
    shutil.rmtree(ROOT / "media" / draft_id, ignore_errors=True)
