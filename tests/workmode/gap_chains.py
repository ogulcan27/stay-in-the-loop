"""R3 remediation (F1-F5): independent learning-gap chains (option ii) and the documentation contracts.

A NOT_DEMONSTRATED answer opens a gap. A gap closes only by a DEMONSTRATED answer in its own follow-up chain
(follow_up_of, directly or through a follow-up of a follow-up). Another gap's follow-up, an independent question or a probe
never closes it. The concept stays NEEDS_REVIEW while any gap is open, and a bound OPEN debt closes only when the concept
becomes UNDERSTOOD. A new unlinked question is recorded with follow_up_of '-' and closes no gap. Only old records, whose
QUESTION has no such field, keep the old rule: a DEMONSTRATED answer to a question asked after the gap was assessed closes it.
"""
import sys
from pathlib import Path

from assessment_completeness import (ANS_A, ANS_B, CONCEPT, FOLLOW_UPS, GAPS, Q_A, Q_B, WAIT, ask, assess, fields, plan,
                                     queue_status, reason, say_answer)
from wm_fixture import CS2, LESSON, Fx

FU_A, FU_B = FOLLOW_UPS
EVENTS = ("LESSON_PLANNED", "TEACHING", "QUESTION")
OTHER = "Which key is at the front after get a?"


def links_of(fx, ws):
    return [[f.get("follow_up_of") for f in fields(fx, ws, t)] for t in EVENTS]


def verify(fx):
    return fx.w("verify")[1].get("result")


def two_gaps(fx, ws):
    """DA-T5 setup: A and B delivered before either is answered; both answered NOT_DEMONSTRATED (independent gaps)."""
    ua1 = ask(fx, ws, Q_A, WAIT, kind="DEFER")[1]["attempt"]
    ua2 = ask(fx, ws, Q_B, "Later, please.", kind="DEFER")[1]["attempt"]
    say_answer(fx, ws, ANS_A)
    assess(fx, ws, ua1, ANS_A, "NOT_DEMONSTRATED", "a read marks the key recent", "--note", GAPS[0])
    say_answer(fx, ws, ANS_B)
    assess(fx, ws, ua2, ANS_B, "NOT_DEMONSTRATED", "front is least recent", "--note", GAPS[1])
    return ua1, ua2


def demonstrate(fx, ws, question, reply, quote, ref):
    """A follow-up of ref, answered and assessed DEMONSTRATED. Returns (follow-up attempt, assess result)."""
    f = ask(fx, ws, question, reply, "--follow-up", ref)[1]["attempt"]
    return f, assess(fx, ws, f, quote, "DEMONSTRATED", "names the evicted key")


def independent_gaps(skill, check):
    """GC-T1: the review sequence. A's follow-up closes only A; B keeps its own reference and is followed up."""
    fx = Fx(skill)
    ws = fx.start()
    ua1, ua2 = two_gaps(fx, ws)
    f1, (rc, out) = demonstrate(fx, ws, FU_A, "The order stays a, b, c, so a goes first.", "a goes first", ua1)
    check("GC-T1 A's follow-up DEMONSTRATED closes only A's chain: the concept stays NEEDS_REVIEW", (rc, out.get("status")),
          (0, "NEEDS_REVIEW"))
    before = fx.snapshot()
    rc, out = plan(fx, ws, OTHER, "--follow-up", ua1)
    check("GC-T1 A's closed gap is no follow-up target (superseded); nothing written", (rc, "superseded" in reason(out),
          fx.snapshot() == before), (2, True, True))
    f2, (rc, out) = demonstrate(fx, ws, FU_B, "a would still be at the front and get evicted.", "a would still be at the front", ua2)
    check("GC-T1 B's follow-up accepted with B's original question reference", f2 != "-", True)
    check("GC-T1 follow_up_of on LESSON_PLANNED, TEACHING, QUESTION: A's follow-up names A, B's names B", links_of(fx, ws),
          [[None, None, ua1, ua2]] * 2 + [["-", "-", ua1, ua2]])
    check("GC-T1 B's follow-up DEMONSTRATED closes the last gap: UNDERSTOOD; verify PASS", (rc, out.get("status"), verify(fx)),
          (0, "UNDERSTOOD", "PASS"))
    fx.close()


