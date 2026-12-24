"""Fixtures for the Work Mode suite: temporary git project, fake Claude transcript, writer and hook runners.

The writer and hook under test are the production scripts of the skill directory under test.
Learner messages exist only in the fixture transcript; nothing is simulated inside the writer.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

CS = "aaaaaaaa-1111-2222-3333-444444444444"
CS2 = "bbbbbbbb-1111-2222-3333-444444444444"
AFTER, BEFORE = "2099-01-01T00:00:00Z", "2000-01-01T00:00:00Z"
QUESTION = "Why does the cache evict that entry first?"
WAIT = "Not now, I will answer later."
LESSON = "Lesson: an LRU cache evicts the entry used least recently, step by step."  # also the teach --evidence excerpt


def now_ms():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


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
        self.skill, self.n = skill, 0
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

    def say(self, role, text, ts=None, cs=CS, tools=0, stop="end_turn", **extra):
        """Append a transcript entry in the shape Claude Code writes (CLS-27: promptSource, uuid, message id, stop_reason).

        ts defaults to the current time, so an entry written after a writer call is later than that call.
        Returns the entry (its uuid identifies a learner message; message.id an assistant response).
        """
        self.n += 1
        ts = ts or now_ms()
        if role == "user":
            entry = {"type": "user", "promptSource": "typed", "uuid": f"u-{self.n}", "message": {"role": "user", "content": text}}
        else:
            content = [{"type": "text", "text": text}] + [{"type": "tool_use", "id": f"t{i}", "name": "Bash", "input": {}} for i in range(tools)]
            entry = {"type": "assistant", "uuid": f"a-{self.n}",
                     "message": {"id": f"msg_{self.n}", "role": "assistant", "content": content, "stop_reason": "tool_use" if tools else stop}}
        entry = dict(entry, timestamp=ts, **extra)
        with (self.cfg / "projects/p" / f"{cs}.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
        time.sleep(0.002)  # strictly increasing transcript times
        return entry

    def attach(self, kind, ts=None, cs=CS, **fields):
        """Transcript attachment; kind 'queued_command' = a message the user sent while Claude was working."""
        self.n += 1
        with (self.cfg / "projects/p" / f"{cs}.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({"type": "attachment", "uuid": f"q-{self.n}", "timestamp": ts or now_ms(),
                                "attachment": dict({"type": kind}, **fields)}) + "\n")
        time.sleep(0.002)

    def raw(self, entry, cs=CS):
        """Append a raw transcript entry (system lines, interrupts, queue records)."""
        with (self.cfg / "projects/p" / f"{cs}.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(dict({"timestamp": now_ms()}, **entry)) + "\n")
        time.sleep(0.002)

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

    def teach(self, ws, concept="LRU Cache", domain="ENGINEERING", depth="L1", *more, question=QUESTION, refused=False, cs=CS):
        """Plan a lesson (writer `teach`, LESSON_PLANNED). Not a TEACHING record: delivery is settled by `respond`.

        Raises if the outcome differs from the one expected; refused=True for a test that expects the writer to refuse.
        """
        q = ("--question", question) if question else ()
        ev = () if "--probe" in more else ("--evidence", LESSON)  # a probe has no lesson
        rc, out = self.w("teach", "--session", ws, "--concept", concept, "--domain", domain, "--depth", depth,
                         "--text", "lesson summary", *ev, *q, *more, cs=cs)
        if (rc != 0) != refused:
            raise AssertionError(f"fixture teach('{concept}'): exit {rc}, expected {'refusal' if refused else 'success'}: {out}")
        return rc, out

    def lesson(self, question=QUESTION, cs=CS, **kw):
        """The turn-ending assistant response that carries the lesson and the question (rule T)."""
        return self.say("assistant", f"{LESSON}\n\n{question or ''}".strip(), cs=cs, **kw)

    def respond(self, ws, quote, kind="ANSWER", cs=CS):
        return self.w("respond", "--session", ws, "--kind", kind, "--quote", quote, cs=cs)

    def ask(self, ws, concept="LRU Cache", subject="auto", *more, question=QUESTION, reply=WAIT, kind="DEFER"):
        """Teach, deliver and let the learner reply: plan, turn-ending lesson, learner message, respond.

        Returns (exit code, respond JSON) with "attempt" = the PENDING question. The default reply defers ("not now"),
        so the question stays open for an answer the test sends later. A refused plan returns the teach result. A test that
        asks the same concept twice passes a new question: the writer refuses a repeated question (TEACHING_ENGINE §8.4).
        """
        ev = () if "--probe" in more else ("--evidence", LESSON)  # a probe has no lesson
        rc, out = self.w("teach", "--session", ws, "--concept", concept, "--domain", "ENGINEERING", "--depth", "L1",
                         "--text", "lesson summary", *ev, "--question", question, "--subject", subject, *more)
        if rc:
            return rc, out
        self.lesson(question)
        self.say("user", reply)
        rc, r = self.respond(ws, reply, kind)
        return rc, dict(r, subject_ref=out.get("subject_ref"))

    def assess(self, ws, ua, quote, outcome="DEMONSTRATED", kind="EXPLANATION", *more, classify=True, **env):
        """Assess; classify=True first records the quoted message as ANSWER (respond), as Claude does."""
        if classify:
            self.respond(ws, quote, "ANSWER")
        return self.w("assess", "--session", ws, "--answer-to", ua, "--outcome", outcome, "--kind", kind, "--quote", quote,
                      "--summary", "learner summary", *more, **env)

    def legacy(self, ws):
        """Rewrite this session's records into the pre-CLS-27 shape: no plan, no TEACHING, QUESTION without delivery fields."""
        p = self.proj / f"docs/learning/sessions/{ws}/WORK_SESSION_LOG.md"
        head, *blocks = p.read_text(encoding="utf-8").replace(" · LESSON_PLANNED\n", " · CONCEPT\n").replace(" · TEACHING\n", " · CONCEPT\n").split("\n### ")
        drop = r"^(lesson|message|delivered_at|claude_session|delivery|planned_at|question|depth): .*\n"
        blocks = [re.sub(drop, "", b, flags=re.M) if re.match(r"\S+ · \S+ · (CONCEPT|QUESTION)\n", b) else b for b in blocks]
        p.write_text("\n### ".join([head] + blocks), encoding="utf-8", newline="\n")

    def close(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


ANSWER = "The least recently used entry is evicted first, so memory stays bounded and hot keys stay."
