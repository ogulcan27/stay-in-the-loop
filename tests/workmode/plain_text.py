"""CLS-27 plain-text teaching flow: lesson plan, rule T delivery, response classification, unanswered questions.

The writer checks structure, order and provenance. It does not judge what a learner message means: that is Claude's
classification (TEACHING_ENGINE §7.1), measured in runtime scenarios, not here.
"""
import re
import time

from wm_fixture import ANSWER, CS, CS2, LESSON, QUESTION, WAIT, Fx, now_ms

UALOG = "docs/learning/state/UNDERSTANDING_LOG.md"
CS3 = "cccccccc-1111-2222-3333-444444444444"
INTERRUPT = {"type": "user", "uuid": "i-1", "interruptedMessageId": "msg_x", "rowSource": "harness",
             "message": {"role": "user", "content": [{"type": "text", "text": "[Request interrupted by user]"}]}}
TOOL_INTERRUPT = {"type": "user", "uuid": "i-2", "rowSource": "harness",
                  "message": {"role": "user", "content": [{"type": "text", "text": "[Request interrupted by user for tool use]"}]}}
NOTIFY = {"type": "user", "uuid": "s-1", "promptSource": "system", "turnOrigin": "task_notification",
          "message": {"role": "user", "content": "Background task finished: the least recently used entry is evicted first"}}
META = {"type": "user", "uuid": "m-1", "isMeta": True, "message": {"role": "user", "content": "meta: least recently used goes first"}}


def log(fx, ws):
    return fx.read(f"docs/learning/sessions/{ws}/WORK_SESSION_LOG.md")


def count(fx, ws, typ):
    return log(fx, ws).count(f" · {typ}\n")


def run(SKILL, check):
    for test in (plan, delivery, evidence, system_lines, fork, classification, several_messages, anchor, unanswered, history, contract):
        test(SKILL, check)


def plan(SKILL, check):
    """P: teach writes only a plan (structure checked); TEACHING, QUESTION, REPLY are owned; probe rules."""
    fx = Fx(SKILL)
    ws = fx.start()
    T = ("teach", "--session", ws, "--text", "lesson", "--question", QUESTION)
    bad = {"no concept": ("--domain", "THEORY", "--depth", "L1"), "no domain": ("--concept", "Option", "--depth", "L1"),
           "no depth": ("--concept", "Option", "--domain", "THEORY"),
           "unknown domain": ("--concept", "Option", "--domain", "FINANCE", "--depth", "L1"),
           "unknown depth": ("--concept", "Option", "--domain", "THEORY", "--depth", "L5")}
    before = fx.snapshot()
    check("P1 plan without concept, domain or valid depth -> BLOCKED", {k: fx.w(*T, *v)[0] for k, v in bad.items()}, {k: 2 for k in bad})
    owned = ("TEACHING", "LESSON_PLANNED", "REPLY", "QUESTION")
    check("P1 TEACHING, LESSON_PLANNED, REPLY, QUESTION cannot be written with event",
          {t: fx.w("event", "--session", ws, "--type", t, "--concept", "Option", "--domain", "THEORY", "--depth", "L1", "--text", "x")[0]
           for t in owned}, {t: 2 for t in owned})
    check("P1 the ask command no longer exists", fx.w("ask", "--session", ws, "--concept", "Option", "--subject", "-", "--question", "Q")[0], 2)
    check("P1 refused writes change nothing", fx.snapshot(), before)
    state = fx.state_bytes()
    rc, out = fx.teach(ws, "Option", "THEORY", "L0")
    check("P1 plan recorded (depth, question, planned_at), no TEACHING or QUESTION",
          (rc, "depth: L0" in log(fx, ws), "planned_at: " in log(fx, ws), count(fx, ws, "LESSON_PLANNED"), count(fx, ws, "TEACHING"),
           count(fx, ws, "QUESTION")), (0, True, True, 1, 0, 0))
    check("P1 a plan is not evidence: state files unchanged", fx.state_bytes(), state)
    rc, out = fx.teach(ws, "option", refused=True)
    check("P1 plan concept identity checked (form-only twin -> AMBIGUOUS)", "AMBIGUOUS" in out.get("reason", ""), True)
    rc, out = fx.teach(ws, "Payoff", "THEORY", "L1", "--probe", refused=True)
    check("P1 --probe on a concept that is not UNDERSTOOD -> BLOCKED", "only for an UNDERSTOOD concept" in out.get("reason", ""), True)
    ua = fx.ask(ws, "Option", "-")[1]["attempt"]
    fx.say("user", "It is a right but not an obligation to buy at a fixed price.")
    check("P1 learner evidence, not the plan or TEACHING, gives UNDERSTOOD",
          fx.assess(ws, ua, "a right but not an obligation to buy at a fixed price")[1].get("status"), "UNDERSTOOD")
    check("P1 UNDERSTOOD concept: new question without --probe -> BLOCKED", fx.teach(ws, "Option", "THEORY", "L1", refused=True)[0], 2)
    rc, recap = fx.teach(ws, "Option", "THEORY", "L1", question=None)
    check("P1 UNDERSTOOD concept: lesson without question (recap) accepted", rc, 0)
    rc, out = fx.w("teach", "--session", ws, "--concept", "Option", "--question", "What does the holder risk?", "--probe")
    check("P1 UNDERSTOOD concept: probe needs no lesson fields; supersedes the undelivered recap", (rc, out.get("superseded")), (0, recap["lesson"]))
    teaching = count(fx, ws, "TEACHING")
    fx.say("assistant", "What does the holder risk?")
    fx.say("user", "Only the premium paid.")
    rc, out = fx.respond(ws, "Only the premium paid.")
    check("P1 probe delivered: QUESTION and PENDING row, no TEACHING (no lesson)",
          (rc, out.get("delivery"), count(fx, ws, "TEACHING") - teaching, bool(out.get("attempt"))), (0, "DELIVERED", 0, True))
    check("P1 refused fixture teach raises (no hidden teaching outcome)", raises(lambda: fx.teach(ws, "Swap", "FINANCE")), True)
    check("P1 verify PASS", fx.w("verify")[1]["result"], "PASS")
    fx.close()


