"""Builds the final Instagram caption. Disclosure goes FIRST so it shows without tapping 'more' (ASCI)."""


def build(draft: dict, fmt: str, number, cfg: dict) -> str:
    item = draft["product"]
    tags = " ".join(item.get("hashtags", [])[:12])
    first = "#ad | Affiliate link" + (" | AI voiceover" if fmt == "reel" else "")
    disclosure = cfg["disclosure_caption"] + (" " + cfg["ai_note_reel"] if fmt == "reel" else "")
    return (
        f"{first}\n\n"
        f"{item['caption'].strip()}\n\n"
        f"\U0001F6CD\ufe0f Shop it: link in bio -> item #{number}\n\n"
        f"{disclosure}\n\n"
        f"{tags}"
    )


def planned_format(state: dict, cfg: dict) -> str:
    """Format used when you just reply YES."""
    mode = cfg.get("default_format", "alternate")
    if mode in ("reel", "carousel"):
        return mode
    posted = sorted((d for d in state["drafts"].values() if d["status"] == "posted"),
                    key=lambda d: d.get("number", 0))
    return "carousel" if posted and posted[-1].get("format", "reel") == "reel" else "reel"
