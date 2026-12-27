"""Daily job: research products -> write compliant scripts -> render reel + carousel -> email for approval.

    python -m bot.create            # full run (sends email)
    python -m bot.create --local    # no email; just renders into out/ so you can look at it
"""
import argparse
import os
import secrets
import traceback

from . import captions, carousel, config, discover, emailer, links, media, render
from . import state as st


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
            emailer.send("[Glow Gully] No draft today",
                         "The agent found no product that passed the compliance checks.")
        return

    for item in items:
        did = secrets.token_hex(3)
        try:
            img, img_url = media.product_image(item["product_url"])
            video = config.OUT / f"{did}.mp4"
            secs = render.make_reel(item, img, video, cfg, seed=did)
            slides = carousel.make_slides(item, img, config.OUT / did, cfg, seed=did)
            draft = {
                "id": did,
                "status": "pending",
                "created": st.now_iso(),
                "product": item,
                "image_url": img_url,
                "affiliate_link": links.build(item["product_url"], cfg),
                "video_file": video.name,
                "slides": [f"{did}/{p.name}" for p in slides],
                "duration": round(secs, 1),
                "run_id": os.environ.get("GITHUB_RUN_ID"),
            }
            state["drafts"][did] = draft
            st.save(state)  # save before emailing so a reply can never arrive for an unknown draft
            print(f"Draft {did}: {item['brand']} - {item['product_name']} "
                  f"(reel {secs:.1f}s + {len(slides)}-slide carousel)")
            if not args.local:
                fmt = captions.planned_format(state, cfg)
                emailer.send_draft(draft, fmt, captions.build(draft, fmt, "N", cfg), video, slides)
        except Exception:
            traceback.print_exc()
            print(f"Failed to make draft for {item.get('product_name')}")
    st.save(state)


if __name__ == "__main__":
    main()
