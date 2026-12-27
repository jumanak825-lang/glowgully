"""Publishes Reels through Meta's official Instagram API (Instagram Login flavour - no Facebook Page needed).

Secrets: IG_ACCESS_TOKEN (long-lived token), IG_USER_ID.
Flow: create REELS container (resumable) -> upload bytes -> wait until FINISHED -> media_publish.
"""
import time
from pathlib import Path

import requests

from .config import secret


class InstagramError(RuntimeError):
    pass


def _base(cfg) -> str:
    return f"https://graph.instagram.com/{cfg.get('graph_api_version', 'v23.0')}"


def _check(r: requests.Response) -> dict:
    try:
        data = r.json()
    except ValueError:
        data = {"raw": r.text[:500]}
    if not r.ok or "error" in data:
        raise InstagramError(f"{r.status_code}: {data}")
    return data


def me(cfg) -> dict:
    r = requests.get(f"{_base(cfg)}/me", params={"fields": "user_id,username,account_type",
                                                  "access_token": secret("IG_ACCESS_TOKEN")}, timeout=30)
    return _check(r)


def publish_reel(video: Path, caption: str, cfg: dict, log=print) -> dict:
    token, uid, base = secret("IG_ACCESS_TOKEN"), secret("IG_USER_ID"), _base(cfg)
    params = {"media_type": "REELS", "upload_type": "resumable", "caption": caption,
              "share_to_feed": "true", "thumb_offset": "1500", "access_token": token}
    if cfg.get("ai_label_api_flag"):
        params["is_ai_generated"] = "true"
    try:
        container = _check(requests.post(f"{base}/{uid}/media", data=params, timeout=60))
    except InstagramError as e:
        if "is_ai_generated" not in str(e):
            raise
        # API version without the AI flag: the caption + on-screen label still disclose it
        log("API rejected is_ai_generated flag; relying on caption/on-screen AI disclosure")
        params.pop("is_ai_generated")
        container = _check(requests.post(f"{base}/{uid}/media", data=params, timeout=60))

    cid, upload_uri = container["id"], container.get("uri")
    if not upload_uri:
        raise InstagramError(f"no upload uri in {container}")
    data = video.read_bytes()
    _check(requests.post(upload_uri, data=data, timeout=600, headers={
        "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(data))}))
    return _wait_and_publish(base, uid, cid, token)


def _wait_and_publish(base, uid, cid, token) -> dict:
    for _ in range(60):  # up to ~10 minutes of processing
        status = _check(requests.get(f"{base}/{cid}", params={"fields": "status_code,status",
                                                              "access_token": token}, timeout=30))
        if status.get("status_code") == "FINISHED":
            break
        if status.get("status_code") in ("ERROR", "EXPIRED"):
            raise InstagramError(f"processing failed: {status}")
        time.sleep(10)
    else:
        raise InstagramError("processing timed out")
    published = _check(requests.post(f"{base}/{uid}/media_publish",
                                     data={"creation_id": cid, "access_token": token}, timeout=60))
    try:  # already live at this point - never let this lookup trigger a duplicate retry
        info = _check(requests.get(f"{base}/{published['id']}", params={"fields": "permalink",
                                                                        "access_token": token}, timeout=30))
    except Exception:
        info = {}
    return {"media_id": published["id"], "permalink": info.get("permalink")}


def publish_carousel(image_urls: list[str], caption: str, cfg: dict) -> dict:
    """image_urls must be public JPEG URLs (the bot hosts them on your GitHub Pages site)."""
    token, uid, base = secret("IG_ACCESS_TOKEN"), secret("IG_USER_ID"), _base(cfg)
    children = []
    for url in image_urls:
        item = _check(requests.post(f"{base}/{uid}/media", data={
            "image_url": url, "is_carousel_item": "true", "access_token": token}, timeout=60))
        children.append(item["id"])
    container = _check(requests.post(f"{base}/{uid}/media", data={
        "media_type": "CAROUSEL", "children": ",".join(children), "caption": caption,
        "access_token": token}, timeout=60))
    return _wait_and_publish(base, uid, container["id"], token)


def refresh_token(cfg) -> dict:
    r = requests.get("https://graph.instagram.com/refresh_access_token",
                     params={"grant_type": "ig_refresh_token", "access_token": secret("IG_ACCESS_TOKEN")}, timeout=30)
    return _check(r)
