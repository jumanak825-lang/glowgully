"""Runs every 30 min: reads your email replies, posts approved reels/carousels, updates the link page."""
import os
import subprocess
import tempfile
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import captions, config, emailer, hosting, instagram, linkpage
from . import state as st

MAX_ATTEMPTS = 3


def _files_dir(draft: dict, tmp: Path) -> Path:
    """Folder holding this draft's video + slides: local out/, or the GitHub artifact of the run that made it."""
    if (config.OUT / draft["video_file"]).exists():
        return config.OUT
    if not draft.get("run_id"):
        raise FileNotFoundError(f"files for draft {draft['id']} not found")
    subprocess.run(["gh", "run", "download", draft["run_id"], "-n", f"drafts-{draft['run_id']}", "-D", str(tmp)],
                   check=True, env={**os.environ})
    return tmp


def _publish(d: dict, caption: str, cfg: dict) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        base = _files_dir(d, Path(tmp))
        if d["format"] == "carousel":
            urls = hosting.host_slides(d["id"], [base / s for s in d["slides"]])
            try:
                return instagram.publish_carousel(urls, caption, cfg)
            finally:
                hosting.cleanup(d["id"])
        return instagram.publish_reel(base / d["video_file"], caption, cfg)


def main() -> None:
    cfg, state = config.load(), st.load()
    drafts = state["drafts"]

    # 1. expire drafts you didn't answer
    cutoff = datetime.now(timezone.utc) - timedelta(hours=cfg["approval_expiry_hours"])
    for d in drafts.values():
        if d["status"] == "pending" and datetime.fromisoformat(d["created"]) < cutoff:
            d["status"] = "expired"

    # 2. read your replies
    for r in emailer.fetch_decisions():
        d = drafts.get(r["id"])
        if not d or d["status"] != "pending":
            continue
        if r["decision"] == "no":
            d["status"] = "rejected"
            print(f"{d['id']} rejected")
            continue
        if r["link"]:
            d["affiliate_link"] = r["link"]
        if not d.get("affiliate_link"):
            emailer.send(f"Re: [Approve #{d['id']}] link needed",
                         "You approved this post but it has no affiliate link yet.\n"
                         "Reply to the ORIGINAL draft email with e.g.:  YES https://your-affiliate-link")
            continue
        d["format"] = r["format"] or captions.planned_format(state, cfg)
        d["status"] = "approved"
        d["approved"] = st.now_iso()
        print(f"{d['id']} approved as {d['format']}")
    st.save(state)

    # 3. publish approved posts
    for d in sorted(drafts.values(), key=lambda x: x["created"]):
        if d["status"] != "approved":
            continue
        d["attempts"] = d.get("attempts", 0) + 1
        number = state["next_number"]
        try:
            result = _publish(d, captions.build(d, d["format"], number, cfg), cfg)
            d.update(status="posted", number=number, posted=st.now_iso(), **result)
            state["next_number"] = number + 1
            st.save(state)
            linkpage.build(state, cfg)
            print(f"{d['id']} posted as #{number} ({d['format']}): {result.get('permalink')}")
            emailer.send(f"Posted #{number}: {d['product']['product_name']}",
                         f"Live on Instagram ({d['format']}): {result.get('permalink')}\n"
                         f"Affiliate link: {d['affiliate_link']}")
        except Exception as e:
            traceback.print_exc()
            if d["attempts"] >= MAX_ATTEMPTS:
                d["status"] = "failed"
                emailer.send(f"[Glow Gully] Posting failed: {d['product']['product_name']}",
                             f"Gave up after {MAX_ATTEMPTS} attempts.\n\nError:\n{e}")
        st.save(state)

    linkpage.build(state, cfg)
    st.save(state)


if __name__ == "__main__":
    main()