def raises(fn):
    try:
        fn()
    except AssertionError:
        return True
    return False


def queued_early(fx):
    fx.raw({"type": "queue-operation", "operation": "enqueue", "content": ANSWER, "timestamp": now_ms()})
    fx.lesson()
    fx.say("user", ANSWER, promptSource="queued")


NOT_DELIVERED = {
    "lesson sent before any response (respond in the planning turn)": (lambda fx: fx.say("user", ANSWER), "NOT_SENT"),
    "tool call in the lesson response": (lambda fx: (fx.lesson(tools=1), fx.say("assistant", "done"), fx.say("user", ANSWER)),
                                         "TURN_DID_NOT_END_WITH_IT"),
    "lesson cut off (no end_turn), interrupt": (lambda fx: (fx.lesson(stop=None), fx.raw(INTERRUPT), fx.say("user", ANSWER)),
                                                "TURN_DID_NOT_END_WITH_IT"),
    "question not verbatim in the final message": (lambda fx: (fx.lesson(question="Why is it evicted?"), fx.say("user", ANSWER)),
                                                   "QUESTION_NOT_IN_IT"),
    "no lesson text before the question": (lambda fx: (fx.say("assistant", QUESTION), fx.say("user", ANSWER)), "NO_LESSON_BEFORE_QUESTION"),
    "no learner message yet": (lambda fx: fx.lesson(), "NO_LEARNER_MESSAGE_YET"),
    "interrupt line directly after the lesson": (lambda fx: (fx.lesson(), fx.raw(INTERRUPT), fx.say("user", ANSWER)),
                                                 "NOT_FOLLOWED_BY_A_LEARNER_MESSAGE"),
    "system notification answered before the learner wrote": (
        lambda fx: (fx.lesson(), fx.raw(NOTIFY), fx.say("assistant", "Noted."), fx.say("user", ANSWER)), "NOT_FOLLOWED_BY_A_LEARNER_MESSAGE"),
    "message sent while the lesson was still streaming (queued)": (queued_early, "MESSAGE_SENT_BEFORE_IT_WAS_COMPLETE"),
}


