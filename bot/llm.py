"""Runs Claude through the Claude Code CLI (`claude -p`), using your subscription, not the paid API.

Locally it uses your logged-in CLI. On GitHub Actions it uses CLAUDE_CODE_OAUTH_TOKEN
(create it once with `claude setup-token`).
"""
import json
import re
import shutil
import subprocess


class ClaudeError(RuntimeError):
    pass


def ask(prompt: str, tools: list[str] | None = None, max_turns: int = 30, timeout: int = 1200) -> str:
    exe = shutil.which("claude")
    if not exe:
        raise ClaudeError("claude CLI not found - install with: npm i -g @anthropic-ai/claude-code")
    cmd = [exe, "-p", "--output-format", "json", "--max-turns", str(max_turns)]
    if tools:
        cmd += ["--allowedTools", ",".join(tools)]
    proc = subprocess.run(
        cmd, input=prompt, capture_output=True, text=True, encoding="utf-8", timeout=timeout
    )
    if proc.returncode != 0 and not proc.stdout.strip():
        raise ClaudeError(f"claude exited {proc.returncode}: {proc.stderr[-2000:]}")
    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError as e:
        raise ClaudeError(f"unexpected claude output: {proc.stdout[-2000:]}") from e
    if out.get("is_error") or "result" not in out:
        raise ClaudeError(f"claude error: {str(out)[-2000:]}")
    return out["result"]


def extract_json(text: str):
    """Pull the first JSON array/object out of a model reply (tolerates ```json fences and prose)."""
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fenced:
        text = fenced.group(1)
    starts = [i for i in (text.find("["), text.find("{")) if i != -1]
    if not starts:
        raise ClaudeError(f"no JSON in reply: {text[:500]}")
    obj, _ = json.JSONDecoder().raw_decode(text[min(starts):])
    return obj
