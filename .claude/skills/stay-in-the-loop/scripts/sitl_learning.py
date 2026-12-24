"""Production writer for Work Mode learning state (references/amml/WORK_MODE.md §9).

Usage: python sitl_learning.py <command> --project <ACTIVE_PROJECT_ROOT> [options]
Every command prints one JSON object. Exit 0 = ok, 2 = blocked (nothing written).
"""
import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

import sitl_contract as sc  # noqa: E402
import sitl_notes as sn  # noqa: E402
import sitl_session as ss  # noqa: E402
from sitl_store import Blocked, Lock, commit, now, now_ms, read, recover, sha  # noqa: E402

SKILL = Path(__file__).resolve().parent.parent
SUBJECT = re.compile(r"^(KD-|CH-|LE-)\S+$|^-$|^auto$")
INIT_FILES = ("LEARNING_CONFIG.md", "LEARNING_STATE.md", "COVERAGE_LEDGER.md", "LEARNING_QUEUE.md")  # SKILL.md §9
OWNED = {"ACTIVATED", "RESUMED", "DEACTIVATED", "LEARNING_EVENT", "DEFERRED", "QUESTION", "LEARNER_RESPONSE",
         "ASSESSMENT", "UPDATE_APPROVED", "NOTE_UPDATED", "NOTE_UNCHANGED", "LESSON_PLANNED", "TEACHING", "REPLY"}