def delivery(SKILL, check):
    """T: rule T settles a plan once; anything else writes nothing."""
    fx = Fx(SKILL)
    ws = fx.start()
    fx.teach(ws)
    r = fx.lesson()
    fx.say("user", ANSWER)
    rc, out = fx.respond(ws, ANSWER)
    check("T1 lesson + question ended the turn, learner wrote after it -> TEACHING, QUESTION, PENDING row in one save",
          (rc, out.get("delivery"), count(fx, ws, "TEACHING"), count(fx, ws, "QUESTION"), "| PENDING |" in (fx.read(UALOG) or "")),
          (0, "DELIVERED", 1, 1, True))
    check("T1 records name the lesson message, its transcript time and the evidence basis",
          (f"message: {r['message']['id']}" in log(fx, ws), f"delivered_at: {r['timestamp']}" in log(fx, ws), "delivery: RULE_T" in log(fx, ws)),
          (True, True, True))
    later = []
    for text in ("And one more thought.", "Also: hot keys stay."):
        fx.say("user", text)
        later.append(fx.respond(ws, text, "UNRELATED")[1].get("delivery"))
    check("T1 later learner messages never duplicate the delivery records (no open plan after delivery)",
          (count(fx, ws, "TEACHING"), count(fx, ws, "QUESTION"), later), (1, 1, [None, None]))
    fx.teach(ws, "Queue")
    fx.lesson()
    fx.say("user", "FIFO order.")
    rc, out = fx.teach(ws, "Stack", refused=True)
    check("T1 new plan while the previous lesson is delivered but its reply unrecorded -> BLOCKED", "respond first" in out.get("reason", ""), True)
    fx.close()
    fx = Fx(SKILL)
    ws = fx.start()
    fx.teach(ws)
    fx.lesson()
    for e in ({"type": "user", "isCompactSummary": True, "message": {"role": "user", "content": "summary"}},
              {"type": "user", "rowSource": "local", "message": {"role": "user", "content": "<command-name>/compact</command-name>"}}):
        fx.raw(e)
    fx.say("user", ANSWER)
    check("T1 /compact rows between the lesson and the reply (same Claude session resumed) -> delivered",
          fx.respond(ws, ANSWER)[1].get("delivery"), "DELIVERED")
    fx.close()
    res, why = {}, {}
    for name, (make, reason) in NOT_DELIVERED.items():
        fx = Fx(SKILL)
        ws = fx.start()
        fx.teach(ws)
        make(fx)
        before = fx.snapshot()
        rc, out = fx.respond(ws, ANSWER)
        res[name], why[name] = (rc, fx.snapshot() == before), reason in out.get("reason", "")
        fx.close()
    check("T2 rule T not met -> respond BLOCKED, nothing written", res, {k: (2, True) for k in NOT_DELIVERED})
    check("T2 the refusal names the rule T condition", why, {k: True for k in NOT_DELIVERED})


def system_lines(SKILL, check):
    """T3 (acceptance 1): interrupts, notifications and meta rows are never learner messages."""
    fx = Fx(SKILL)
    ws = fx.start()
    ua = fx.ask(ws, "LRU Cache", "-")[1]["attempt"]
    for e in (INTERRUPT, TOOL_INTERRUPT, NOTIFY, META, {"type": "user", "uuid": "i-3", "message": {"role": "user", "content": "[Request interrupted by user]"}}):
        fx.raw(e)
    state = fx.state_bytes()
    quotes = ("[Request interrupted by user]", "[Request interrupted by user for tool use]", "Background task finished", "meta: least recently")
    check("T3 interrupt (with and without metadata), notification and meta rows: respond and assess BLOCKED",
          {q: (fx.respond(ws, q)[0], fx.assess(ws, ua, q, classify=False)[0], fx.assess(ws, ua, q, "NOT_DEMONSTRATED")[0]) for q in quotes},
          {q: (2, 2, 2) for q in quotes})
    check("T3 nothing written; the question stays PENDING", (fx.state_bytes() == state, "| PENDING |" in fx.read(UALOG)), (True, True))
    fx.say("user", "Still thinking about it.")
    snap = fx.snapshot()
    check("T3 respond refuses the kind INTERRUPT and unknown kinds on an unclassified message; nothing written",
          ([fx.respond(ws, "Still thinking about it.", k)[0] for k in ("INTERRUPT", "ANSWERED")], fx.snapshot() == snap),
          ([2, 2], True))
    check("T3 the same message is accepted with a valid kind", fx.respond(ws, "Still thinking about it.", "DEFER")[0], 0)
    fx.say("user", "<pasted_content>notes</pasted_content> The least recently used key is evicted.")
    check("T3 a typed message that starts with a tag is a learner message (metadata, not the '<' text rule)",
          fx.respond(ws, "The least recently used key is evicted.")[0], 0)
    fx.close()


def fork(SKILL, check):
    """T4 (acceptance 6): forked sessions copy message ids, uuids and times; nothing is recorded twice."""
    fx = Fx(SKILL)
    ws = fx.start()
    fx.teach(ws)
    r = fx.lesson()
    fx.say("user", ANSWER)
    ua = fx.respond(ws, ANSWER)[1]["attempt"]
    src = fx.cfg / "projects/p" / f"{CS}.jsonl"
    (fx.cfg / "projects/p" / f"{CS3}.jsonl").write_text(src.read_text(encoding="utf-8"), encoding="utf-8")  # --fork-session copy
    fx.w("work", "resume", "--session", ws, cs=CS3)
    check("T4 fork: the copied reply cannot be classified again", fx.respond(ws, ANSWER, cs=CS3)[0], 2)
    A = ("assess", "--session", ws, "--answer-to", ua, "--outcome", "DEMONSTRATED", "--kind", "EXPLANATION", "--summary", "s")
    check("T4 fork: the copied answer (classified ANSWER once) is assessed once, never twice",
          (fx.w(*A, "--quote", "least recently used", cs=CS3)[0], fx.w(*A, "--quote", "least recently used entry", cs=CS3)[0],
           log(fx, ws).count(" · ASSESSMENT\n")), (0, 2, 1))
    check("T4 fork: the copied lesson is not recorded again", (count(fx, ws, "TEACHING"), count(fx, ws, "QUESTION")), (1, 1))
    ws2 = fx.start(cs=CS2)
    fx.teach(ws2, "Queue", cs=CS2)
    fx.say("assistant", r["message"]["content"][0]["text"], cs=CS2, **{"message": dict(r["message"])})  # same message id, later time
    fx.say("user", ANSWER, cs=CS2)
    rc, out = fx.respond(ws2, ANSWER, cs=CS2)
    check("T4 a response whose message id is recorded in another work session -> not delivered (project-wide id guard)",
          (rc, "MESSAGE_ALREADY_RECORDED" in out.get("reason", "")), (2, True))
    p = fx.proj / f"docs/learning/sessions/{ws2}/WORK_SESSION_LOG.md"
    p.write_text(p.read_text(encoding="utf-8") + f"\n### E-0003 · 2026-12-18T00:00:00Z · TEACHING\nconcept: Queue\nmessage: {r['message']['id']}\n",
                 encoding="utf-8", newline="\n")
    check("T4 verify FAIL on a duplicated lesson message id across sessions", fx.w("verify")[1]["result"], "FAIL")
    fx.close()


