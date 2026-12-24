"""Work Mode suite (CLS-24 / CLS-25): lifecycle, hook, learner-evidence authority, crash safety, Adaptive Learning update.

Usage: run_tests.py [<skill_dir>]
Runs the production writer (scripts/sitl_learning.py) and hook (scripts/work_mode_hook.py) of the skill under test
as subprocesses against temporary projects. Learner messages exist only in fixture transcripts.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # in-process imports of skill scripts must not write into the skill
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "common"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness import report, skill_dir, use  # noqa: E402
from wm_fixture import ANSWER, BEFORE, CS, CS2, Fx, git_bash  # noqa: E402

SKILL = skill_dir()
RESULTS = []
UALOG, QUEUE = "docs/learning/state/UNDERSTANDING_LOG.md", "docs/learning/state/LEARNING_QUEUE.md"


def check(name, actual, expected):
    RESULTS.append((name, actual == expected, actual, expected))


def debt_row(fx, kd):
    line = next(l for l in fx.read(QUEUE).splitlines() if l.startswith(f"| {kd} |"))
    return [c.strip() for c in line.strip("|").split("|")]


def log(fx, ws):
    return fx.read(f"docs/learning/sessions/{ws}/WORK_SESSION_LOG.md")


# Test A - activation and lifecycle
fx = Fx(SKILL)
rc, out = fx.w("work", "start", "--text", "add cache")
ws = out["session"]
check("A start -> ACTIVE session WS-YYYYMMDD-01", (rc, out["status"], bool(re.match(r"WS-\d{8}-01$", ws))), (0, "ACTIVE", True))
check("A ACTIVATED event bound to the Claude session", f"claude_session: {CS}" in log(fx, ws).split("### E-0001", 1)[1], True)
check("A second start in same Claude session -> same session", fx.w("work", "start")[1], {"result": "OK", "session": ws, "status": "ALREADY_ACTIVE"})
ids = [fx.w("event", "--session", ws, "--type", t, "--text", f"step {i}")[1]["event"] for i, t in enumerate(("TASK", "DECISION", "TASK"))]
check("A consecutive work prompts -> sequential events", ids, ["E-0002", "E-0003", "E-0004"])
rc, out = fx.w("event", "--session", ws, "--type", "TASK", "--text", "x", cs=CS2)
check("A other Claude session cannot write", (rc, "bound to another Claude session" in out["reason"]), (2, True))
check("A status from a new session -> INTERRUPTED_OR_OTHER_SESSION", fx.w("work", "status", cs=CS2)[1]["sessions"],
      [{"session": ws, "status": "INTERRUPTED_OR_OTHER_SESSION"}])
rc, out = fx.w("work", "resume", "--session", ws, cs=CS2)
check("A explicit resume binds the new Claude session", (rc, out["status"], "RESUMED" in log(fx, ws)), (0, "ACTIVE", True))
check("A old Claude session loses write authority after resume", fx.w("event", "--session", ws, "--type", "TASK", "--text", "x")[0], 2)
rc, out = fx.w("work", "stop", "--session", ws, "--reason", "done", cs=CS2)
check("A stop -> CLOSED", (rc, out["status"]), (0, "CLOSED"))
check("A closed session refuses events", fx.w("event", "--session", ws, "--type", "TASK", "--text", "x", cs=CS2)[0], 2)
check("A closed session is not resumed", fx.w("work", "resume", "--session", ws, cs=CS2)[0], 2)
check("A new start after close -> new session id", fx.start(), ws[:-2] + "02")
fx.close()

# Test A2 - initialization, development repository, project isolation
fx = Fx(SKILL, init=False)
rc, out = fx.w("work", "start")
check("A2 uninitialized project -> BLOCKED, nothing created", (rc, "not initialized" in out["reason"], fx.snapshot()), (2, True, {}))
fx.close()
fx = Fx(SKILL)
(fx.proj / "docs/learning/state/COVERAGE_LEDGER.md").unlink()
before = fx.snapshot()
rc, out = fx.w("work", "start")
check("A2 partly initialized project (SKILL.md §9) -> BLOCKED, names the missing file, nothing written",
      (rc, "COVERAGE_LEDGER.md" in out["reason"], fx.snapshot() == before), (2, True, True))
fx.close()
fx = Fx(SKILL)
(fx.proj / "distribution").mkdir()
(fx.proj / "distribution/manifest.json").write_text("{}", encoding="utf-8")
shutil.copytree(SKILL, fx.proj / ".claude/skills/stay-in-the-loop")
rc, out = fx.w("work", "start")
check("A2 skill development repository -> BLOCKED", (rc, "development repository" in out["reason"]), (2, True))
fx.close()
a, b = Fx(SKILL), Fx(SKILL)
ws = a.start()
check("A2 project isolation: other project sees no session", b.w("work", "status")[1]["sessions"], [])
check("A2 project isolation: hook silent in other project", b.hook({"session_id": CS})[1], "")
check("A2 subdirectory resolves to project root", a.w("work", "status", project=a.proj / "docs")[1]["sessions"][0]["session"], ws)
a.close()
b.close()

# Test B - hook
fx = Fx(SKILL)
check("B no session -> silent, exit 0", fx.hook({"session_id": CS}), (0, ""))
ws = fx.start()
before = fx.snapshot()
rc, out = fx.hook({"session_id": CS, "prompt": "next task"})
ctx = json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else ""
check("B active session -> reminder with session id", (rc, ws in ctx, "WORK MODE ACTIVE" in ctx), (0, True, True))
check("B reminder names writer and amml references", ("sitl_learning.py" in ctx, "references/amml/WORK_MODE.md" in ctx, "references/amml/TEACHING_ENGINE.md" in ctx), (True, True, True))
check("B reminder names prerequisite discovery and forbids asking what to learn (CLS-27)", ("TEACHING_ENGINE §4.1-4.2" in ctx, "never ask the learner what to learn next" in ctx), (True, True))
check("B hook is read-only", fx.snapshot(), before)
check("B other Claude session -> silent", fx.hook({"session_id": CS2})[1], "")
check("B garbage input -> exit 0", fx.hook(None, raw="{not json")[0], 0)
fx.teach(ws, "Cache")
fx.ask(ws, "Cache", "-")
check("B reminder lists open question", "UA-" in json.loads(fx.hook({"session_id": CS})[1])["hookSpecificOutput"]["additionalContext"], True)
fx.w("work", "stop", "--session", ws, "--reason", "x")
check("B closed session -> silent", fx.hook({"session_id": CS})[1], "")
fx.close()

# Test B2 - frontmatter hook command (bash, project install, missing scripts)
fx = Fx(SKILL)
ws = fx.start()
cmd = re.search(r"command: '(.+)'$", (SKILL / "SKILL.md").read_text(encoding="utf-8"), re.M).group(1)
shutil.copytree(SKILL, fx.proj / ".claude/skills/stay-in-the-loop")
env = fx.env(CLAUDE_PROJECT_DIR=fx.proj.as_posix(), CLAUDE_PLUGIN_ROOT="", HOME=str(fx.tmp))
BASH = git_bash()  # a bare "bash" on Windows can resolve to the WSL relay
out = subprocess.run([BASH, "-c", cmd], input=json.dumps({"session_id": CS}), capture_output=True, text=True, encoding="utf-8", env=env)
check("B2 frontmatter command finds project-installed hook", (out.returncode, ws in out.stdout), (0, True))
shutil.rmtree(fx.proj / ".claude")
out = subprocess.run([BASH, "-c", cmd], input=json.dumps({"session_id": CS}), capture_output=True, text=True, encoding="utf-8", env=env)
check("B2 hook script missing -> exit 0, silent (never blocks)", (out.returncode, out.stdout.strip()), (0, ""))
check("B2 no bytecode written into the skill", sorted(p.name for p in SKILL.rglob("__pycache__")), [])
fx.close()

# Test C - learner evidence and debt closure
fx = Fx(SKILL)
ws = fx.start()
le, kd = fx.debt_for(ws)
check("C debt id from session (X-6)", (le, kd), (f"LE-{ws}-01", f"KD-{ws}-01"))
fx.teach(ws)
rc, q = fx.ask(ws)
check("C auto subject binds the OPEN debt", (rc, q["subject_ref"]), (0, kd))
fx.say("assistant", "Which entry does an LRU cache evict first?")
fx.say("user", ANSWER)
rc, out = fx.assess(ws, q["attempt"], "least recently used entry is evicted first, so memory stays bounded")
check("C verified learner answer -> DEMONSTRATED, UNDERSTOOD, debt RESOLVED", (rc, out["status"], out["resolved_debt"]), (0, "UNDERSTOOD", kd))
check("C debt row RESOLVED with UA ref in same write", debt_row(fx, kd)[7:], ["RESOLVED", debt_row(fx, kd)[8], "UNASSIGNED", out["attempt"]])
check("C session log keeps the learner quote verbatim", "> least recently used entry is evicted first, so memory stays bounded" in log(fx, ws), True)
check("C verify PASS", fx.w("verify")[1]["result"], "PASS")
before = fx.snapshot()
check("C duplicate retry -> no-op", fx.assess(ws, q["attempt"], "least recently used entry is evicted first, so memory stays bounded")[1]["status"],
      "DUPLICATE_NO_OP")
check("C duplicate retry changes no byte", fx.snapshot(), before)
check("C reassessing an answered question -> BLOCKED", fx.assess(ws, q["attempt"], "least recently used", "NOT_DEMONSTRATED")[0], 2)
rc, out = fx.ask(ws)
check("C UNDERSTOOD concept is not asked again", (rc, "UNDERSTOOD" in out["reason"]), (2, True))
check("C optional probe allowed", fx.ask(ws, "LRU Cache", "-", "--probe", question="Which key goes first in a new cache?")[0], 0)
fx.close()

# Test C2 - evidence that is not credited (state bytes unchanged)
fx = Fx(SKILL)
ws = fx.start()
le, kd = fx.debt_for(ws)
fx.teach(ws)
ua = fx.ask(ws)[1]["attempt"]
fx.say("assistant", "Hint: " + ANSWER)
fx.say("user", "I think it is about time.", ts=BEFORE)
fx.say("user", "anladım")
fx.say("user", "Got it!")
fx.say("user", ANSWER)
state = fx.state_bytes()
cases = {"fabricated quote": fx.assess(ws, ua, "Entries expire after a fixed time to live."),
         "quote only in assistant text": fx.assess(ws, ua, "Hint: The least recently used"),
         "learner message before the question": fx.assess(ws, ua, "I think it is about time."),
         "self-report": fx.assess(ws, ua, "anladım"),
         "english self-report": fx.assess(ws, ua, "Got it!"),
         "copied assistant answer": fx.assess(ws, ua, ANSWER),
         "completed work as kind": fx.assess(ws, ua, "anladım", "DEMONSTRATED", "TASK_COMPLETION")}
check("C2 not credited -> BLOCKED", {k: v[0] for k, v in cases.items()}, {k: 2 for k in cases})
check("C2 not credited -> state bytes unchanged", fx.state_bytes(), state)
check("C2 debt stays OPEN", debt_row(fx, kd)[7], "OPEN")
(fx.cfg / "projects/p" / f"{CS}.jsonl").unlink()
rc, out = fx.assess(ws, ua, "least recently used")
check("C2 transcript missing -> not credited", (rc, "transcript not found" in out["reason"]), (2, True))
fx.close()

# Test C3 - partial answer, repair, reassessment
fx = Fx(SKILL)
ws = fx.start()
le, kd = fx.debt_for(ws, "Write-Ahead Log", "THEORY")
fx.teach(ws, "Write-Ahead Log")
ua = fx.ask(ws, "Write-Ahead Log")[1]["attempt"]
fx.say("user", "It writes the data file first and logs later.")
rc, out = fx.assess(ws, ua, "writes the data file first", "NOT_DEMONSTRATED", "REASONING", "--note", "Yanlış: yazma sırası ters")
check("C3 incorrect answer -> NEEDS_REVIEW, debt OPEN", (rc, out["status"], debt_row(fx, kd)[7]), (0, "NEEDS_REVIEW", "OPEN"))
Q2 = "What happens if the process dies right after the log append?"  # a reassessment asks a new question, linked to ua
fx.teach(ws, "Write-Ahead Log", "ENGINEERING", "L1", "--follow-up", ua, question=Q2)
ua2 = fx.ask(ws, "Write-Ahead Log", "auto", "--follow-up", ua, question=Q2)[1]["attempt"]
fx.say("user", "If the process dies after the log append, recovery replays the log, so the change is not lost.", ts="2099-01-02T00:00:00Z")
rc, out = fx.assess(ws, ua2, "recovery replays the log", "DEMONSTRATED", "PREDICTION")
check("C3 repaired reassessment -> UNDERSTOOD, debt RESOLVED", (rc, out["status"], debt_row(fx, kd)[7]), (0, "UNDERSTOOD", "RESOLVED"))
fx.close()

# Test C3b - message sent while Claude was working (transcript attachment queued_command, runtime finding)
fx = Fx(SKILL)
ws = fx.start()
fx.teach(ws, "LRU Cache")
ua = fx.ask(ws, "LRU Cache", "-")[1]["attempt"]
fx.attach("queued_command", prompt="Early guess: it evicts the newest key.", ts=BEFORE)
fx.attach("file", filename="notes.md", content="The least recently used key is evicted from the front.")
fx.attach("queued_command", prompt="The front holds the least recently used key, so eviction pops the front.")
check("C3b queued message sent before the question -> not credited", fx.assess(ws, ua, "Early guess: it evicts the newest key.",
      "NOT_DEMONSTRATED", "PREDICTION")[0], 2)
check("C3b file attachment text is not learner evidence", fx.assess(ws, ua, "least recently used key is evicted from the front")[0], 2)
rc, out = fx.assess(ws, ua, "so eviction pops the front")
check("C3b queued message sent after the question -> credited", (rc, out.get("status")), (0, "UNDERSTOOD"))
fx.close()

# Test C4 - subject binding and concept identity
fx = Fx(SKILL)
ws = fx.start()
le, kd = fx.debt_for(ws)
le2, kd2 = fx.debt_for(ws, "Consistent Hashing", "SYSTEM_DESIGN")
fx.teach(ws, "LRU Cache")
check("C4 '-' subject with OPEN debt -> BLOCKED (P-30)", fx.ask(ws, "LRU Cache", "-")[0], 2)
fx.teach(ws, "LRU Cache")
rc, out = fx.ask(ws, "LRU Cache", kd2)
check("C4 KD of another concept -> BLOCKED by the binding check", (rc, "is not a debt of concept" in out["reason"]), (2, True))
check("C4 nothing written for the refused question", (fx.proj / UALOG).exists(), False)
fx.teach(ws, "Queue")
check("C4 LE of another concept -> BLOCKED", fx.ask(ws, "Queue", le2)[0], 2)
fx.teach(ws, "Queue")
check("C4 unknown CH -> BLOCKED", fx.ask(ws, "Queue", "CH-00000001")[0], 2)
(fx.proj / "docs/learning/concepts").mkdir(parents=True)
(fx.proj / "docs/learning/concepts/CH-00000001.md").write_text("# Concept Pointer\n\nCanonical Name: Queue\n", encoding="utf-8")
fx.teach(ws, "Queue")
check("C4 CH with matching Canonical Name -> bound", fx.ask(ws, "Queue", "CH-00000001")[1].get("subject_ref"), "CH-00000001")
fx.teach(ws, "Stack")
check("C4 CH with other Canonical Name -> BLOCKED", fx.ask(ws, "Stack", "CH-00000001")[0], 2)
rc, out = fx.ask(ws, "lru cache", "-")
check("C4 same name in other form -> AMBIGUOUS, no merge", (rc, "AMBIGUOUS" in out["reason"]), (2, True))
check("C4 second debt for same concept -> existing debt", fx.w("debt", "--session", ws, "--event", le, "--priority", "NOW",
      "--explanation", "x", "--why", "y")[1]["status"], "EXISTING_OPEN")
check("C4 debt from unknown event -> BLOCKED", fx.w("debt", "--session", ws, "--event", "LE-LP-1-01", "--priority", "NOW",
      "--explanation", "x", "--why", "y")[0], 2)
check("C4 one OPEN debt per concept", sum(1 for l in fx.read(QUEUE).splitlines() if "| LRU Cache |" in l), 1)
fx.close()

# Test C5 - session log content guards
fx = Fx(SKILL)
ws = fx.start()
check("C5 owned type cannot be forged", fx.w("event", "--session", ws, "--type", "LEARNER_RESPONSE", "--text", "x")[0], 2)
check("C5 unknown type -> BLOCKED", fx.w("event", "--session", ws, "--type", "CHAT", "--text", "x")[0], 2)
check("C5 secret -> BLOCKED", fx.w("event", "--session", ws, "--type", "ARTIFACT", "--text", "api_key=abcdef123456")[0], 2)
check("C5 large block -> BLOCKED", fx.w("event", "--session", ws, "--type", "ARTIFACT", "--text", "x" * 2001)[0], 2)
fx.close()

# Test C6 - legacy records and P-31
legacy = ("| KD-LP-20261001-01-01 | Old Concept | LE-LP-20261001-01-01 | WU-1 | a | b | NOW | RESOLVED | 2026-10-01 | CH-0000aaaa | LE-LP-20261001-01-01 |\n"
          "| KD-LP-20261001-01-02 | Other   Spacing | LE-LP-20261001-01-02 | WU-1 | a | b | LATER | OPEN | 2026-10-01 | UNASSIGNED | - |")
q = (SKILL / "templates/LEARNING_QUEUE_TEMPLATE.md").read_text(encoding="utf-8")
head = "|---|---|---|---|---|---|---|---|---|---|---|"
q = q.replace(head, head + "\n" + legacy, 1)
fx = Fx(SKILL, queue_text=q)
ws = fx.start()
fx.debt_for(ws)
fx.teach(ws)
ua = fx.ask(ws)[1]["attempt"]
fx.say("user", ANSWER)
fx.assess(ws, ua, "least recently used entry is evicted first")
check("C6 legacy rows byte-identical after writes", all(l in fx.read(QUEUE) for l in legacy.split("\n")), True)
check("C6 verify PASS with legacy LE- RESOLVED row", fx.w("verify")[1]["result"], "PASS")
sys.path.insert(0, str(SKILL / "scripts"))
import sitl_contract as sc  # noqa: E402
c = sc.Contract(SKILL)
st = sc.State(fx.proj, c)
prev = [dict(d) for d in st.debts]
st.set_debt("KD-LP-20261001-01-02", debt_status="RESOLVED", resolution_ref="LE-LP-20261001-01-02")
check("C6 new LE- based resolution -> P-31", "P-31" in c.errors(st.attempts, st.debts, prev), True)
check("C6 existing LE- resolution stays valid", c.errors(st.attempts, [d for d in st.debts if d["debt_id"] != "KD-LP-20261001-01-02"], prev), [])
fx.close()

# Test C7 - writer contract equals the I-1 reference model (differential)
use("phase6", "phase7")
import persist_model as pm  # noqa: E402
P = pm.Protocol(SKILL)


def ua(i, concept, subject, answer, outcome, evidence="e"):
    return {"attempt_id": i, "recorded_at": "-", "concept": concept, "subject_ref": subject, "answer_to": answer, "question": "-",
            "learner_evidence": evidence, "outcome": outcome, "note": "-"}


debts = [{"debt_id": "KD-1", "concept": "A", "debt_status": "OPEN"}, {"debt_id": "KD-2", "concept": "B", "debt_status": "OPEN"}]
sets = {"valid": [ua("U1", "A", "KD-1", "-", "PENDING"), ua("U2", "A", "KD-1", "U1", "DEMONSTRATED")],
        "dup id": [ua("U1", "A", "-", "-", "PENDING"), ua("U1", "A", "-", "-", "PENDING")],
        "bad outcome": [ua("U1", "A", "-", "-", "MAYBE")],
        "kd other concept": [ua("U1", "A", "KD-2", "-", "PENDING")],
        "subject differs": [ua("U1", "A", "KD-1", "-", "PENDING"), ua("U2", "A", "-", "U1", "NOT_DEMONSTRATED")],
        "pending with answer_to": [ua("U1", "A", "-", "-", "PENDING"), ua("U2", "A", "-", "U1", "PENDING")],
        "empty evidence": [ua("U1", "A", "-", "-", "PENDING"), ua("U2", "A", "-", "U1", "DEMONSTRATED", "-")],
        "other concept answer": [ua("U1", "A", "-", "-", "PENDING"), ua("U2", "B", "-", "U1", "DEMONSTRATED")],
        "no question": [ua("U2", "A", "-", "U9", "DEMONSTRATED")]}
check("C7 P-29 writer = reference model", {k: c.attempt_errors(v, debts) for k, v in sets.items()},
      {k: pm.attempt_errors(P, v, debts) for k, v in sets.items()})
check("C7 derived status writer = reference model", [c.understanding(v, "A") for v in sets.values() if "MAYBE" not in str(v)],
      [pm.understanding(P, v, "A") for v in sets.values() if "MAYBE" not in str(v)])

# Test D - abrupt termination and recovery
for point in ("after_journal", "after_file_1", "after_file_2"):
    fx = Fx(SKILL)
    ws = fx.start()
    le, kd = fx.debt_for(ws)
    fx.teach(ws)
    ua_q = fx.ask(ws)[1]["attempt"]
    fx.say("user", ANSWER)
    pre = fx.state_bytes()
    rc, _ = fx.assess(ws, ua_q, "least recently used entry is evicted first", SITL_FAULT=point)
    j = fx.proj / "docs/learning/state/.sitl-journal.json"
    check(f"D {point}: process killed, journal kept", (rc, j.exists()), (97, True))
    check(f"D {point}: authoritative state not yet complete", fx.state_bytes() == pre or debt_row(fx, kd)[7] != "RESOLVED"
          or "| DEMONSTRATED |" not in (fx.read(UALOG) or ""), True)
    rc, out = fx.w("work", "status")
    check(f"D {point}: next command BLOCKED, names the pending transaction (no silent lock break)",
          (rc, "interrupted transaction is pending" in out["reason"]), (2, True))
    rc, out = fx.w("recover", "--break-lock")
    check(f"D {point}: recover rolls forward", (rc, out["journal"], out["result"], j.exists()), (0, "rolled_forward", "PASS", False))
    check(f"D {point}: debt RESOLVED and attempt present", (debt_row(fx, kd)[7], fx.read(UALOG).count("| DEMONSTRATED |")), ("RESOLVED", 1))
    after = fx.snapshot()
    check(f"D {point}: replay is idempotent", (fx.w("recover")[1]["journal"], fx.snapshot() == after), ("none", True))
    check(f"D {point}: retry after recovery is a no-op", fx.assess(ws, ua_q, "least recently used entry is evicted first")[1]["status"],
          "DUPLICATE_NO_OP")
    fx.close()

# Test D2 - recovery conflict, lock, temp files, next command recovers
fx = Fx(SKILL)
ws = fx.start()
fx.w("event", "--session", ws, "--type", "TASK", "--text", "x", SITL_FAULT="after_journal")
logf = fx.proj / f"docs/learning/sessions/{ws}/WORK_SESSION_LOG.md"
logf.write_text(logf.read_text(encoding="utf-8") + "\nmanual edit\n", encoding="utf-8")
rc, out = fx.w("recover", "--break-lock")
check("D2 changed file during interruption -> BLOCKED, journal kept", (rc, "conflict" in out["reason"],
      (fx.proj / "docs/learning/state/.sitl-journal.json").exists()), (2, True, True))
check("D2 other commands refuse while conflict stands", fx.w("work", "status")[0], 2)
fx.close()
fx = Fx(SKILL)
ws = fx.start()
fx.w("event", "--session", ws, "--type", "TASK", "--text", "interrupted step", SITL_FAULT="after_journal")
shutil.rmtree(fx.proj / "docs/learning/state/.sitl-write-lock")  # user removed the stale lock by hand
rc, out = fx.w("event", "--session", ws, "--type", "TASK", "--text", "next step")
check("D2 without lock, next command completes the interrupted write first", (rc, out["recovered"]["journal"], out["event"]), (0, "rolled_forward", "E-0003"))
(fx.proj / "docs/learning/state/.sitl-write-lock").mkdir()
(fx.proj / "docs/learning/state/.sitl-write-lock/LOCK.md").write_text("pid: 1\n", encoding="utf-8")
before = fx.snapshot()
rc, out = fx.w("event", "--session", ws, "--type", "TASK", "--text", "x")
check("D2 held lock -> BLOCKED, nothing written", (rc, "lock" in out["reason"], fx.snapshot() == before), (2, True, True))
check("D2 lock removed only with explicit break-lock", fx.w("recover", "--break-lock")[0], 0)
(fx.proj / "docs/learning/state/QUEUE.sitl-tmp").write_text("partial", encoding="utf-8")
fx.w("recover")
check("D2 leftover temp file removed", (fx.proj / "docs/learning/state/QUEUE.sitl-tmp").exists(), False)
check("D2 unfinished session never reported CLOSED", fx.w("work", "status", cs=CS2)[1]["sessions"][0]["status"], "INTERRUPTED_OR_OTHER_SESSION")
fx.close()

# Test E - Adaptive Learning update
fx = Fx(SKILL)
ws = fx.start()
le, kd = fx.debt_for(ws)
fx.teach(ws)
ua_q = fx.ask(ws)[1]["attempt"]
fx.say("user", "I am not sure, maybe it removes the newest entry.")
fx.assess(ws, ua_q, "maybe it removes the newest entry", "NOT_DEMONSTRATED", "PREDICTION", "--note", "newest vs least recent")
cand = fx.proj / f"docs/learning/sessions/{ws}/ADAPTIVE_LEARNING.candidate.md"
good = ("## Why an LRU cache here\nSource: SESSION (E-0002, E-0005)\nPresentation: CAUSAL_CHAIN\n\nread -> move to front -> evict tail\n\n"
        "## Eviction policies compared\nSource: SUPPLEMENTARY (project file api/cache.py; standard reference)\nPresentation: COMPARISON_MATRIX\n\n"
        "| policy | evicts |\n|---|---|\n| LRU | least recent |\n| LFU | least frequent |\n\n"
        "## Open question\nSource: UNRESOLVED\n\nTTL interaction not discussed.\n")
cand.write_text(good, encoding="utf-8")
check("E note without approval -> BLOCKED", fx.w("note", "--session", ws, "--file", str(cand))[0], 2)
check("E suggest and defer recorded", [fx.w("update", "--session", ws, "--action", a, "--text", "milestone")[0] for a in ("suggest", "defer")], [0, 0])
check("E deferred update still needs approval", fx.w("note", "--session", ws, "--file", str(cand))[0], 2)
rc, out = fx.w("update", "--session", ws, "--action", "approve", "--quote", "Adaptive Learning'i güncelle")
check("E approval not in transcript (e.g. shutdown) -> BLOCKED", (rc, "not credited" in out["reason"]), (2, True))
fx.say("user", "Adaptive Learning'i güncelle, bugünlük kapatıyoruz.", ts="2099-01-03T00:00:00Z")
check("E closeout approval from real user message", fx.w("update", "--session", ws, "--action", "approve", "--closeout",
      "--quote", "Adaptive Learning'i güncelle, bugünlük kapatıyoruz.")[0], 0)
bad = {"missing source": "## A\n\ntext\n", "session without refs": "## A\nSource: SESSION\n\ntext\n",
       "unknown event": "## A\nSource: SESSION (E-0099)\n\ntext\n", "status word": "## A\nSource: UNRESOLVED\n\nLRU is UNDERSTOOD\n",
       "unknown presentation": "## A\nSource: UNRESOLVED\nPresentation: HOLOGRAM\n\nx\n",
       "duplicate section": "## A\nSource: UNRESOLVED\n\nx\n\n## A\nSource: UNRESOLVED\n\ny\n",
       "unknown attempt": "## A\nSource: UNRESOLVED\n\nsee UA-20990101-01\n"}
res = {}
for k, v in bad.items():
    cand.write_text(v, encoding="utf-8")
    res[k] = fx.w("note", "--session", ws, "--file", str(cand))[0]
check("E invalid candidates rejected", res, {k: 2 for k in bad})
cand.write_text(good, encoding="utf-8")
state = fx.state_bytes()
rc, out = fx.w("note", "--session", ws, "--file", str(cand))
doc = fx.read(f"docs/learning/sessions/{ws}/ADAPTIVE_LEARNING.md")
check("E approved note written as revision 1", (rc, out["status"], out["revision"]), (0, "UPDATED", "1"))
check("E note generation leaves authoritative state unchanged", fx.state_bytes(), state)
check("E derived status from authority (NEEDS_REVIEW, debt open)", f"| LRU Cache | NEEDS_REVIEW | {kd} |" in doc, True)
check("E supplementary material labelled", "Source: SUPPLEMENTARY (" in doc, True)
check("E candidate removed after write", cand.exists(), False)
cand.write_text(good, encoding="utf-8")
fx.say("user", "Öğrenme notlarını güncelle.", ts="2099-01-04T00:00:00Z")
fx.w("update", "--session", ws, "--action", "approve", "--quote", "Öğrenme notlarını güncelle.")
check("E same body again -> no-op", fx.w("note", "--session", ws, "--file", str(cand))[1]["status"], "UNCHANGED_NO_OP")
cand.write_text(good + "\n## Next step\nSource: UNRESOLVED\n\nRevisit TTL.\n", encoding="utf-8")
check("E no-op consumed the approval: changed body BLOCKED", fx.w("note", "--session", ws, "--file", str(cand))[0], 2)
fx.say("user", "Update the learning notes.", ts="2099-01-05T00:00:00Z")
fx.w("update", "--session", ws, "--action", "approve", "--quote", "Update the learning notes.")
rc, out = fx.w("note", "--session", ws, "--file", str(cand))
doc = fx.read(f"docs/learning/sessions/{ws}/ADAPTIVE_LEARNING.md")
check("E changed body with approval -> revision 2, no duplicate sections", (out["revision"], doc.count("## Why an LRU cache here")), ("2", 1))
cand.write_text(good + "\n## Another\nSource: UNRESOLVED\n\nx\n", encoding="utf-8")
check("E each revision needs a new approval", fx.w("note", "--session", ws, "--file", str(cand))[0], 2)
check("E closeout stop", fx.w("work", "stop", "--session", ws, "--reason", "closeout")[1]["status"], "CLOSED")
fx.close()

# Test E2 - interrupted note write and presentation policy
fx = Fx(SKILL)
ws = fx.start()
fx.say("user", "Adaptive Learning'i güncelle.")
fx.w("update", "--session", ws, "--action", "approve", "--quote", "Adaptive Learning'i güncelle.")
cand = fx.proj / f"docs/learning/sessions/{ws}/ADAPTIVE_LEARNING.candidate.md"
cand.write_text("## A\nSource: SESSION (E-0001)\n\nx\n", encoding="utf-8")
rc, _ = fx.w("note", "--session", ws, "--file", str(cand), SITL_FAULT="after_journal")
check("E2 interrupted note: not reported complete", (rc, fx.read(f"docs/learning/sessions/{ws}/ADAPTIVE_LEARNING.md")), (97, None))
fx.w("recover", "--break-lock")
check("E2 recovery completes the approved note", "NOTE_UPDATED" in log(fx, ws) and fx.read(f"docs/learning/sessions/{ws}/ADAPTIVE_LEARNING.md") is not None, True)
fx.close()
import sitl_notes as sn  # noqa: E402
pol = sn.Policy(SKILL)
ref = (SKILL / "references/amml/ADAPTIVE_LEARNING_UPDATE.md").read_text(encoding="utf-8")
check("E2 presentation strategies parsed from template", pol.geometries,
      ["FORMULA_DECOMPOSITION", "CONCEPT_MAP", "PIPELINE", "STATE_MACHINE", "DECISION_TREE", "TIMELINE", "COMPARISON_MATRIX",
       "FAULT_TREE", "CAUSAL_CHAIN", "COMPONENT_DIAGRAM", "PROSE"])
check("E2 reference policy table = template strategies", sorted(set(re.findall(r"`([A-Z_]{4,})`", ref.split("## 6. Presentation")[1].split("\n## ")[0]))),
      sorted(pol.geometries))
check("E2 source labels", pol.sources, ["SESSION", "SUPPLEMENTARY", "UNRESOLVED"])

# Independent review R2 regressions: F-01 update authorization, F-02 concept / subject binding, F-03 note consistency
import review_r2  # noqa: E402
review_r2.run(SKILL, check)
import review_final  # noqa: E402
review_final.run(SKILL, check)

# CLS-27 plain-text teaching flow: plan, rule T delivery, reply classification, unanswered questions, history
import plain_text  # noqa: E402
plain_text.run(SKILL, check)

# R3 assessment completeness on CLS-27: repeat guard, self-report, NOT_DEMONSTRATED note, follow-up links, DEFER paths
import assessment_completeness  # noqa: E402
assessment_completeness.run(SKILL, check)
import gap_chains  # noqa: E402
gap_chains.run(SKILL, check)
import nf1_deferral  # noqa: E402
nf1_deferral.run(SKILL, check)
import record_links  # noqa: E402
record_links.run(SKILL, check)

# Extra - final integrity accepts work-session debt origin (X-6)
use("phase3", "phase4", "phase5", "integration")
fx = Fx(SKILL)
ws = fx.start()
le, kd = fx.debt_for(ws)
import final_integrity as fi  # noqa: E402
L = fi.Protocol(SKILL)
check("Extra 07 L-03 resolves work-session LEARNING_EVENT", L.checks["L-03"]["session_events"], True)
fx.close()

report(RESULTS)