def chain(skill, check):
    """GC-T2: a follow-up of a follow-up closes its whole chain, and only that chain."""
    fx = Fx(skill)
    ws = fx.start()
    ua1, ua2 = two_gaps(fx, ws)
    f1 = ask(fx, ws, FU_A, "I think c goes.", "--follow-up", ua1)[1]["attempt"]
    assess(fx, ws, f1, "c goes", "NOT_DEMONSTRATED", "names a key", "--note", "Yanlış: silinecek key")
    q = "Kapasite 3 örneğinde okumalar sırayı değiştirmeseydi, d eklenirken sıranın başında hangi key olurdu?"
    f2, (rc, out) = demonstrate(fx, ws, q, "a is first, so a goes.", "a is first", f1)
    check("GC-T2 follow-up of a follow-up DEMONSTRATED: chain A closed, B still open -> NEEDS_REVIEW", (rc, out.get("status")),
          (0, "NEEDS_REVIEW"))
    check("GC-T2 the second-level follow-up names its direct parent", [f.get("follow_up_of") for f in fields(fx, ws, "QUESTION")],
          ["-", "-", ua1, f1])
    before = fx.snapshot()
    res = [plan(fx, ws, OTHER, "--follow-up", ref) for ref in (ua1, f1)]
    check("GC-T2 every gap of the closed chain is no follow-up target (superseded); nothing written",
          ([(rc, "superseded" in reason(o)) for rc, o in res], fx.snapshot() == before), ([(2, True)] * 2, True))
    rc, out = plan(fx, ws, OTHER, "--follow-up", ua2)
    check("GC-T2 the independent gap B is still a follow-up target", (rc, out.get("result")), (0, "OK"))
    fx.close()


def unrelated_answer(skill, check):
    """GC-T3: a DEMONSTRATED answer to an independent question asked before the gap never closes it."""
    fx = Fx(skill)
    ws = fx.start()
    ua1 = ask(fx, ws, Q_A, WAIT, kind="DEFER")[1]["attempt"]
    ua2 = ask(fx, ws, Q_B, "Later, please.", kind="DEFER")[1]["attempt"]
    say_answer(fx, ws, ANS_A)
    assess(fx, ws, ua1, ANS_A, "NOT_DEMONSTRATED", "a read marks the key recent", "--note", GAPS[0])
    say_answer(fx, ws, "Without move_to_end a stays at the front, so put c evicts a although b is older.")
    rc, out = assess(fx, ws, ua2, "a stays at the front, so put c evicts a", "DEMONSTRATED", "names the evicted key")
    check("GC-T3 independent question DEMONSTRATED does not close A's gap: NEEDS_REVIEW", (rc, out.get("status")),
          (0, "NEEDS_REVIEW"))
    rc, out = plan(fx, ws, FU_A, "--follow-up", ua1)
    check("GC-T3 A is still a follow-up target", (rc, out.get("result")), (0, "OK"))
    fx.close()


def probe(fx, ws, question, reply, kind):
    fx.w("teach", "--session", ws, "--concept", CONCEPT, "--question", question, "--probe")
    fx.say("assistant", question)
    fx.say("user", reply)
    return fx.respond(ws, reply, kind)[1].get("attempt") or "-"


def unrelated_probe(skill, check):
    """GC-T4: a probe answered DEMONSTRATED never closes another probe's gap."""
    fx = Fx(skill)
    ws = fx.start()
    ua = ask(fx, ws, Q_A, "Without move_to_end the order stays a, b, c, so a is evicted; c should go.")[1]["attempt"]
    rc, out = assess(fx, ws, ua, "the order stays a, b, c, so a is evicted", "DEMONSTRATED", "names the evicted key")
    check("GC-T4 setup: UNDERSTOOD", (rc, out.get("status")), (0, "UNDERSTOOD"))
    p1 = probe(fx, ws, "After get b, which key leaves first when d arrives?", "Later.", "DEFER")
    p2 = probe(fx, ws, "After put a, put b, get a on a capacity-2 cache, which key leaves when c arrives?", "b leaves first.",
               "ANSWER")
    say_answer(fx, ws, "c is at the front.")
    rc, out = assess(fx, ws, p1, "c is at the front", "NOT_DEMONSTRATED", "names a key", "--note", "Yanlış: öndeki key")
    check("GC-T4 probe gap -> NEEDS_REVIEW", (rc, out.get("status")), (0, "NEEDS_REVIEW"))
    rc, out = assess(fx, ws, p2, "b leaves first", "DEMONSTRATED", "names the evicted key")
    check("GC-T4 another probe DEMONSTRATED does not close the probe gap: NEEDS_REVIEW", (rc, out.get("status")),
          (0, "NEEDS_REVIEW"))
    rc, out = plan(fx, ws, OTHER, "--follow-up", p1)
    check("GC-T4 the probe gap is still a follow-up target", (rc, out.get("result")), (0, "OK"))
    fx.close()