def classification(SKILL, check):
    """T5 (acceptance 3, 4): only ANSWER reaches assessment; DEFER, CLARIFY, UNRELATED never change status."""
    fx = Fx(SKILL)
    ws = fx.start()
    le, kd = fx.debt_for(ws)
    fx.teach(ws)
    fx.lesson()
    clarify = "What do you mean by recently used?"
    fx.say("user", clarify)
    rc, out = fx.respond(ws, clarify, "CLARIFY")
    ua = out.get("attempt")
    check("T5 a CLARIFY first message still settles delivery", (rc, out.get("delivery"), bool(ua)), (0, "DELIVERED", True))
    state = fx.state_bytes()
    check("T5 CLARIFY message is never assessed (either outcome)",
          [fx.assess(ws, ua, clarify, o, classify=False)[0] for o in ("DEMONSTRATED", "NOT_DEMONSTRATED")], [2, 2])
    check("T5 a message is classified once", fx.respond(ws, clarify, "ANSWER")[0], 2)
    fx.say("assistant", f"Recently used means last read or written.\n\n{QUESTION}")
    fx.say("user", "Bilmiyorum, sonra bakarım.")
    check("T5 DEFER recorded", fx.respond(ws, "Bilmiyorum", "DEFER")[0], 0)
    check("T5 DEFER message is never assessed", fx.assess(ws, ua, "Bilmiyorum", classify=False)[0], 2)
    fx.say("user", "Can you also check the build?")
    check("T5 UNRELATED recorded", fx.respond(ws, "check the build", "UNRELATED")[0], 0)
    check("T5 DEFER, CLARIFY, UNRELATED change no state file: question PENDING, debt OPEN", fx.state_bytes(), state)
    fx.say("user", "It is the one used least recently, I guess")
    check("T5 assess of an unclassified message -> BLOCKED", fx.assess(ws, ua, "used least recently, I guess", classify=False)[0], 2)
    rc, out = fx.assess(ws, ua, "used least recently, I guess", "NOT_DEMONSTRATED", "REASONING", "--note", "why bounded memory missing")
    check("T5 incomplete answer recorded NOT_DEMONSTRATED -> NEEDS_REVIEW, debt OPEN (no automatic UNDERSTOOD)",
          (rc, out.get("status"), f"| {kd} |" in fx.read("docs/learning/state/LEARNING_QUEUE.md") and "| OPEN |" in fx.read("docs/learning/state/LEARNING_QUEUE.md")),
          (0, "NEEDS_REVIEW", True))
    check("T5 the assessed question cannot be assessed again", fx.assess(ws, ua, "used least recently")[0], 2)
    fx.close()


def several_messages(SKILL, check):
    """T6 (acceptance 7): several learner messages, typed and queued, are each classified once; none is lost."""
    fx = Fx(SKILL)
    ws = fx.start()
    fx.teach(ws)
    fx.lesson()
    msgs = ("First: it is about recency.", "Second: the oldest access goes first.", "Third: so memory stays bounded.")
    fx.say("user", msgs[0])
    fx.attach("queued_command", prompt=msgs[1])  # sent while Claude was working on the first
    sent_at = now_ms()
    fx.raw({"type": "queue-operation", "operation": "enqueue", "content": msgs[2], "timestamp": sent_at})
    fx.say("assistant", "Working on it.")
    fx.say("user", msgs[2], promptSource="queued")  # dequeued later; send time = enqueue record
    out = [fx.respond(ws, m, k)[1] for m, k in zip(msgs, ("ANSWER", "DEFER", "ANSWER"))]
    check("T6 each respond lists the learner messages still unclassified", [len(o.get("unclassified", [])) for o in out], [2, 1, 0])
    check("T6 three messages, three REPLY events, one delivery", (count(fx, ws, "REPLY"), count(fx, ws, "TEACHING"), count(fx, ws, "QUESTION")),
          (3, 1, 1))
    rc, a = fx.assess(ws, out[0]["attempt"], msgs[2], classify=False)
    sent = re.search(r"transcript_at: (\S+)\nmessage: u-\d+\nquote:\n> Third", log(fx, ws))
    check("T6 queued answer assessed with its send time (enqueue record), not its dequeue time",
          (rc, sent.group(1) if sent else None), (0, sent_at))
    fx.close()


