"""Fixtures for the Work Mode suite: temporary git project, fake Claude transcript, writer and hook runners.

The writer and hook under test are the production scripts of the skill directory under test.
Learner messages exist only in the fixture transcript; nothing is simulated inside the writer.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CS = "aaaaaaaa-1111-2222-3333-444444444444"
CS2 = "bbbbbbbb-1111-2222-3333-444444444444"
AFTER, BEFORE = "2099-01-01T00:00:00Z", "2000-01-01T00:00:00Z"


def git_bash():
    """The bash Claude Code uses for hook commands: Git for Windows bash on Windows, else bash on PATH."""
    if os.name != "nt":
        return shutil.which("bash")
    if os.environ.get("CLAUDE_CODE_GIT_BASH_PATH"):
        return os.environ["CLAUDE_CODE_GIT_BASH_PATH"]
    core = subprocess.run(["git", "--exec-path"], capture_output=True, text=True).stdout.strip()
    return str(Path(core).parents[2] / "bin" / "bash.exe")


class Fx:
    """One temporary project with initialized learning state and a transcript directory."""

    def __init__(self, skill: Path, init=True, queue_text=None):
        self.skill = skill
        self.tmp = Path(tempfile.mkdtemp(prefix="sitl-wm-"))
        self.proj, self.cfg = self.tmp / "proj", self.tmp / "cfg"
        self.proj.mkdir()
        subprocess.run(["git", "init", "-q", str(self.proj)], check=True)
        if init:
            st = self.proj / "docs/learning/state"
            st.mkdir(parents=True)
            for name in ("LEARNING_STATE", "COVERAGE_LEDGER", "LEARNING_QUEUE"):  # SKILL.md §9 start files
                (st / f"{name}.md").write_text((skill / f"templates/{name}_TEMPLATE.md").read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
            if queue_text:
                (st / "LEARNING_QUEUE.md").write_text(queue_text, encoding="utf-8", newline="\n")
            (st / "LEARNING_CONFIG.md").write_text("project_id: PRJ-0000test\n", encoding="utf-8", newline="\n")
        (self.cfg / "projects/p").mkdir(parents=True)
        for cs in (CS, CS2):
            (self.cfg / "projects/p" / f"{cs}.jsonl").write_text("", encoding="utf-8")

    def say(self, role, text, ts=AFTER, cs=CS, **extra):
        msg = {"role": role, "content": text if role == "user" else [{"type": "text", "text": text}]}
        with (self.cfg / "projects/p" / f"{cs}.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(dict({"type": role, "timestamp": ts, "message": msg}, **extra)) + "\n")

    def attach(self, kind, ts=AFTER, cs=CS, **fields):
        """Transcript attachment; kind 'queued_command' = a message the user sent while Claude was working."""
        with (self.cfg / "projects/p" / f"{cs}.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({"type": "attachment", "timestamp": ts, "attachment": dict({"type": kind}, **fields)}) + "\n")

    def env(self, **extra):
        return dict(os.environ, CLAUDE_CONFIG_DIR=str(self.cfg), PYTHONIOENCODING="utf-8", **extra)

    def w(self, *args, cs=CS, project=None, **env):
        """Run the writer. Returns (exit code, parsed JSON or None)."""
        cmd = [sys.executable, str(self.skill / "scripts/sitl_learning.py"), *args, "--project", str(project or self.proj)]
        if cs:
            cmd += ["--claude-session", cs]
        out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", env=self.env(**env))
        try:
            return out.returncode, json.loads(out.stdout)
        except json.JSONDecodeError:
            return out.returncode, None

    def hook(self, payload, project_dir=None, raw=None):
        out = subprocess.run([sys.executable, str(self.skill / "scripts/work_mode_hook.py")], input=raw if raw is not None else json.dumps(payload),
                             capture_output=True, text=True, encoding="utf-8",
                             env=self.env(CLAUDE_PROJECT_DIR=str(project_dir or self.proj)))
        return out.returncode, out.stdout.strip()

    def read(self, rel):
        p = self.proj / rel
        return p.read_text(encoding="utf-8") if p.exists() else None

    def snapshot(self):
        base = self.proj / "docs/learning"
        return {p.relative_to(base).as_posix(): p.read_bytes() for p in sorted(base.rglob("*")) if p.is_file()} if base.exists() else {}

    def state_bytes(self):
        return {k: v for k, v in self.snapshot().items() if k.startswith("state/")}

    def start(self, cs=CS):
        return self.w("work", "start", "--text", "start", cs=cs)[1]["session"]

    def debt_for(self, ws, concept="LRU Cache", domain="ENGINEERING"):
        le = self.w("learn-event", "--session", ws, "--concept", concept, "--domain", domain, "--text", "used in work")[1]["event_id"]
        kd = self.w("debt", "--session", ws, "--event", le, "--priority", "LATER", "--explanation", "x", "--why", "y",
                    "--reason", "user deferred")[1]["debt"]
        return le, kd

    def ask(self, ws, concept="LRU Cache", subject="auto", *more, question="Why?"):
        return self.w("ask", "--session", ws, "--concept", concept, "--subject", subject, "--question", question, *more)

    def assess(self, ws, ua, quote, outcome="DEMONSTRATED", kind="EXPLANATION", *more, **env):
        return self.w("assess", "--session", ws, "--answer-to", ua, "--outcome", outcome, "--kind", kind, "--quote", quote,
                      "--summary", "learner summary", *more, **env)

    def close(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


ANSWER = "The least recently used entry is evicted first, so memory stays bounded and hot keys stay."
