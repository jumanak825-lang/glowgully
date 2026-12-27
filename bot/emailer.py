"""Approval by email (Gmail): sends each draft reel to you, then reads your YES / NO replies.

Secrets: BOT_EMAIL, BOT_EMAIL_APP_PASSWORD (Gmail app password), APPROVER_EMAIL.
"""
import email
from email.header import decode_header, make_header
import imaplib
import re
import smtplib
from email.message import EmailMessage
from email.utils import parseaddr
from pathlib import Path

from .config import secret

SUBJECT_TAG = re.compile(r"\[Approve #([0-9a-f]{6})\]")
URL = re.compile(r"https?://\S+")


def send(subject: str, body: str, attachments: list[Path] | None = None) -> None:
    bot, pwd, to = secret("BOT_EMAIL"), secret("BOT_EMAIL_APP_PASSWORD"), secret("APPROVER_EMAIL")
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = bot, to, subject
    msg.set_content(body)
    for a in attachments or []:
        if a.exists():
            main, sub = ("video", "mp4") if a.suffix == ".mp4" else ("image", "jpeg")
            msg.add_attachment(a.read_bytes(), maintype=main, subtype=sub, filename=a.name)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60) as s:
        s.login(bot, pwd)
        s.send_message(msg)


def send_draft(draft: dict, planned: str, caption_preview: str, video: Path, slides: list[Path]) -> None:
    p, s = draft["product"], draft["product"]["script"]
    link = draft.get("affiliate_link")
    link_line = (
        f"Affiliate link: {link}"
        if link
        else "Affiliate link: NOT SET - add it to your reply, e.g.  YES https://your-affiliate-link"
    )
    body = f"""New post ready for approval. Attached: the reel (.mp4) and the carousel slides (1.jpg - {len(slides)}.jpg).

REPLY WITH ONE OF:
  YES               -> post as {planned.upper()} (today's planned format)
  YES REEL          -> post the reel
  YES CAROUSEL      -> post the carousel
  NO                -> drop it
Add your affiliate link anywhere in the reply to use it, e.g.  YES CAROUSEL https://your-link

Product: {p['brand']} - {p['product_name']}
Price:   {('Rs. ' + str(p['price_inr'])) if p.get('price_inr') else 'not shown'}
Page:    {p['product_url']}
{link_line}

Why it was picked: {p.get('trend_evidence', '')}
Sources: {', '.join(p.get('trend_sources', []))}

Facts used (check these against the brand page):
{chr(10).join('  - ' + f for f in p.get('key_facts', []))}

Voiceover (reel):
{chr(10).join('  ' + v for v in s['voiceover'])}

Caption ({planned}; N = item number on your link page):
----------------------------------------
{caption_preview}
----------------------------------------
You are legally responsible for what's posted - if anything looks wrong or exaggerated, reply NO.
Drafts expire if unanswered.
"""
    send(f"[Approve #{draft['id']}] {p['brand']} - {p['product_name']}", body, [video, *slides])


def _plain_body(msg) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain" and "attachment" not in str(part.get("Content-Disposition")):
                return part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", "replace")
        return ""
    return msg.get_payload(decode=True).decode(msg.get_content_charset() or "utf-8", "replace")


def _reply_text(body: str) -> str:
    """Your new text only - stops at the quoted original email."""
    kept = []
    for line in body.splitlines():
        if line.startswith(">") or re.match(r"^On .+wrote:\s*$", line) or line.startswith("-----Original"):
            break
        kept.append(line)
    return "\n".join(kept).strip()


def _trusted(msg, approver: str) -> bool:
    if parseaddr(msg.get("From", ""))[1].lower() != approver.lower():
        return False
    auth = (msg.get("Authentication-Results") or "").lower()
    return not auth or ("dkim=pass" in auth or "spf=pass" in auth)


def fetch_decisions() -> list[dict]:
    """Unread replies from you -> [{'id', 'decision': 'yes'|'no', 'format', 'link'}]."""
    bot, pwd, approver = secret("BOT_EMAIL"), secret("BOT_EMAIL_APP_PASSWORD"), secret("APPROVER_EMAIL")
    out = []
    with imaplib.IMAP4_SSL("imap.gmail.com") as im:
        im.login(bot, pwd)
        im.select("INBOX")
        _, data = im.search(None, "UNSEEN", "SUBJECT", '"Approve #"', "FROM", f'"{approver}"')
        for num in data[0].split():
            _, msg_data = im.fetch(num, "(RFC822)")  # marks it read
            msg = email.message_from_bytes(msg_data[0][1])
            tag = SUBJECT_TAG.search(str(make_header(decode_header(msg.get("Subject", "")))))
            if not tag or not _trusted(msg, approver):
                continue
            text = _reply_text(_plain_body(msg))
            first = text.split()[0].strip(".,!").lower() if text.split() else ""
            if first in ("yes", "y", "approve", "ok", "post"):
                link = URL.search(text)
                head = URL.sub(" ", text).lower().split()[:4]
                fmt = "carousel" if any(w.startswith("carousel") for w in head) else (
                    "reel" if any(w.startswith("reel") or w == "video" for w in head) else None)
                out.append({"id": tag.group(1), "decision": "yes", "format": fmt,
                            "link": link.group(0).rstrip(".,)") if link else None})
            elif first in ("no", "n", "reject", "skip"):
                out.append({"id": tag.group(1), "decision": "no", "format": None, "link": None})
    return out