def anchor(SKILL, check):
    """T7 (acceptance 2): assessment anchored on the lesson's delivery, never on the QUESTION record time."""
    fx = Fx(SKILL)
    ws = fx.start()
    fx.teach(ws)
    fx.lesson()
    fx.say("user", ANSWER)  # sent before any QUESTION record exists (Phase 5 R1)
    time.sleep(1.1)  # the QUESTION record (second resolution) falls in a later second than the answer
    ua = fx.respond(ws, ANSWER)[1]["attempt"]
    rc, out = fx.assess(ws, ua, "least recently used entry is evicted first", classify=False)
    check("T7 answer sent after delivery but before the QUESTION record -> credited (R1 fixed)", (rc, out.get("status")), (0, "UNDERSTOOD"))
    fx.say("user", "Write-ahead means the log is written before the data file.")
    fx.respond(ws, "Write-ahead means", "UNRELATED")
    fx.teach(ws, "Write-Ahead Log", "THEORY", "L1")
    fx.lesson()
    fx.say("user", WAIT)
    ua2 = fx.respond(ws, WAIT, "DEFER")[1]["attempt"]
    rc, out = fx.assess(ws, ua2, "the log is written before the data file", classify=False)
    check("T7 a message sent before this lesson was delivered cannot answer it", (rc, "sent after the question" in out.get("reason", "")), (2, True))
    fx.close()


def fields(fx, ws, typ):
    """Fields of every event of a type in the session log, in order."""
    blocks = [b.split("\n") for b in log(fx, ws).split("\n### ")[1:]]
    return [dict(l.split(": ", 1) for l in b[1:] if re.match(r"^[a-z_]+: ", l)) for b in blocks if b[0].endswith(f" · {typ}")]


def plan_with(fx, ws, evidence, cs=CS, question=QUESTION):
    """teach with an explicit --evidence value (None: argument left out)."""
    ev = () if evidence is None else ("--evidence", evidence)
    return fx.w("teach", "--session", ws, "--concept", "LRU Cache", "--domain", "ENGINEERING", "--depth", "L1",
                "--text", "lesson summary", *ev, "--question", question, cs=cs)