def debt_waits(skill, check):
    """GC-T5: a bound OPEN debt stays OPEN while a gap is open and closes when the concept becomes UNDERSTOOD."""
    fx = Fx(skill)
    ws = fx.start()
    le, kd = fx.debt_for(ws, CONCEPT)
    ua1, ua2 = two_gaps(fx, ws)
    f1, (rc, out) = demonstrate(fx, ws, FU_A, "The order stays a, b, c, so a goes first.", "a goes first", ua1)
    check("GC-T5 A's follow-up DEMONSTRATED: no debt resolved, debt OPEN, NEEDS_REVIEW; verify PASS (P-30 uses the linked status)",
          (rc, out.get("resolved_debt"), queue_status(fx, kd), out.get("status"), verify(fx)), (0, None, "OPEN", "NEEDS_REVIEW", "PASS"))
    f2, (rc, out) = demonstrate(fx, ws, FU_B, "a would still be at the front and get evicted.", "a would still be at the front", ua2)
    check("GC-T5 B's follow-up DEMONSTRATED: UNDERSTOOD and the debt RESOLVED by it; verify PASS",
          (rc, out.get("status"), out.get("resolved_debt"), queue_status(fx, kd), verify(fx)), (0, "UNDERSTOOD", kd, "RESOLVED", "PASS"))
    fx.close()


def across_sessions(skill, check):
    """GC-T8: the follow-up chain of an earlier work session counts in a later one."""
    fx = Fx(skill)
    ws = fx.start()
    ua1, ua2 = two_gaps(fx, ws)
    demonstrate(fx, ws, FU_A, "The order stays a, b, c, so a goes first.", "a goes first", ua1)
    fx.w("work", "stop", "--session", ws, "--reason", "done")
    ws2 = fx.start()
    f2, (rc, out) = demonstrate(fx, ws2, FU_B, "a would still be at the front and get evicted.", "a would still be at the front", ua2)
    check("GC-T8 next work session: B's follow-up accepted (A's chain from the earlier session counts); UNDERSTOOD; verify PASS",
          (ws2 != ws, f2 != "-", rc, out.get("status"), verify(fx)), (True, True, 0, "UNDERSTOOD", "PASS"))
    fx.close()


OQ1, OA1 = "Which key leaves first when d arrives?", "The newest key goes away first I think."
OQ2, OA2 = "Why does a read change the order of the keys?", "A read moves its key to the end because it was used most recently."
OQ3, OA3 = "What happens on a miss in this cache?", "The value is loaded and stored at the end."


def judge(fx, ws, ua, quote, outcome, **cs):
    """assess with the note a NOT_DEMONSTRATED outcome needs. Returns (exit code, JSON)."""
    note = ("--note", "Eksik: silinecek key") if outcome == "NOT_DEMONSTRATED" else ()
    return fx.w("assess", "--session", ws, "--answer-to", ua, "--outcome", outcome, "--kind", "REASONING", "--quote", quote,
                "--summary", "s", *note, **cs)


def answered(fx, ws, question, text, *more):
    return ask(fx, ws, question, text, *more)[1]["attempt"]


def still_open(check, tag, fx, ws, res, gap, *extra):
    """The unrelated DEMONSTRATED answer leaves the gap open: NEEDS_REVIEW, verify PASS, the gap still a follow-up target."""
    rc, out = res
    check(f"GC-T9 {tag}: the gap stays open: NEEDS_REVIEW, no debt resolved, verify PASS",
          (rc, out.get("status"), out.get("resolved_debt"), verify(fx), *extra), (0, "NEEDS_REVIEW", None, "PASS", *("OPEN" for _ in extra)))
    rc, out = plan(fx, ws, OTHER, "--follow-up", gap)
    check(f"GC-T9 {tag}: the gap is still a follow-up target", (rc, out.get("result")), (0, "OK"))


