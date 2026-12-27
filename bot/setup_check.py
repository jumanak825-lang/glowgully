"""Checks every connection before going live:   python -m bot.setup_check"""
import imaplib
import shutil
import smtplib

from . import config, instagram


def _try(name, fn):
    try:
        print(f"[ OK ] {name}: {fn() or ''}")
    except Exception as e:
        print(f"[FAIL] {name}: {e}")


def main() -> None:
    cfg = config.load()
    s = config.secret
    _try("claude CLI", lambda: shutil.which("claude") or (_ for _ in ()).throw(RuntimeError("not installed")))
    _try("ffmpeg", config.ffmpeg_exe)
    _try("Gmail send (SMTP)", lambda: smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30).login(
        s("BOT_EMAIL"), s("BOT_EMAIL_APP_PASSWORD")) and "logged in")
    _try("Gmail read (IMAP)", lambda: imaplib.IMAP4_SSL("imap.gmail.com").login(
        s("BOT_EMAIL"), s("BOT_EMAIL_APP_PASSWORD")) and "logged in")
    _try("approver email set", lambda: s("APPROVER_EMAIL"))

    def ig():
        info = instagram.me(cfg)
        uid = config.secret("IG_USER_ID", required=False)
        note = "" if uid == str(info.get("user_id")) else f"  <-- set IG_USER_ID to {info.get('user_id')}"
        return f"@{info.get('username')} ({info.get('account_type')}) user_id={info.get('user_id')}{note}"

    _try("Instagram API", ig)


if __name__ == "__main__":
    main()