def tool_output(text):
    """A tool result entry (user role, tool_result content): never learner text, never the delivered lesson."""
    return {"type": "user", "uuid": "tr-1", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": "t0", "content": [{"type": "text", "text": text}]}]}}


OTHER = "Lesson: a FIFO queue removes the oldest entry first, whatever was read since."
NOT_MATCHED = {  # transcript after a plan whose evidence is LESSON -> reason; nothing may be written
    "different lesson delivered": (lambda fx: fx.say("assistant", f"{OTHER}\n\n{QUESTION}"), "EVIDENCE_NOT_IN_LESSON"),
    "excerpt only after the question": (lambda fx: fx.say("assistant", f"Short intro first.\n\n{QUESTION}\n\n{LESSON}"),
                                        "EVIDENCE_NOT_IN_LESSON"),
    "excerpt case changed (no case folding)": (lambda fx: fx.say("assistant", f"{LESSON.upper()}\n\n{QUESTION}"), "EVIDENCE_NOT_IN_LESSON"),
    "incomplete lesson (excerpt cut short, turn ended)": (lambda fx: fx.say("assistant", f"{LESSON[:50]}\n\n{QUESTION}"),
                                                          "EVIDENCE_NOT_IN_LESSON"),
    "excerpt in an earlier response of the turn (mid-turn text), not in the final one": (
        lambda fx: (fx.say("assistant", f"{OTHER}\n\n{QUESTION}")), "EVIDENCE_NOT_IN_LESSON"),
    "excerpt only in a tool output": (lambda fx: (fx.raw(tool_output(LESSON)), fx.say("assistant", f"{OTHER}\n\n{QUESTION}")),
                                      "EVIDENCE_NOT_IN_LESSON"),
    "excerpt only in another Claude session's transcript": (
        lambda fx: (fx.say("assistant", f"{LESSON}\n\n{QUESTION}", cs=CS2), fx.say("assistant", f"{OTHER}\n\n{QUESTION}")),
        "EVIDENCE_NOT_IN_LESSON"),
    "excerpt delivered but interrupted (no end_turn)": (lambda fx: (fx.lesson(stop=None), fx.raw(INTERRUPT)), "TURN_DID_NOT_END_WITH_IT"),
    "excerpt in a response that also called a tool": (lambda fx: (fx.lesson(tools=1), fx.say("assistant", "done")), "TURN_DID_NOT_END_WITH_IT"),
}


def evidence(SKILL, check):
    """E (review finding): TEACHING names a verbatim excerpt of the lesson that the delivered response carries before the question."""
    fx = Fx(SKILL)
    ws = fx.start()
    before = fx.snapshot()
    short = LESSON[:39]
    res = {k: plan_with(fx, ws, v)[0] for k, v in {"missing": None, "empty": "", "whitespace only": " \n\t ", "39 characters": short,
                                                   "39 characters padded with whitespace": f"   {short}\n\n  "}.items()}
    check("E2 lesson plan without --evidence, empty, blank or under 40 characters -> BLOCKED", res, {k: 2 for k in res})
    check("E2 the refusal names --evidence and the minimum", "--evidence" in plan_with(fx, ws, None)[1].get("reason", "") and
          "40 characters" in plan_with(fx, ws, "")[1].get("reason", ""), True)
    check("E2 refused plans write nothing", fx.snapshot(), before)
    check("E1 40 characters accepted (minimum, after whitespace normalization)", plan_with(fx, ws, "  " + LESSON[:40] + "\n ")[0], 0)
    rc, out = plan_with(fx, ws, "Lesson: an LRU cache\n\n   evicts the entry used least recently,\tstep by step.")
    check("E1 plan with evidence (other whitespace) supersedes the earlier plan; evidence stored normalized",
          (rc, fields(fx, ws, "LESSON_PLANNED")[-1].get("evidence")), (0, LESSON))
    r = fx.lesson()
    fx.say("user", ANSWER)
    rc, out = fx.respond(ws, ANSWER)
    t = fields(fx, ws, "TEACHING")
    check("E1 excerpt in the turn-ending response before the question -> TEACHING, QUESTION, PENDING",
          (rc, out.get("delivery"), len(t), count(fx, ws, "QUESTION"), "| PENDING |" in fx.read(UALOG)), (0, "DELIVERED", 1, 1, True))
    check("E1 TEACHING keeps the verified excerpt apart from the model-authored summary, with its message",
          (t[0].get("evidence"), t[0].get("text"), t[0].get("message")), (LESSON, "lesson summary", r["message"]["id"]))
    fx.close()
    res, why = {}, {}
    for name, (make, reason) in NOT_MATCHED.items():
        fx = Fx(SKILL)
        ws = fx.start()
        if name.startswith("excerpt in an earlier response"):
            fx.say("assistant", LESSON, tools=1)  # written before the plan, in the same turn
        fx.teach(ws)
        make(fx)
        fx.say("user", ANSWER)
        snap = fx.snapshot()
        rc, out = fx.respond(ws, ANSWER)
        res[name], why[name] = (rc, fx.snapshot() == snap), reason in out.get("reason", "")
        fx.close()
    check("E3-E6 excerpt not in the qualifying response before the question -> respond BLOCKED; no TEACHING, QUESTION or PENDING",
          res, {k: (2, True) for k in NOT_MATCHED})
    check("E3-E6 the refusal names the reason", why, {k: True for k in NOT_MATCHED})
    fx = Fx(SKILL)
    ws = fx.start()
    fx.teach(ws)
    p = fx.proj / f"docs/learning/sessions/{ws}/WORK_SESSION_LOG.md"
    p.write_text(re.sub(r"\nevidence: [^\n]*", "", p.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")  # a plan from before
    fx.lesson()
    fx.say("user", ANSWER)
    snap = fx.snapshot()
    rc, out = fx.respond(ws, ANSWER)
    check("E2 open plan without evidence (written before this change) -> never TEACHING; nothing written",
          (rc, "NO_DELIVERY_EVIDENCE" in out.get("reason", ""), fx.snapshot() == snap), (2, True, True))
    fx.close()
    fx = Fx(SKILL)
    ws = fx.start()
    rc, out = fx.w("teach", "--session", ws, "--concept", "Option", "--domain", "THEORY", "--depth", "L1", "--evidence", LESSON,
                   "--question", "Q?", "--probe")
    check("E7 probe with --evidence -> BLOCKED (a probe has no lesson)", (rc, "probe has no lesson" in out.get("reason", "")), (2, True))
    fx.close()
    fx = Fx(SKILL)
    ws = fx.start()
    fx.teach(ws)
    fx.say("assistant", f"{OTHER}\n\n{QUESTION}")  # wrong lesson; the CLI is then closed
    rc, out = fx.w("work", "resume", "--session", ws, cs=CS2)
    check("E8 undelivered plan (excerpt not matched) stays open across resume", (rc, (out.get("open_lesson") or {}).get("id")), (0, "E-0002"))
    fx.teach(ws, cs=CS2)
    fx.lesson(cs=CS2)
    fx.say("user", ANSWER, cs=CS2)
    rc, out = fx.respond(ws, ANSWER, cs=CS2)
    check("E8 re-taught with the excerpt in the new CLI -> delivered once", (rc, out.get("delivery"), count(fx, ws, "TEACHING")), (0, "DELIVERED", 1))
    for text in ("One more thing.", "And another."):
        fx.say("user", text, cs=CS2)
        fx.respond(ws, text, "UNRELATED", cs=CS2)
    check("E8 later messages never duplicate TEACHING, QUESTION or the PENDING row",
          (count(fx, ws, "TEACHING"), count(fx, ws, "QUESTION"), fx.read(UALOG).count("| PENDING |")), (1, 1, 1))
    check("E8 verify PASS", fx.w("verify")[1]["result"], "PASS")
    fx.close()


def unanswered(SKILL, check):
    """U (acceptance 5): a lesson nobody answered survives resume, across days, without false or duplicate records."""
    fx = Fx(SKILL)
    ws = fx.start()
    fx.teach(ws, "Bloom Filter", "THEORY", "L1")
    fx.lesson()  # the CLI is closed: no learner message ever follows
    state = fx.state_bytes()
    p = fx.proj / f"docs/learning/sessions/{ws}/WORK_SESSION_LOG.md"
    p.write_text(re.sub(r"(planned_at: )\d{4}-\d\d-\d\d", r"\g<1>2026-12-01", p.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
    rc, out = fx.w("work", "resume", "--session", ws, cs=CS2)
    lesson = out.get("open_lesson") or {}
    check("U1 unanswered lesson from an earlier day survives resume: open_lesson with concept, depth and question",
          (rc, lesson.get("id"), lesson.get("concept"), lesson.get("depth"), lesson.get("question")), (0, "E-0002", "Bloom Filter", "L1", QUESTION))
    check("U1 no TEACHING, QUESTION or PENDING row for it", (count(fx, ws, "TEACHING"), count(fx, ws, "QUESTION"), fx.state_bytes() == state),
          (0, 0, True))
    hook = fx.hook({"session_id": CS2})[1]
    check("U1 the hook reminder lists the open lesson", "E-0002 (lesson, delivery not recorded" in hook, True)
    fx.say("user", ANSWER, cs=CS2)
    check("U1 answer in the new CLI to a lesson shown only in the old one -> BLOCKED, nothing written",
          (fx.respond(ws, ANSWER, cs=CS2)[0], count(fx, ws, "TEACHING")), (2, 0))
    rc, out = fx.teach(ws, "Bloom Filter", "THEORY", "L1", cs=CS2)
    check("U1 re-teaching in the new CLI supersedes the open plan", out.get("superseded"), "E-0002")
    fx.lesson(cs=CS2)
    fx.say("user", "Bits can collide, so it may say yes wrongly but never no wrongly.", cs=CS2)
    rc, out = fx.respond(ws, "Bits can collide", cs=CS2)
    check("U1 re-taught lesson delivered once: one TEACHING, one QUESTION, one PENDING row",
          (rc, count(fx, ws, "TEACHING"), count(fx, ws, "QUESTION"), fx.read(UALOG).count("| PENDING |")), (0, 1, 1, 1))
    check("U1 verify PASS", fx.w("verify")[1]["result"], "PASS")
    fx.close()
    fx = Fx(SKILL)
    ws = fx.start()
    ua = fx.ask(ws)[1]["attempt"]  # delivered, deferred
    rc, out = fx.w("work", "resume", "--session", ws, cs=CS2)
    check("U2 delivered, deferred question survives resume (pending_questions, hook)",
          (rc, out.get("pending_questions"), ua in fx.hook({"session_id": CS2})[1], out.get("open_lesson")), (0, [ua], True, None))
    fx.say("user", ANSWER, cs=CS2)
    fx.respond(ws, ANSWER, cs=CS2)
    rc, out = fx.w("assess", "--session", ws, "--answer-to", ua, "--outcome", "DEMONSTRATED", "--kind", "EXPLANATION",
                   "--quote", "least recently used entry is evicted first", "--summary", "s", cs=CS2)
    check("U2 answered later in the new CLI -> assessed", (rc, out.get("status")), (0, "UNDERSTOOD"))
    fx.close()


def history(SKILL, check):
    """H (acceptance 8): records written before this change stay byte for byte and stay answerable."""
    fx = Fx(SKILL)
    ws = fx.start()
    ua = fx.ask(ws)[1]["attempt"]
    fx.legacy(ws)
    p = fx.proj / f"docs/learning/sessions/{ws}/WORK_SESSION_LOG.md"
    p.write_text(p.read_text(encoding="utf-8") + "\n### E-0006 · 2026-12-15T10:00:00Z · TEACHING\nconcept: risk-neutral-valuation\n"
                 "domain: THEORY\ntext: technical summary in a report\n", encoding="utf-8", newline="\n")
    old = log(fx, ws)
    check("H1 historical fixture: QUESTION without delivery fields, legacy TEACHING without depth",
          ("delivered_at" in old, " · LESSON_PLANNED" in old, "| PENDING |" in fx.read(UALOG)), (False, False, True))
    fx.say("user", ANSWER)
    check("H1 legacy PENDING question: respond ANSWER anchored on its record time", fx.respond(ws, ANSWER)[0], 0)
    rc, out = fx.assess(ws, ua, "least recently used entry is evicted first", classify=False)
    check("H1 legacy PENDING question still assessed", (rc, out.get("status")), (0, "UNDERSTOOD"))
    check("H1 every earlier byte of the log is kept (append-only)", log(fx, ws).startswith(old), True)
    check("H1 verify PASS", fx.w("verify")[1]["result"], "PASS")
    fx.close()
    fx = Fx(SKILL)
    ws = fx.start()
    p = fx.proj / f"docs/learning/sessions/{ws}/WORK_SESSION_LOG.md"
    block = "\n### E-0002 · 2026-12-15T10:00:00Z · TEACHING\nconcept: risk-neutral-valuation\ndomain: THEORY\ntext: summary in a report\n"
    p.write_text(p.read_text(encoding="utf-8") + block, encoding="utf-8", newline="\n")
    fx.say("user", ANSWER)
    rc, out = fx.respond(ws, ANSWER)
    check("H2 legacy TEACHING (no depth, no delivery) is not a delivered lesson: respond BLOCKED", (rc, "no delivered lesson" in out.get("reason", "")), (2, True))
    fx.teach(ws, "risk-neutral-valuation", "THEORY", "L1")
    check("H2 legacy TEACHING kept byte for byte after new writes; verify PASS", (block in log(fx, ws), fx.w("verify")[1]["result"]), (True, "PASS"))
    fx.close()


def contract(SKILL, check):
    """C12: the instructions describe the same flow the writer enforces."""
    te = (SKILL / "references/amml/TEACHING_ENGINE.md").read_text(encoding="utf-8")
    wm = (SKILL / "references/amml/WORK_MODE.md").read_text(encoding="utf-8")
    tp = (SKILL / "templates/WORK_SESSION_LOG_TEMPLATE.md").read_text(encoding="utf-8")
    check("C12 TEACHING_ENGINE: teach before the final message, lesson and question end the turn, no tool after it",
          ("`teach`" in te, "turu bitiren son mesaj" in te, "sonrasında tool çağrısı yok" in te, "`ask`" in te), (True, True, True, False))
    check("C12 TEACHING_ENGINE: five reply kinds; only ANSWER is assessed; INTERRUPT never evidence",
          all(f"`{k}`" in te for k in ("ANSWER", "DEFER", "CLARIFY", "UNRELATED", "INTERRUPT")) and "Yalnız `ANSWER` değerlendirilir" in te, True)
    check("C12 TEACHING_ENGINE: evidence basis stated, not proof of reading",
          ("okuduğunun veya gördüğünün kanıtı değildir" in te, "Öğrenme kanıtı hiç değildir" in te), (True, True))
    check("C12 WORK_MODE: teach, respond and assess rows; open lesson on resume; no ask",
          ("| `teach` |" in wm, "| `respond` |" in wm, "open_lesson" in wm, "`ask`" in wm), (True, True, True, False))
    check("C12 --evidence documented: TEACHING_ENGINE step 2 and rule T, WORK_MODE rows and rule T, template TEACHING field; content only",
          ("--evidence \"<dersten aynen alıntı>\"" in te, "en az 40 karakter" in te, "`--evidence` parçası aynı cevapta" in te,
           "Bu yalnız içerik eşleşmesidir" in te, "| `teach` | `--session --concept --domain --depth --text --evidence" in wm,
           "`--evidence` parçası aynı cevapta sorudan önce aynen" in wm,
           re.search(r"^\| `TEACHING` \|.*`evidence` \(planlanan alıntı", tp, re.M) is not None),
          (True,) * 7)
    check("C12 template: LESSON_PLANNED and REPLY types; TEACHING and QUESTION written by respond",
          ("| `LESSON_PLANNED` |" in tp, "| `REPLY` |" in tp, re.search(r"^\| `TEACHING` \|.*\| `respond` \|$", tp, re.M) is not None,
           re.search(r"^\| `QUESTION` \|.*\| `respond` \|$", tp, re.M) is not None), (True, True, True, True))
