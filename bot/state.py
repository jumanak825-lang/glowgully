"""Tiny JSON store for drafts and posts (committed back to the repo by the workflows)."""
import json
from datetime import datetime, timezone

from .config import STATE_FILE


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"next_number": 1, "drafts": {}}


def save(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def used_products(state: dict) -> list[str]:
    """Products already drafted (except expired ones) so the agent doesn't repeat them."""
    return [
        f'{d["product"]["brand"]} - {d["product"]["product_name"]}'
        for d in state["drafts"].values()
        if d["status"] != "expired"
    ]
