"""Checks every script/caption against banned claims (Indian cosmetics ad rules) before rendering."""
import re


def script_texts(item: dict) -> list[str]:
    s = item.get("script", {})
    return [
        s.get("hook", ""),
        *s.get("points", []),
        s.get("cta", ""),
        *s.get("voiceover", []),
        item.get("caption", ""),
        " ".join(item.get("hashtags", [])),
    ]


def violations(item: dict, cfg: dict) -> list[str]:
    found = []
    for text in script_texts(item):
        for pattern in cfg["banned_claims"]:
            m = re.search(pattern, text, re.I)
            if m:
                found.append(f'"{m.group(0)}" in: {text}')
    return found


def structure_problems(item: dict) -> list[str]:
    s = item.get("script") or {}
    probs = []
    if not item.get("product_url", "").startswith("http"):
        probs.append("missing product_url")
    if len(s.get("points", [])) != 3:
        probs.append("need exactly 3 points")
    if len(s.get("voiceover", [])) != 5:
        probs.append("need exactly 5 voiceover lines")
    if not s.get("hook") or not s.get("cta"):
        probs.append("missing hook or cta")
    return probs