def late_gap(skill, check):
    """GC-T9: a question planned before a gap was known but recorded after it closes no gap (review finding F-1).

    The --follow-up requirement is checked at teach; the QUESTION row is written at respond. order1, 3, 4 and 5 put the
    NOT_DEMONSTRATED assessment between the two; order2 and 6 are the controls.
    """
    fx = Fx(skill)  # order1: Q2 planned and delivered, Q1 assessed, then respond records Q2
    ws = fx.start()
    kd = fx.debt_for(ws, CONCEPT)[1]
    u1 = answered(fx, ws, OQ1, OA1)
    plan(fx, ws, OQ2)
    fx.lesson(OQ2)
    fx.say("user", OA2)
    judge(fx, ws, u1, OA1, "NOT_DEMONSTRATED")
    u2 = fx.respond(ws, OA2)[1]["attempt"]
    res = judge(fx, ws, u2, OA2, "DEMONSTRATED")
    check("GC-T9 order1: the unlinked question is recorded as explicitly unlinked",
          [f.get("follow_up_of") for f in fields(fx, ws, "QUESTION")], ["-", "-"])
    still_open(check, "order1 (assess after the next question)", fx, ws, res, u1, queue_status(fx, kd))
    fx.close()

    fx = Fx(skill)  # order2, control: respond records Q2 before Q1 is assessed
    ws = fx.start()
    kd = fx.debt_for(ws, CONCEPT)[1]
    u1 = answered(fx, ws, OQ1, OA1)
    u2 = answered(fx, ws, OQ2, OA2)
    judge(fx, ws, u1, OA1, "NOT_DEMONSTRATED")
    res = judge(fx, ws, u2, OA2, "DEMONSTRATED")
    still_open(check, "order2 control (question recorded before the gap)", fx, ws, res, u1, queue_status(fx, kd))
    fx.close()

    fx = Fx(skill)  # order3: one assistant message calls teach Q2, then assess Q1
    ws = fx.start()
    u1 = answered(fx, ws, OQ1, OA1)
    fx.say("assistant", "Recording.", tools=2)
    plan(fx, ws, OQ2)
    judge(fx, ws, u1, OA1, "NOT_DEMONSTRATED")
    fx.lesson(OQ2)
    u2 = say_answer(fx, ws, OA2)[1]["attempt"]
    still_open(check, "order3 (teach and assess in one message)", fx, ws, judge(fx, ws, u2, OA2, "DEMONSTRATED"), u1)
    fx.close()

    fx = Fx(skill)  # order4: a probe planned while UNDERSTOOD, then an older open question is assessed
    ws = fx.start()
    u1 = ask(fx, ws, OQ1, "Later.", kind="DEFER")[1]["attempt"]
    judge(fx, ws, answered(fx, ws, OQ2, OA2), OA2, "DEMONSTRATED")
    say_answer(fx, ws, OA1)
    fx.w("teach", "--session", ws, "--concept", CONCEPT, "--question", OQ3, "--probe")
    fx.say("assistant", OQ3)
    fx.say("user", OA3)
    judge(fx, ws, u1, OA1, "NOT_DEMONSTRATED")
    p = fx.respond(ws, OA3)[1]["attempt"]
    still_open(check, "order4 (probe)", fx, ws, judge(fx, ws, p, OA3, "DEMONSTRATED"), u1)
    fx.close()

    fx = Fx(skill)  # order5: two Claude sessions work in the same project
    w1, w2 = fx.start(), fx.start(cs=CS2)
    u1 = answered(fx, w1, OQ1, OA1)
    fx.w("teach", "--session", w2, "--concept", CONCEPT, "--domain", "ENGINEERING", "--depth", "L1", "--text", "t",
         "--evidence", LESSON, "--question", OQ2, cs=CS2)
    judge(fx, w1, u1, OA1, "NOT_DEMONSTRATED")
    fx.lesson(OQ2, cs=CS2)
    fx.say("user", OA2, cs=CS2)
    u2 = fx.respond(w2, OA2, cs=CS2)[1]["attempt"]
    still_open(check, "order5 (two sessions)", fx, w1, judge(fx, w2, u2, OA2, "DEMONSTRATED", cs=CS2), u1)
    fx.close()

    fx = Fx(skill)  # order6, control: a linked follow-up of A recorded after gap B appeared
    ws = fx.start()
    b = "It just does so for speed."
    u1 = ask(fx, ws, OQ1, "Later.", kind="DEFER")[1]["attempt"]
    u2 = ask(fx, ws, OQ2, "Later on.", kind="DEFER")[1]["attempt"]
    say_answer(fx, ws, OA1)
    say_answer(fx, ws, b)
    judge(fx, ws, u1, OA1, "NOT_DEMONSTRATED")
    plan(fx, ws, OQ3, "--follow-up", u1)
    fx.lesson(OQ3)
    fx.say("user", OA3)
    judge(fx, ws, u2, b, "NOT_DEMONSTRATED")
    f = fx.respond(ws, OA3)[1]["attempt"]
    still_open(check, "order6 control (linked follow-up of another gap)", fx, ws, judge(fx, ws, f, OA3, "DEMONSTRATED"), u2)
    fx.close()