def project_root(path):
    """ACTIVE_PROJECT_ROOT (01 §0): git top-level of the given directory, else the directory."""
    p = Path(path).resolve()
    out = subprocess.run(["git", "-C", str(p), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    root = Path(out.stdout.strip()).resolve() if out.returncode == 0 else p
    if (root / "distribution" / "manifest.json").exists() and (root / ".claude/skills/stay-in-the-loop/SKILL.md").exists():
        raise Blocked("this is the skill development repository; project state is not created here (SKILL.md §9)")
    return root


def project_id(root):
    cfg = read(root, "docs/learning/state/LEARNING_CONFIG.md") or ""
    m = re.search(r"^project_id:\s*(\S+)", cfg, re.M)
    return m.group(1) if m else "UNCONFIGURED"


class Ctx:
    """Loaded state of one command: contract, authoritative state, optional session log."""

    def __init__(self, root, ws=None):
        self.root, self.c = root, sc.Contract(SKILL)
        missing = [f for f in INIT_FILES if not (Path(root) / "docs/learning/state" / f).exists()]
        if missing:
            raise Blocked(f"project learning state is not initialized (SKILL.md §9), missing {missing}; "
                          "initialize with the user's approval first")
        self.state = sc.State(root, self.c)
        self.prev_debts = [dict(d) for d in self.state.debts]
        self.ws = ws
        self.log = read(root, ss.rel_log(ws)) if ws else None
        if ws and self.log is None:
            raise Blocked(f"unknown work session {ws}")

    def events(self):
        return ss.events(self.log)

    def links(self):
        """follow_up_of ('-' = unlinked) of every QUESTION event that has it, in all work sessions; this session from its unsaved log."""
        logs = [read(self.root, ss.rel_log(ws)) for ws in sessions(self.root) if ws != self.ws] + [self.log]
        evs = [e for text in logs if text for e in ss.events(text)]
        return {e["attempt"]: e["follow_up_of"] for e in evs if e["type"] == "QUESTION" and e.get("follow_up_of")}

    def add(self, typ, fields, quote=None):
        try:
            self.log, eid = ss.append(self.log, now(), typ, fields, quote)
        except ValueError as e:
            raise Blocked(str(e))
        return eid

    def bound(self, claude_session):
        st, bound = ss.status(self.log)
        if st != "ACTIVE":
            raise Blocked(f"work session {self.ws} is CLOSED")
        if bound != claude_session:
            raise Blocked(f"work session {self.ws} is bound to another Claude session; use 'work resume' after the user asks")

    def check_concept(self, concept):
        known = self.state.known_concepts() | {e["concept"] for e in self.events() if e.get("concept")} if self.log else \
            self.state.known_concepts()
        twins = sorted(k for k in known if sc.norm(k) == sc.norm(concept) and k != concept)
        if twins:
            raise Blocked(f"AMBIGUOUS concept identity: '{concept}' differs only in form from {twins}; use the exact existing name "
                          "or a clearly different concept (no silent merge)")
        err = sc.identity_error(concept, sc.identities(self.root))
        if err:
            raise Blocked(f"{err} (07; no understanding is transferred between identities)")

    def save(self, op, extra=()):
        errs = self.c.errors(self.state.attempts, self.state.debts, self.prev_debts, self.links())
        if errs:
            raise Blocked(f"integrity {errs}: write refused")
        writes = {sc.QUEUE: self.state.queue}
        if self.state.ualog is not None:
            writes[sc.UALOG] = self.state.ualog
        if self.log is not None:
            writes[ss.rel_log(self.ws)] = self.log
        writes.update(dict(extra))
        return commit(self.root, writes, op)


# --- lifecycle ---------------------------------------------------------------------

def sessions(root):
    base = Path(root) / ss.SESSIONS
    return sorted(p.name for p in base.glob("WS-*") if (p / "WORK_SESSION_LOG.md").exists()) if base.exists() else []


def cmd_start(a, root):
    x = Ctx(root)
    for ws in sessions(root):
        st, bound = ss.status(read(root, ss.rel_log(ws)))
        if st == "ACTIVE" and bound == a.claude_session:
            return {"session": ws, "status": "ALREADY_ACTIVE"}
    day = now()[:10].replace("-", "")
    n = 1 + max([int(w.rsplit("-", 1)[1]) for w in sessions(root) if w.startswith(f"WS-{day}-")] or [0])
    ws = f"WS-{day}-{n:02d}"
    tp = ss.transcript_path(a.claude_session)
    x.ws, x.log = ws, (f"# Work Session Log\n\n> Template: `.claude/skills/stay-in-the-loop/templates/WORK_SESSION_LOG_TEMPLATE.md`\n"
                       f"> Role: EVIDENCE + RECOVERY RECORD. Append-only. Anlama statüsü vermez.\n\n"
                       f"session_id: {ws}\nproject_id: {project_id(root)}\ncreated_at: {now()}\n"
                       f"claude_session: {a.claude_session}\ntranscript: {'FOUND' if tp else 'NOT_FOUND'}\n\n## Events\n")
    x.add("ACTIVATED", {"claude_session": a.claude_session, "text": a.text})
    x.save("WORK_START " + ws)
    return {"session": ws, "status": "ACTIVE", "transcript": "FOUND" if tp else "NOT_FOUND"}


def recovery_view(x):
    evs = x.events()
    answered = {a["answer_to"] for a in x.state.attempts}
    pending = [e["attempt"] for e in evs if e["type"] == "QUESTION" and e["attempt"] not in answered]
    concepts = {e["concept"] for e in evs if e.get("concept")}
    debts = [d["debt_id"] for d in x.state.debts if d["debt_status"] == "OPEN" and d["concept"] in concepts]
    plan = open_plan(evs)
    lesson = {k: plan.get(k) for k in ("id", "concept", "domain", "depth", "subject", "probe", "question")} if plan else None
    return {"last_events": [f"{e['id']} {e['type']}" for e in evs[-5:]], "pending_questions": pending, "open_debt": debts,
            "open_lesson": lesson, "note_revisions": len(sn.revisions_of(read(x.root, note_rel(x.ws))))}


def cmd_resume(a, root):
    x = Ctx(root, a.session)
    st, bound = ss.status(x.log)
    if st == "CLOSED":
        raise Blocked(f"{a.session} is CLOSED; start a new work session")
    if bound != a.claude_session:
        x.add("RESUMED", {"claude_session": a.claude_session, "previous_claude_session": bound, "text": a.text})
        x.save("WORK_RESUME " + a.session)
    return dict({"session": a.session, "status": "ACTIVE"}, **recovery_view(x))


def cmd_stop(a, root):
    x = Ctx(root, a.session)
    x.bound(a.claude_session)
    x.add("DEACTIVATED", {"reason": a.reason})
    x.save("WORK_STOP " + a.session)
    return dict({"session": a.session, "status": "CLOSED"}, **recovery_view(x))


def cmd_status(a, root):
    out = []
    for ws in sessions(root):
        st, bound = ss.status(read(root, ss.rel_log(ws)))
        label = st if st == "CLOSED" else ("ACTIVE" if bound == a.claude_session else "INTERRUPTED_OR_OTHER_SESSION")
        out.append({"session": ws, "status": label})
    return {"sessions": out}


# --- events, learning events, debt ------------------------------------------------------

def teaching_vocab():
    """Domain codes (TEACHING_ENGINE §2) and depth labels (§3) that a TEACHING event uses."""
    t = (SKILL / "references/amml/TEACHING_ENGINE.md").read_text(encoding="utf-8")
    section = lambda n: t.split(f"\n## {n}. ", 1)[1].split("\n## ", 1)[0]  # noqa: E731
    return re.findall(r"^\| [^|]+ \| `([A-Z_]+)` \|", section(2), re.M), re.findall(r"^\| (L\d) ", section(3), re.M)


def check_teaching(a):
    """E2 (CLS-27): a lesson plan names its concept, domain and depth.

    Structure only, not teaching quality. Its TEACHING record says the lesson ended a turn and the learner wrote
    afterwards (rule T); it is never evidence of understanding.
    """
    domains, depths = teaching_vocab()
    if not a.concept or a.domain not in domains or a.depth not in depths:
        raise Blocked(f"a lesson needs --concept, --domain one of {domains} and --depth one of {depths} "
                      "(TEACHING_ENGINE §2, §3); its record is delivery evidence, not proof of understanding")


def cmd_event(a, root):
    if a.type in OWNED:
        raise Blocked(f"{a.type} is written only by its own command")
    x = Ctx(root, a.session)
    x.bound(a.claude_session)
    if a.type not in ss.event_types(SKILL):
        raise Blocked(f"unknown event type {a.type}")
    if a.concept:
        x.check_concept(a.concept)
    eid = x.add(a.type, {"concept": a.concept, "domain": a.domain, "ref": a.ref, "text": a.text})
    x.save(f"EVENT {a.session} {eid}")
    return {"event": eid}


def cmd_learn_event(a, root):
    x = Ctx(root, a.session)
    x.bound(a.claude_session)
    x.check_concept(a.concept)
    n = 1 + sum(1 for e in x.events() if e["type"] == "LEARNING_EVENT")
    le = f"LE-{a.session}-{n:02d}"
    eid = x.add("LEARNING_EVENT", {"event_id": le, "concept": a.concept, "domain": a.domain, "text": a.text})
    x.save(f"LEARN_EVENT {le}")
    return {"event": eid, "event_id": le}


def cmd_debt(a, root):
    x = Ctx(root, a.session)
    x.bound(a.claude_session)
    ev = next((e for e in x.events() if e["type"] == "LEARNING_EVENT" and e["event_id"] == a.event), None)
    if ev is None:
        raise Blocked(f"{a.event} is not a learning event of {a.session} (07 E-07)")
    same = [d for d in x.state.debts if d["concept"] == ev["concept"] and d["debt_status"] == "OPEN"]
    if same:
        eid = x.add("DEFERRED", {"concept": ev["concept"], "debt": same[0]["debt_id"], "reason": a.reason, "text": "existing open debt"})
        x.save(f"DEBT_EXISTING {same[0]['debt_id']}")
        return {"debt": same[0]["debt_id"], "status": "EXISTING_OPEN", "event": eid}
    n = 1 + sum(1 for d in x.state.debts if d["debt_id"].startswith(f"KD-{a.session}-"))
    kd = f"KD-{a.session}-{n:02d}"
    x.state.add_debt({"debt_id": kd, "concept": ev["concept"], "originating_event_id": a.event, "work_unit_ids": a.work_unit,
                      "one_sentence_explanation": a.explanation, "why_it_matters": a.why, "priority": a.priority,
                      "debt_status": "OPEN", "created_at": now()[:10], "concept_home": "UNASSIGNED", "resolution_ref": "-"})
    eid = x.add("DEFERRED", {"concept": ev["concept"], "debt": kd, "reason": a.reason})
    x.save(f"DEBT {kd}")
    return {"debt": kd, "status": "OPEN", "event": eid}


# --- question and assessment -------------------------------------------------------------

def bind_subject(x, concept, subject):
    """Resolve and check the subject_ref of a new question (I-1 binding + non-KD binding)."""
    open_kd = [d["debt_id"] for d in x.state.debts if d["concept"] == concept and d["debt_status"] == "OPEN"]
    if subject == "auto":
        subject = open_kd[0] if len(open_kd) == 1 else "-"
    if subject.startswith("KD-"):
        d = next((d for d in x.state.debts if d["debt_id"] == subject), None)
        if not d or d["concept"] != concept:
            raise Blocked(f"{subject} is not a debt of concept '{concept}' (07 P-29)")
    elif open_kd:
        raise Blocked(f"concept '{concept}' has OPEN debt {open_kd}; bind the question to it (07 P-30)")
    if subject.startswith("CH-"):
        ident = sc.identities(x.root).get(subject)
        if not ident or ident["status"] == "MERGED" or ident["name"] != concept:
            raise Blocked(f"{subject} is not an ACTIVE concept identity named '{concept}'")
    if subject.startswith("LE-"):
        ses = [e for e in x.events() if e.get("event_id") == subject]
        passes = Path(x.root) / "docs/learning/passes"
        in_pass = any(f"### {subject} " in f.read_text(encoding="utf-8") for f in passes.glob("*/LEARNING_PASS.md")) if passes.exists() else False
        linked = in_pass and not ses and sc.event_concepts(x.root, x.state.debts, subject) == {concept}
        if not ((ses and ses[0]["concept"] == concept) or linked):
            raise Blocked(f"{subject} is not a learning event of '{concept}': no authoritative record (queue §B, Concept Home, "
                          "graph) links it to this concept alone")
    return subject


def next_attempt(x):
    day = now()[:10].replace("-", "")
    n = 1 + max([int(r["attempt_id"].rsplit("-", 1)[1]) for r in x.state.attempts if r["attempt_id"].startswith(f"UA-{day}-")] or [0])
    return f"UA-{day}-{n:02d}"


REPLY_KINDS = ("ANSWER", "DEFER", "CLARIFY", "UNRELATED", "SELF_REPORT")  # TEACHING_ENGINE §7.1; INTERRUPT is never a learner message
EVIDENCE_MIN = 40  # characters of a lesson's delivery excerpt after whitespace normalization (TEACHING_ENGINE §6.1)


def open_plan(evs):
    """The last LESSON_PLANNED of the session if no TEACHING or QUESTION records its delivery; earlier ones are superseded."""
    plans = [e for e in evs if e["type"] == "LESSON_PLANNED"]
    done = {e.get("lesson") for e in evs if e["type"] in ("TEACHING", "QUESTION")}
    return plans[-1] if plans and plans[-1]["id"] not in done else None


def recorded_messages(x):
    """Assistant message ids already recorded as delivered, in every work session of the project (fork / replay guard)."""
    logs = [x.log] + [read(x.root, ss.rel_log(ws)) for ws in sessions(x.root) if ws != x.ws]
    return {e["message"] for t in logs for e in ss.events(t) if e["type"] in ("TEACHING", "QUESTION") and e.get("message")}


def delivered(x, plan, items):
    """(reason, response) of rule T for a plan (sitl_session.delivery) plus the project-wide message id guard."""
    why, r, _ = ss.delivery(items, plan["planned_at"], plan.get("question"), lesson=plan.get("probe") != "yes",
                            evidence=plan.get("evidence"))
    if why == "OK" and r["id"] in recorded_messages(x):
        why = "MESSAGE_ALREADY_RECORDED"
    return why, r


def settle(x, items):
    """Record the open plan's delivery (TEACHING, QUESTION, PENDING row) if rule T holds. Returns (plan id, reason, attempt)."""
    plan = open_plan(x.events())
    if plan is None:
        return None, None, None
    why, r = delivered(x, plan, items)
    if why != "OK":
        return plan["id"], why, None
    src = {"lesson": plan["id"], "message": r["id"], "delivered_at": r["ts"], "claude_session": ss.status(x.log)[1],
           "delivery": "RULE_T", "follow_up_of": plan.get("follow_up_of")}
    if plan.get("probe") != "yes":
        x.add("TEACHING", dict({k: plan.get(k) for k in ("concept", "domain", "depth", "text", "evidence")}, **src))
    ua = None
    if plan.get("question"):
        src["follow_up_of"] = src.get("follow_up_of") or "-"  # explicit: an unlinked question closes no gap (TEACHING_ENGINE §8.5)
        ua = next_attempt(x)
        x.state.add_attempt({"attempt_id": ua, "recorded_at": now(), "concept": plan["concept"], "subject_ref": plan["subject"],
                             "answer_to": "-", "question": plan["question"], "learner_evidence": "-", "outcome": "PENDING",
                             "note": "-"})
        x.add("QUESTION", dict({"attempt": ua, "concept": plan["concept"], "subject": plan["subject"], "domain": plan.get("domain"),
                                "probe": plan.get("probe"), "text": plan["question"]}, **src))
    return plan["id"], "DELIVERED", ua


def check_follow_up(x, concept, ref):
    """R3 D-A: --follow-up names a question of the concept answered NOT_DEMONSTRATED whose gap is open (TEACHING_ENGINE §8.5)."""
    rows = x.state.attempts
    q = next((r for r in rows if r["attempt_id"] == ref), None)
    if q is None:
        raise Blocked(f"--follow-up {ref} is not a question in UNDERSTANDING_LOG")
    if q["answer_to"] != "-":
        raise Blocked(f"--follow-up {ref} is an assessment row; name the question it answered ({q['answer_to']})")
    if q["concept"] != concept:
        raise Blocked(f"--follow-up {ref} is a question of another concept ('{q['concept']}')")
    answers = [i for i, r in enumerate(rows) if r["answer_to"] == ref]
    if not answers:
        raise Blocked(f"--follow-up {ref} is still PENDING; a follow-up repairs an answer assessed NOT_DEMONSTRATED")
    if rows[answers[0]]["outcome"] != "NOT_DEMONSTRATED":
        raise Blocked(f"--follow-up {ref} was assessed DEMONSTRATED; a follow-up repairs a NOT_DEMONSTRATED answer")
    if ref not in sc.open_gaps(rows, concept, x.links()):
        raise Blocked(f"--follow-up {ref}: its gap was superseded by a DEMONSTRATED answer in its own follow-up chain; "
                      "name an open gap")


def cmd_teach(a, root):
    """Plan the lesson and question that end this turn (CLS-27). Not a TEACHING record: delivery is settled by respond."""
    x = Ctx(root, a.session)
    x.bound(a.claude_session)
    if a.probe and not (a.concept and a.question):
        raise Blocked("a probe needs --concept and --question")
    if a.follow_up and (a.probe or not a.question):
        raise Blocked("--follow-up is only for a lesson with a new question; not with --probe or a lesson-only plan (TEACHING_ENGINE §8.5)")
    if not a.probe:
        check_teaching(a)
    evidence = ss._norm(a.evidence or "")
    if a.probe and evidence:
        raise Blocked("a probe has no lesson; --evidence is only for a lesson")
    if not a.probe and len(evidence) < EVIDENCE_MIN:
        raise Blocked(f"a lesson needs --evidence: a verbatim excerpt of at least {EVIDENCE_MIN} characters of the lesson text "
                      "you send before the question; delivery is recorded only if it is in that message")
    x.check_concept(a.concept)
    status = x.c.understanding(x.state.attempts, a.concept, x.links())
    understood = status == "UNDERSTOOD"
    if a.probe and not understood:
        raise Blocked(f"--probe is only for an UNDERSTOOD concept; teach '{a.concept}' with a lesson")
    if a.question and understood and not a.probe:
        raise Blocked(f"'{a.concept}' is UNDERSTOOD; ask again only on the learner's request or as an optional probe (--probe)")
    subject = None
    if a.question:
        if not SUBJECT.match(a.subject or "auto"):
            raise Blocked("subject must be KD-..., CH-..., LE-..., - or auto")
        subject = bind_subject(x, a.concept, a.subject or "auto")
        asked = [r["attempt_id"] for r in x.state.attempts
                 if r["concept"] == a.concept and r["answer_to"] == "-" and plain(r["question"]) == plain(a.question)]
        if asked:
            raise Blocked(f"this question was already asked as {asked}; a reassessment asks a new question about the missing "
                          "requirement, and an open question is restated after a lesson-only repair (TEACHING_ENGINE §8.4-§8.6)")
        if a.follow_up:
            check_follow_up(x, a.concept, a.follow_up)
        elif status == "NEEDS_REVIEW":
            raise Blocked(f"'{a.concept}' is NEEDS_REVIEW: a new question needs --follow-up UA-... naming the question whose "
                          "NOT_DEMONSTRATED answer it repairs (TEACHING_ENGINE §8.5)")
    prev = open_plan(x.events())
    if prev:
        try:
            why = delivered(x, prev, ss.items_of(ss.status(x.log)[1]))[0]
        except ValueError:
            why = "NO_TRANSCRIPT"
        if why == "OK":
            raise Blocked(f"lesson {prev['id']} was delivered and the learner wrote after it; record that message with respond first")
    eid = x.add("LESSON_PLANNED", {"concept": a.concept, "domain": a.domain, "depth": a.depth, "subject": subject,
                                   "probe": "yes" if a.probe else None, "question": a.question, "text": a.text,
                                   "evidence": evidence or None, "follow_up_of": a.follow_up, "planned_at": now_ms()})
    x.save(f"TEACH {a.session} {eid}")
    return {"lesson": eid, "subject_ref": subject, "superseded": prev["id"] if prev else None,
            "next": "end this turn with the lesson and the exact question as the final message; no tool call after it"}


def anchor(e):
    """Delivery time of a TEACHING / QUESTION event; a QUESTION written before CLS-27 counts from its record time."""
    return e.get("delivered_at") or (e["at"] if e["type"] == "QUESTION" else None)


def cmd_respond(a, root):
    """Classify one learner message (TEACHING_ENGINE §7.1). Settles the open plan's delivery first, in the same save."""
    x = Ctx(root, a.session)
    x.bound(a.claude_session)
    if a.kind not in REPLY_KINDS:
        raise Blocked(f"--kind must be one of {list(REPLY_KINDS)}; an interrupt or system line is not a learner message")
    try:
        items = ss.items_of(ss.status(x.log)[1])
    except ValueError as e:
        raise Blocked(str(e))
    plan, state, ua = settle(x, items)
    evs = x.events()
    anchors = [anchor(e) for e in evs if e["type"] in ("TEACHING", "QUESTION") and anchor(e)]
    if not anchors:
        raise Blocked(f"no delivered lesson or question in work session {a.session}"
                      + (f"; lesson {plan} is not delivered: {state}" if plan else ""))
    since = max(anchors, key=ss.when)
    done = {e["message"] for e in evs if e["type"] == "REPLY"}
    try:
        m = ss.find_learner([i for i in items if i.get("uuid") not in done], a.quote or "", since, exact=True)
    except ValueError:
        raise Blocked("quote is not in an unclassified learner message sent after the latest delivered lesson"
                      + (f"; lesson {plan} is not delivered: {state}" if state not in (None, "DELIVERED") else ""))
    eid = x.add("REPLY", {"kind": a.kind, "message": m["uuid"], "transcript_at": m["sent"]})
    x.save(f"RESPOND {a.session} {eid}")
    left = [i["text"][:80] for i in items if i["k"] == "learner" and i["uuid"] not in done | {m["uuid"]}
            and ss.when(i["sent"]) >= ss.when(since)]
    return {"event": eid, "kind": a.kind, "lesson": plan, "delivery": state, "attempt": ua,
            "pending_questions": recovery_view(x)["pending_questions"], "unclassified": left}


def fold(text):
    """Turkish-aware case fold (R3 D-F): Unicode case folding, dotless ı as i, combining dot U+0307 removed."""
    return text.casefold().replace("ı", "i").replace("\u0307", "")


def plain(text):
    """Text compared by words only: case (fold), spacing and punctuation ignored."""
    return " ".join(re.sub(r"[^\w\s]|_", " ", fold(text)).split())


def self_report_only(c, quote):
    """The quote only reports understanding (UNDERSTANDING_LOG Evidence phrases); both sides folded the same way."""
    words, said = plain(quote).split(), {plain(s) for s in c.self_report}
    return not words or " ".join(words) in said or all(w in {t for s in said for t in s.split()} for w in words)


def cmd_assess(a, root):
    x = Ctx(root, a.session)
    x.bound(a.claude_session)
    rid = a.request_id or sha(f"{a.answer_to}|{a.outcome}|{a.quote}")[:16]
    done = next((e for e in x.events() if e["type"] == "ASSESSMENT" and e.get("request_id") == rid), None)
    if done:
        return {"attempt": done["attempt"], "status": "DUPLICATE_NO_OP"}
    q = next((r for r in x.state.attempts if r["attempt_id"] == a.answer_to), None)
    if not q or q["outcome"] != "PENDING":
        raise Blocked(f"{a.answer_to} is not a PENDING question")
    qe = next((e for e in x.events() if e["type"] == "QUESTION" and e.get("attempt") == a.answer_to), None)
    if qe is None:
        raise Blocked(f"{a.answer_to} is not a question of work session {a.session}; its answer is assessed in its own context")
    x.check_concept(q["concept"])
    prior = [r["attempt_id"] for r in x.state.attempts if r["answer_to"] == a.answer_to]
    if prior:
        raise Blocked(f"{a.answer_to} is already assessed by {prior}; ask a new question for a reassessment")
    if a.outcome not in ("DEMONSTRATED", "NOT_DEMONSTRATED"):
        raise Blocked("outcome must be DEMONSTRATED or NOT_DEMONSTRATED")
    kinds = re.findall(r"^\| `([A-Z_]+)` \|", (SKILL / "templates/WORK_SESSION_LOG_TEMPLATE.md").read_text(encoding="utf-8")
                       .split("## Evidence kinds", 1)[1].split("\n## ", 1)[0], re.M)
    if a.kind not in kinds:
        raise Blocked(f"evidence kind must be one of {kinds}")
    if not a.summary.strip():
        raise Blocked("learner_evidence summary is empty")
    claude = ss.status(x.log)[1]
    try:  # CLS-27: anchored on the lesson's delivery; a question recorded before CLS-27 on its record time
        m = ss.find_learner(ss.items_of(claude), a.quote, qe.get("delivered_at") or q["recorded_at"], exact="delivered_at" in qe)
    except ValueError as e:
        raise Blocked(f"learner evidence not credited: {e}")
    ts = m["sent"]
    if not any(e["type"] == "REPLY" and e["message"] == m["uuid"] and e["kind"] == "ANSWER" for e in x.events()):
        raise Blocked("only a learner message classified as ANSWER is assessed (TEACHING_ENGINE §7.1); "
                      "record it with respond --kind ANSWER first. DEFER, CLARIFY, UNRELATED and SELF_REPORT messages are never assessed")
    if self_report_only(x.c, a.quote):
        raise Blocked("self-report is not an answer: no assessment is written and the question stays open "
                      "(TEACHING_ENGINE §8.5)")
    if a.outcome == "DEMONSTRATED" and ss.copied_from_assistant(claude, a.quote):
        raise Blocked("the answer is a copy of assistant text; it is not learner evidence")
    if a.outcome == "NOT_DEMONSTRATED" and not (a.note or "").strip():
        raise Blocked("NOT_DEMONSTRATED needs --note naming the missing or incorrect essential requirement (TEACHING_ENGINE §8.5)")
    ua = next_attempt(x)
    row = {"attempt_id": ua, "recorded_at": now(), "concept": q["concept"], "subject_ref": q["subject_ref"],
           "answer_to": a.answer_to, "question": "-", "learner_evidence": a.summary, "outcome": a.outcome, "note": a.note or "-"}
    status = x.c.understanding(x.state.attempts + [row], q["concept"], x.links())
    later = [d["debt_id"] for d in x.state.debts if d["concept"] == q["concept"] and d["debt_status"] == "OPEN"]
    if status == "UNDERSTOOD" and later and not q["subject_ref"].startswith("KD-"):  # NF-1: deferred after the question
        row["subject_ref"] = later[0]
    x.state.add_attempt(row)
    resolved = None
    d = next((d for d in x.state.debts if d["debt_id"] == row["subject_ref"]), None)
    if status == "UNDERSTOOD" and d and d["debt_status"] == "OPEN":  # option (ii): the debt waits for the last open gap
        x.state.set_debt(d["debt_id"], debt_status="RESOLVED", resolution_ref=ua)
        resolved = d["debt_id"]
    r = x.add("LEARNER_RESPONSE", {"answer_to": a.answer_to, "concept": q["concept"], "transcript_at": ts, "message": m["uuid"]},
              a.quote)
    eid = x.add("ASSESSMENT", {"attempt": ua, "answer_to": a.answer_to, "concept": q["concept"], "outcome": a.outcome,
                               "kind": a.kind, "response": r, "resolved_debt": resolved, "request_id": rid, "note": a.note})
    x.save(f"ASSESS {ua}")
    return {"attempt": ua, "outcome": a.outcome, "status": status, "resolved_debt": resolved, "event": eid}


# --- adaptive learning update -----------------------------------------------------------

def note_rel(ws):
    return f"{ss.SESSIONS}/{ws}/ADAPTIVE_LEARNING.md"


DONE = ("NOTE_UPDATED", "NOTE_UNCHANGED")  # a completed update request; consumes its approval
UPDATE_FLOW = ("UPDATE_SUGGESTED", "UPDATE_DEFERRED", "UPDATE_APPROVED") + DONE


def approval_message(x, quote):
    """(timestamp, class) of the user message that approves an update (ADAPTIVE_LEARNING_UPDATE §2), else Blocked."""
    evs = x.events()
    used = [e["transcript_at"] for e in evs if e["type"] == "UPDATE_APPROVED"]
    after = max([evs[0]["at"]] + [e["at"] for e in evs if e["type"] in DONE] + used)
    try:
        ts, text = ss.learner_message(ss.status(x.log)[1], quote or "", after, strict=after in used)
    except ValueError as e:
        raise Blocked(f"update approval not credited (an approval counts once, after the last revision): {e}")
    flow = [e for e in evs if e["type"] in UPDATE_FLOW]
    open_suggestion = bool(flow) and flow[-1]["type"] == "UPDATE_SUGGESTED" and ts[:19] >= flow[-1]["at"][:19]
    kind = sn.Approval(SKILL).classify(text, open_suggestion)
    if kind == "REFUSAL":
        raise Blocked("the user's message refuses or defers the update; it is not an approval (ADAPTIVE_LEARNING_UPDATE §2); "
                      "record it with --action defer")
    if kind == "AMBIGUOUS":
        raise Blocked("the user's message is not an explicit update request; ask once for an explicit confirmation such as "
                      "\"Adaptive Learning'i güncelle\" (ADAPTIVE_LEARNING_UPDATE §2)")
    return ts, kind


def still_approved(x, approval):
    """Blocked if a learner message sent since the approval refuses or defers (§2 Refusal), or the transcript is unavailable."""
    ask = "ask once for an explicit confirmation (ADAPTIVE_LEARNING_UPDATE §2)"
    try:
        later = ss.learner_messages_since(ss.status(x.log)[1], approval["transcript_at"])
    except ValueError as e:
        raise Blocked(f"the approval cannot be re-checked before writing ({e}); {ask}")
    cls = sn.Approval(SKILL)
    if any(cls.classify(text, False) == "REFUSAL" for _, text in later):
        raise Blocked(f"a user message after the approval refuses or defers the update; the approval is not used; {ask}")


def cmd_update(a, root):
    x = Ctx(root, a.session)
    x.bound(a.claude_session)
    if a.action not in ("suggest", "defer", "approve"):
        raise Blocked("action must be suggest, defer or approve")
    if a.action in ("suggest", "defer"):
        eid = x.add("UPDATE_SUGGESTED" if a.action == "suggest" else "UPDATE_DEFERRED", {"text": a.text})
    else:
        ts, kind = approval_message(x, a.quote)
        closeout = a.closeout or kind == "CLOSEOUT"
        eid = x.add("UPDATE_APPROVED", {"transcript_at": ts, "approval_kind": kind, "closeout": "yes" if closeout else None,
                                        "text": a.text}, a.quote)
    x.save(f"UPDATE_{a.action.upper()} {a.session}")
    return {"event": eid}


def cmd_note(a, root):
    x = Ctx(root, a.session)
    x.bound(a.claude_session)
    evs = x.events()
    last = max([e["id"] for e in evs if e["type"] in DONE] or [""])
    approvals = [e for e in evs if e["type"] == "UPDATE_APPROVED" and e["id"] > last]
    if not approvals:
        raise Blocked("no user approval for an Adaptive Learning update since the last completed update (UPDATE_APPROVED)")
    if any(e["type"] == "UPDATE_DEFERRED" and e["id"] > approvals[-1]["id"] for e in evs):
        raise Blocked("the approval was superseded: the user deferred the update afterwards (UPDATE_DEFERRED); a new approval is needed")
    still_approved(x, approvals[-1])
    body = Path(a.file).read_text(encoding="utf-8")
    pol = sn.Policy(SKILL)
    errs = sn.validate(pol, body, evs, {r["attempt_id"] for r in x.state.attempts})
    if errs:
        raise Blocked(f"candidate rejected: {errs}")
    existing = read(root, note_rel(a.session))
    status_table = sn.derived_status(x.c, x.state, sn.session_concepts(evs), x.links())
    change = sn.change_of(existing, body, status_table)
    revs = sn.revisions_of(existing)
    if change is None:  # same body and derived status / debt: no revision, but the request is complete
        eid = x.add("NOTE_UNCHANGED", {"revision": str(len(revs)), "approval": approvals[-1]["id"], "body_sha256": sha(body.strip())[:16]})
        x.save(f"NOTE_UNCHANGED {a.session}")
        return {"status": "UNCHANGED_NO_OP", "revision": len(revs), "event": eid}
    revs.append({"revision": str(len(revs) + 1), "at": now(), "approval": approvals[-1]["id"], "sha": sha(body.strip())[:16],
                 "change": change})
    text = sn.compose(a.session, project_id(root), body, status_table, revs)
    eid = x.add("NOTE_UPDATED", {"revision": revs[-1]["revision"], "approval": approvals[-1]["id"], "body_sha256": revs[-1]["sha"],
                                 "change": change})
    errs = x.c.errors(x.state.attempts, x.state.debts, x.prev_debts, x.links())
    if errs:
        raise Blocked(f"integrity {errs}: write refused")
    commit(root, {note_rel(a.session): text, ss.rel_log(a.session): x.log}, f"NOTE {a.session}")
    cand = Path(a.file).resolve()
    if cand.parent == (Path(root) / ss.SESSIONS / a.session).resolve() and cand.name.endswith(".candidate.md"):
        cand.unlink()
    return {"status": "UPDATED", "revision": revs[-1]["revision"], "event": eid, "path": note_rel(a.session)}


# --- recovery and verification ---------------------------------------------------------

def cmd_verify(a, root):
    x = Ctx(root)
    errs = x.c.errors(x.state.attempts, x.state.debts, x.state.debts, x.links())
    bad = []
    types = set(ss.event_types(SKILL))
    seen = set()
    for ws in sessions(root):
        evs = ss.events(read(root, ss.rel_log(ws)))
        msgs = [(e["type"], e["message"]) for e in evs if e["type"] in ("TEACHING", "QUESTION") and e.get("message")]
        if [e["id"] for e in evs] != [f"E-{i:04d}" for i in range(1, len(evs) + 1)] or any(e["type"] not in types for e in evs) \
                or seen & set(msgs) or len(set(msgs)) != len(msgs):
            bad.append(ws)
        seen |= set(msgs)
    return {"integrity": errs, "session_log_errors": bad, "result": "PASS" if not errs and not bad else "FAIL"}


COMMANDS = {"work start": cmd_start, "work resume": cmd_resume, "work stop": cmd_stop, "work status": cmd_status,
            "event": cmd_event, "learn-event": cmd_learn_event, "debt": cmd_debt, "teach": cmd_teach,
            "respond": cmd_respond, "assess": cmd_assess,
            "update": cmd_update, "note": cmd_note, "verify": cmd_verify}


def parser():
    p = argparse.ArgumentParser(prog="sitl_learning.py")
    p.add_argument("command", nargs="+")
    p.add_argument("--project", required=True)
    for opt in ("claude-session", "session", "text", "reason", "type", "concept", "domain", "depth", "ref", "event", "work-unit",
                "explanation", "why", "priority", "subject", "question", "answer-to", "outcome", "kind", "quote", "summary",
                "note", "request-id", "file", "action", "evidence", "follow-up"):
        p.add_argument("--" + opt, default=None)
    p.add_argument("--probe", action="store_true")
    p.add_argument("--closeout", action="store_true")
    p.add_argument("--break-lock", action="store_true")
    return p


def main(argv=None):
    a = parser().parse_args(argv)
    for k in ("text", "reason", "work_unit"):
        setattr(a, k, getattr(a, k) if getattr(a, k) is not None else "-")
    name = " ".join(a.command)
    try:
        root = project_root(a.project)
        if name == "recover":
            if a.break_lock:
                lock = root / "docs/learning/state/.sitl-write-lock"
                for f in lock.glob("*"):
                    f.unlink()
                lock.rmdir() if lock.exists() else None
            with Lock(root, "RECOVER"):
                out = recover(root)
            out.update(cmd_verify(a, root))
        elif name in COMMANDS:
            with Lock(root, name.upper()):
                rec = recover(root)
                out = COMMANDS[name](a, root)
                if rec["journal"] != "none":
                    out["recovered"] = rec
        else:
            raise Blocked(f"unknown command '{name}'")
    except Blocked as e:
        print(json.dumps({"result": "BLOCKED", "reason": str(e)}, ensure_ascii=False))
        return 2
    print(json.dumps(dict({"result": "OK"}, **out), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
