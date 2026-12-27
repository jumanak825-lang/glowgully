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


def send(subject: str, body: str, attachment: Path | None = None) -> None:
    bot, pwd, to = secret("BOT_EMAIL"), secret("BOT_EMAIL_APP_PASSWORD"), secret("APPROVER_EMAIL")
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = bot, to, subject
    msg.set_content(body)
    if attachment and attachment.exists():
        msg.add_attachment(attachment.read_bytes(), maintype="video", subtype="mp4", filename=attachment.name)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60) as s:
        s.login(bot, pwd)
        s.send_message(msg)


def send_draft(draft: dict, video: Path) -> None:
    p, s = draft["product"], draft["product"]["script"]
    link = draft.get("affiliate_link")
    link_line = (
        f"Affiliate link: {link}"
        if link
        else "Affiliate link: NOT SET - reply  YES <your affiliate link>  (make it in your affiliate dashboard)"
    )
    body = f"""New reel ready for approval. The video is attached.

REPLY WITH ONE OF:
  YES                      -> post it now
  YES https://your-link    -> post it, using this affiliate link
  NO                       -> drop it

Product: {p['brand']} - {p['product_name']}
Price:   {('Rs. ' + str(p['price_inr'])) if p.get('price_inr') else 'not shown'}
Page:    {p['product_url']}
{link_line}

Why it was picked: {p.get('trend_evidence', '')}
Sources: {', '.join(p.get('trend_sources', []))}

Facts used (check these against the brand page):
{chr(10).join('  - ' + f for f in p.get('key_facts', []))}

Voiceover:
{chr(10).join('  ' + v for v in s['voiceover'])}

Caption that will be posted:
----------------------------------------
{draft['caption']}
----------------------------------------
You are legally responsible for what's posted - if anything looks wrong or exaggerated, reply NO.
Drafts expire if unanswered.
"""
    send(f"[Approve #{draft['id']}] {p['brand']} - {p['product_name']}", body, video)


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
    """Unread replies from you -> [{'id', 'decision': 'yes'|'no', 'link'}]."""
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
                out.append({"id": tag.group(1), "decision": "yes", "link": link.group(0).rstrip(".,)") if link else None})
            elif first in ("no", "n", "reject", "skip"):
                out.append({"id": tag.group(1), "decision": "no", "link": None})
    return out
