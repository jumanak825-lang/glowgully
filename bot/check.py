"""Runs every 30 min: reads your email replies, posts approved reels, updates the link page."""
import os
import subprocess
import tempfile
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import config, emailer, instagram, linkpage
from . import state as st

MAX_ATTEMPTS = 3


def _video_for(draft: dict, tmp: Path) -> Path:
    local = config.OUT / draft["video_file"]
    if local.exists():
        return local
    if not draft.get("run_id"):
        raise FileNotFoundError(f"video {draft['video_file']} not found locally")
    # On GitHub Actions the video is stored as an artifact of the run that created it
    subprocess.run(
        ["gh", "run", "download", draft["run_id"], "-n", f"drafts-{draft['run_id']}", "-D", str(tmp)],
        check=True, env={**os.environ},
    )
    return tmp / draft["video_file"]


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
                         "You approved this reel but it has no affiliate link yet.\n"
                         "Reply to the ORIGINAL draft email with:  YES https://your-affiliate-link")
            continue
        d["status"] = "approved"
        d["approved"] = st.now_iso()
        print(f"{d['id']} approved")
    st.save(state)

    # 3. publish approved reels
    for d in sorted(drafts.values(), key=lambda x: x["created"]):
        if d["status"] != "approved":
            continue
        d["attempts"] = d.get("attempts", 0) + 1
        number = state["next_number"]
        caption = d["caption"].replace("{NUMBER}", str(number))
        try:
            with tempfile.TemporaryDirectory() as tmp:
                result = instagram.publish_reel(_video_for(d, Path(tmp)), caption, cfg)
            d.update(status="posted", number=number, posted=st.now_iso(), **result)
            state["next_number"] = number + 1
            st.save(state)
            linkpage.build(state, cfg)
            print(f"{d['id']} posted as #{number}: {result.get('permalink')}")
            emailer.send(f"Posted #{number}: {d['product']['product_name']}",
                         f"Live on Instagram: {result.get('permalink')}\nAffiliate link: {d['affiliate_link']}")
        except Exception as e:
            traceback.print_exc()
            if d["attempts"] >= MAX_ATTEMPTS:
                d["status"] = "failed"
                emailer.send(f"[Bot] Posting failed: {d['product']['product_name']}",
                             f"Gave up after {MAX_ATTEMPTS} attempts.\n\nError:\n{e}")
        st.save(state)

    linkpage.build(state, cfg)
    st.save(state)


if __name__ == "__main__":
    main()
