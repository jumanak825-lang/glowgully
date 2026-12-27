"""Weekly: extends the Instagram token (they expire after 60 days unless refreshed).

If the API hands back a different token and a GH_PAT secret exists, the GitHub secret is updated.
"""
import os
import subprocess

from . import config, emailer, instagram


def main() -> None:
    cfg = config.load()
    try:
        data = instagram.refresh_token(cfg)
    except Exception as e:
        emailer.send("[Glow Gully] Instagram token refresh FAILED",
                     f"Posting will stop when the token expires. Create a new token (see README step 4).\n\n{e}")
        raise
    days = int(data.get("expires_in", 0)) // 86400
    new = data.get("access_token", "")
    print(f"Token refreshed, valid ~{days} days")
    if new and new != os.environ.get("IG_ACCESS_TOKEN") and os.environ.get("GH_PAT"):
        subprocess.run(["gh", "secret", "set", "IG_ACCESS_TOKEN", "--body", new,
                        "-R", os.environ["GITHUB_REPOSITORY"]],
                       check=True, env={**os.environ, "GH_TOKEN": os.environ["GH_PAT"]})
        print("GitHub secret IG_ACCESS_TOKEN updated")


if __name__ == "__main__":
    main()
