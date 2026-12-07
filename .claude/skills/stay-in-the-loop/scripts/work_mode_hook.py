"""UserPromptSubmit hook of the skill (references/amml/WORK_MODE.md §3).

Registered by SKILL.md frontmatter, so it runs only after /stay-in-the-loop was invoked in this
Claude Code session. Read-only. Prints a short Work Mode reminder only when this exact Claude
session has an ACTIVE work session in this project. Always exits 0: it never blocks a prompt.
"""
import sys

sys.dont_write_bytecode = True

import json  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

import sitl_session as ss  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent


def active_session(root, claude_session):
    base = Path(root) / ss.SESSIONS
    for log in sorted(base.glob("WS-*/WORK_SESSION_LOG.md")) if base.exists() else []:
        text = log.read_text(encoding="utf-8")
        st, bound = ss.status(text)
        if st == "ACTIVE" and bound == claude_session:
            return log.parent.name, text
    return None, None


def reminder(ws, root, text):
    answered = {e.get("answer_to") for e in ss.events(text) if e["type"] == "ASSESSMENT"}
    pending = [e["attempt"] for e in ss.events(text) if e["type"] == "QUESTION" and e["attempt"] not in answered]
    writer = (SCRIPTS / "sitl_learning.py").as_posix()
    return (f"STAY IN THE LOOP WORK MODE ACTIVE: session {ws}, project {Path(root).as_posix()}. "
            f"Follow references/amml/WORK_MODE.md of the stay-in-the-loop skill (re-read it after compaction). "
            f"Writer: uv run --no-project python \"{writer}\" <command> --project \"{Path(root).as_posix()}\" "
            f"--session {ws} --claude-session <this session id>. "
            f"Open questions: {', '.join(pending) or 'none'}. Learner replies are not work authorization.")


def main():
    data = json.loads(sys.stdin.read() or "{}")
    start = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or "."
    out = subprocess.run(["git", "-C", start, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    root = out.stdout.strip() if out.returncode == 0 else start
    ws, text = active_session(root, data.get("session_id", ""))
    if ws:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                                 "additionalContext": reminder(ws, root, text)}}))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # a broken hook must never block the user's prompt
        print(f"stay-in-the-loop work mode hook skipped: {type(e).__name__}", file=sys.stderr)
    sys.exit(0)