def row(i, answer, outcome, subject="-"):
    return {"attempt_id": i, "recorded_at": "-", "concept": "A", "subject_ref": subject, "answer_to": answer, "question": "-",
            "learner_evidence": "e" if answer != "-" else "-", "outcome": outcome, "note": "-"}


Q = lambda i: row(i, "-", "PENDING")  # noqa: E731
CASES = {  # name: (attempts, links, expected status)
    "legacy: later unlinked question closes the gap": ([Q("U1"), row("U2", "U1", "NOT_DEMONSTRATED"), Q("U3"),
                                                        row("U4", "U3", "DEMONSTRATED")], {}, "UNDERSTOOD"),
    "explicitly unlinked later question ('-') closes nothing": ([Q("U1"), row("U2", "U1", "NOT_DEMONSTRATED"), Q("U3"),
                                                              row("U4", "U3", "DEMONSTRATED")], {"U3": "-"}, "NEEDS_REVIEW"),
    "question asked before the gap does not close it": ([Q("U1"), Q("U2"), row("U3", "U1", "NOT_DEMONSTRATED"),
                                                         row("U4", "U2", "DEMONSTRATED")], {}, "NEEDS_REVIEW"),
    "one of two chains closed": ([Q("U1"), Q("U2"), row("U3", "U1", "NOT_DEMONSTRATED"), row("U4", "U2", "NOT_DEMONSTRATED"),
                                  Q("U5"), row("U6", "U5", "DEMONSTRATED")], {"U5": "U1"}, "NEEDS_REVIEW"),
    "both chains closed": ([Q("U1"), Q("U2"), row("U3", "U1", "NOT_DEMONSTRATED"), row("U4", "U2", "NOT_DEMONSTRATED"),
                            Q("U5"), row("U6", "U5", "DEMONSTRATED"), Q("U7"), row("U8", "U7", "DEMONSTRATED")],
                           {"U5": "U1", "U7": "U2"}, "UNDERSTOOD"),
    "follow-up of a follow-up closes the chain": ([Q("U1"), row("U2", "U1", "NOT_DEMONSTRATED"), Q("U3"),
                                                   row("U4", "U3", "NOT_DEMONSTRATED"), Q("U5"), row("U6", "U5", "DEMONSTRATED")],
                                                  {"U3": "U1", "U5": "U3"}, "UNDERSTOOD"),
    "linked follow-up of another gap closes nothing else": ([Q("U1"), row("U2", "U1", "NOT_DEMONSTRATED"), Q("U3"),
                                                            row("U4", "U3", "NOT_DEMONSTRATED"), Q("U5"),
                                                            row("U6", "U5", "DEMONSTRATED")], {"U5": "U3"}, "NEEDS_REVIEW"),
    "pending only": ([Q("U1")], {}, "IN_PROGRESS"),
    "no rows": ([], {}, "NOT_STARTED"),
}


def model(skill, check):
    """GC-T6: derived status, writer = I-1 reference model, with and without links; P-30 follows the same status."""
    sys.path[:0] = [str(skill / "scripts"), str(Path(__file__).resolve().parents[1] / "phase6"),
                    str(Path(__file__).resolve().parents[1] / "phase7")]
    import persist_model as pm
    import sitl_contract as sc
    import sitl_notes as sn
    c, P = sc.Contract(skill), pm.Protocol(skill)
    got = {k: (c.understanding(a, "A", links), pm.understanding(P, a, "A", links)) for k, (a, links, _) in CASES.items()}
    check("GC-T6 derived status per case (writer, model)", got, {k: (e, e) for k, (_, _, e) in CASES.items()})
    a, links, _ = CASES["one of two chains closed"]
    debts = [{"debt_id": "KD-1", "concept": "A", "debt_status": "OPEN"}]
    check("GC-T6 P-30 uses the linked status: OPEN debt with an open gap is no P-30; without links (legacy view) it is",
          ("P-30" in c.errors(a, debts, debts, links), "P-30" in c.errors(a, debts, debts)), (False, True))

    class St:
        attempts, debts = a, []
    check("GC-T6 derived status table of the session note uses the links", "| A | NEEDS_REVIEW | - |" in sn.derived_status(c, St, ["A"], links),
          True)


