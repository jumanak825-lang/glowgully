"""Daily job: research products -> write compliant scripts -> render reels -> email them to you for approval.

    python -m bot.create            # full run (sends email)
    python -m bot.create --local    # no email; just renders into out/ so you can watch it
"""
import argparse
import os
import secrets
import traceback

from . import config, discover, emailer, links, media, render
from . import state as st


def build_caption(item: dict, cfg: dict) -> str:
    tags = " ".join(item.get("hashtags", [])[:12])
    return (
        "#ad | Affiliate link | AI voiceover\n\n"
        f"{item['caption'].strip()}\n\n"
        "\U0001F6CD\ufe0f Shop it: link in bio -> item #{NUMBER}\n\n"
        f"{cfg['disclosure_caption']}\n\n"
        f"{tags}"
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="don't send email")
    args = ap.parse_args()

    cfg, state = config.load(), st.load()
    config.OUT.mkdir(exist_ok=True)
    items = discover.find_drafts(cfg, st.used_products(state))
    if not items:
        print("No compliant products found this run.")
        if not args.local:
            emailer.send("[Bot] No draft today", "The agent found no product that passed the compliance checks.")
        return

    for item in items:
        did = secrets.token_hex(3)
        try:
            img, img_url = media.product_image(item["product_url"])
            video = config.OUT / f"{did}.mp4"
            secs = render.make_reel(item, img, video, cfg, seed=did)
            draft = {
                "id": did,
                "status": "pending",
                "created": st.now_iso(),
                "product": item,
                "image_url": img_url,
                "affiliate_link": links.build(item["product_url"], cfg),
                "caption": build_caption(item, cfg),
                "video_file": video.name,
                "duration": round(secs, 1),
                "run_id": os.environ.get("GITHUB_RUN_ID"),
            }
            state["drafts"][did] = draft
            st.save(state)  # save before emailing so a reply can never arrive for an unknown draft
            print(f"Draft {did}: {item['brand']} - {item['product_name']} ({secs:.1f}s) -> {video}")
            if not args.local:
                preview = dict(draft, caption=draft["caption"].replace("{NUMBER}", "N"))
                emailer.send_draft(preview, video)
        except Exception:
            traceback.print_exc()
            print(f"Failed to make draft for {item.get('product_name')}")
    st.save(state)


if __name__ == "__main__":
    main()