def contract(skill, check):
    """GC-T7: documentation contracts of F3 (prerequisites), F4 (notes) and F5 (follow_up_of, gap closing)."""
    te = (skill / "references/amml/TEACHING_ENGINE.md").read_text(encoding="utf-8")
    wm = (skill / "references/amml/WORK_MODE.md").read_text(encoding="utf-8")
    ul = (skill / "templates/UNDERSTANDING_LOG_TEMPLATE.md").read_text(encoding="utf-8")
    tp = (skill / "templates/WORK_SESSION_LOG_TEMPLATE.md").read_text(encoding="utf-8")
    kp = (skill / "references/06_KNOWLEDGE_PERSISTENCE.md").read_text(encoding="utf-8")
    s85 = te.split("### 8.5 ", 1)[1].split("\n### ", 1)[0]
    wm4 = wm.split("## 4. ", 1)[1].split("\n## ", 1)[0]
    check("GC-T7 F3: unrelated work continues; a step depending on the missing requirement waits until learned or deferred",
          ["Eksik cevap, eksik öğeye dayanmayan yetkili işi bekletmez" in s85, "Eksik öğeye dayanan adım (§4.1) bekler" in s85,
           "`learn-event` + `debt` ile ertelenene kadar yapılmaz" in s85,
           "Öğrenme kabul kriteri veya kullanıcının açık talimatı değilse yetkili iş beklemez" in te,
           "ona dayanmayan yetkili işi bekletmez" in wm4,
           "Eksik öğeye dayanan adım, öğe öğrenilene veya açıkça ertelenene (`learn-event` + `debt`) kadar yapılmaz" in wm4],
          [True, True, True, False, True, True])
    question = next(l for l in tp.splitlines() if l.startswith("| `QUESTION` |"))
    check("GC-T9 contract: an unlinked QUESTION carries follow_up_of '-'; the old rule is only for records without the field",
          ["`follow_up_of: -`" in question, "`follow_up_of: -`" in s85, "Yalnız bu alanı hiç taşımayan eski kayıtta" in s85,
           "Yalnız bu alanı hiç taşımayan eski kayıtta" in ul], [True] * 4)
    note = next(l for l in ul.splitlines() if l.startswith("| `note` |"))
    check("GC-T7 F4: a NOT_DEMONSTRATED note names what is missing, never the answer or a hint to it",
          ["doğru cevap, beklenen değer veya çözüm yazılmaz" in note, "Cevaba götüren ipucu da yazılmaz" in note,
           "doğru fikir" in note], [True, True, False])
    teaching = next(l for l in tp.splitlines() if l.startswith("| `TEACHING` |"))
    status = ul.split("## Understanding status (derived)", 1)[1].split("\n## ", 1)[0]
    check("GC-T7 F5: TEACHING definition lists follow_up_of; the gap-closing condition is defined in each contract",
          ["`follow_up_of`" in teaching, "Gap kapanışı:" in s85, "kendi takip zincirindeki" in s85,
           "Başka bir gap'in takibi, bağımsız bir soru veya probe onu kapatmaz" in s85,
           "tüm gap'leri kapanınca `UNDERSTOOD` olur" in s85, "kendi takip zincirindeki" in wm,
           "kendi takip zincirinde" in status and "`NEEDS_REVIEW`" in status,
           "Kavramı `UNDERSTOOD` yapan `DEMONSTRATED` satırı" in kp, "sonraki bir `DEMONSTRATED` ile kapanmamış" in te + wm],
          [True] * 8 + [False])


def run(skill, check):
    independent_gaps(skill, check)
    chain(skill, check)
    unrelated_answer(skill, check)
    unrelated_probe(skill, check)
    debt_waits(skill, check)
    across_sessions(skill, check)
    late_gap(skill, check)
    contract(skill, check)
    model(skill, check)
