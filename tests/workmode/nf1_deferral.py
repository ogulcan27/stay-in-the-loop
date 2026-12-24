"""NF-1: a question asked before its concept was deferred stays answerable after "devam".

Original failure: a question with no debt (subject_ref '-'), then "devam" (DEFER) + learn-event + debt, then a correct
answer: assess was refused with P-30 (the concept would become UNDERSTOOD while its debt stays OPEN). Fix (late binding):
the DEMONSTRATED answer that makes the concept UNDERSTOOD carries the concept's OPEN debt and resolves it. The question is
not replaced; P-29 allows exactly this one difference from the question's subject_ref.
"""
import sys
from pathlib import Path

from assessment_completeness import (ANS_A, COMPLETE_A, CONCEPT, GAPS, Q_A, ask, assess, fields, pending, queue_status, say_answer,
                                     types, ualog)
from wm_fixture import Fx


def defer(fx, ws, concept=CONCEPT):
    """'devam' path (WORK_MODE §4): learn-event + debt after the DEFER reply. Returns the debt id."""
    le = fx.w("learn-event", "--session", ws, "--concept", concept, "--domain", "ENGINEERING", "--text", "skipped")[1]["event_id"]
    return fx.w("debt", "--session", ws, "--event", le, "--priority", "LATER", "--explanation", "x", "--why", "y",
                "--reason", "devam")[1]["debt"]


def ua_row(fx, ua):
    line = next((l for l in ualog(fx).splitlines() if l.startswith(f"| {ua} |")), "")
    return [c.strip() for c in line.strip("|").split("|")]


def sequence(skill, check):
    """NF-T1: the complete event sequence of the original failure."""
    fx = Fx(skill)
    ws = fx.start()
    other = defer(fx, ws, "Hash Map")
    rc, out = ask(fx, ws, Q_A, "devam", kind="DEFER")
    ua = out["attempt"]
    check("NF-T1 question asked with no debt", (rc, out.get("subject_ref")), (0, "-"))
    kd = defer(fx, ws)
    check("NF-T1 'devam': debt OPEN, the original question still PENDING", (queue_status(fx, kd), pending(fx)), ("OPEN", [ua]))
    say_answer(fx, ws, COMPLETE_A)
    rc, res = assess(fx, ws, ua, COMPLETE_A, "DEMONSTRATED", "a evicted; c should go")
    check("NF-T1 later correct answer to the original question accepted: UNDERSTOOD, the debt RESOLVED by it",
          (rc, res.get("status"), res.get("resolved_debt"), queue_status(fx, kd)), (0, "UNDERSTOOD", kd, "RESOLVED"))
    row = ua_row(fx, res.get("attempt", "-"))
    check("NF-T1 assessment row answers the original question and carries the debt; the question row keeps '-'",
          (row[4:5], row[3:4], ua_row(fx, ua)[3:4]), ([ua], [kd], ["-"]))
    resolution = next((l for l in fx.read("docs/learning/state/LEARNING_QUEUE.md").splitlines() if l.startswith(f"| {kd} |")), "")
    check("NF-T1 debt resolution_ref is that assessment", f"| {res.get('attempt')} |" in resolution, True)
    check("NF-T1 the question was not replaced: one TEACHING, one QUESTION; ASSESSMENT answers the original",
          (types(fx, ws).count("TEACHING"), types(fx, ws).count("QUESTION"), fields(fx, ws, "ASSESSMENT")[-1].get("answer_to")
           if fields(fx, ws, "ASSESSMENT") else None), (1, 1, ua))
    check("NF-T1 the unrelated concept's debt stays OPEN; verify PASS", (queue_status(fx, other), fx.w("verify")[1].get("result")),
          ("OPEN", "PASS"))
    fx.close()


def partial_after_defer(skill, check):
    """NF-T2: a partial answer after the deferral is NOT_DEMONSTRATED; no late binding; the debt stays OPEN."""
    fx = Fx(skill)
    ws = fx.start()
    ua = ask(fx, ws, Q_A, "devam", kind="DEFER")[1]["attempt"]
    kd = defer(fx, ws)
    say_answer(fx, ws, ANS_A)
    rc, res = assess(fx, ws, ua, ANS_A, "NOT_DEMONSTRATED", "a read marks the key recent", "--note", GAPS[0])
    check("NF-T2 partial answer after 'devam': NEEDS_REVIEW, debt OPEN, assessment row keeps the question's '-'",
          (rc, res.get("status"), queue_status(fx, kd), ua_row(fx, res.get("attempt", "-"))[3:4]), (0, "NEEDS_REVIEW", "OPEN", ["-"]))
    check("NF-T2 verify PASS", fx.w("verify")[1].get("result"), "PASS")
    fx.close()


Q_2, A_2 = "Why does a read change the order of the keys?", "A read moves its key to the end because it was used most recently."
WRONG_2 = "It just does so for speed."


def two_pending(skill):
    """Two PENDING questions with no debt; 'devam' on the second one; then the concept's debt. Returns (fx, ws, ua1, ua2, kd)."""
    fx = Fx(skill)
    ws = fx.start()
    ua1 = ask(fx, ws, Q_A, "Later.", kind="DEFER")[1]["attempt"]
    ua2 = ask(fx, ws, Q_2, "devam", kind="DEFER")[1]["attempt"]
    return fx, ws, ua1, ua2, defer(fx, ws)


def questions(fx, ws, uas):
    """Question rows and QUESTION events: history that no later answer may change."""
    return [ua_row(fx, u) for u in uas], fields(fx, ws, "QUESTION")


def debt_ref(fx, kd):
    line = next(l for l in fx.read("docs/learning/state/LEARNING_QUEUE.md").splitlines() if l.startswith(f"| {kd} |"))
    return line.strip("|").split("|")[-1].strip()


def bound(fx, res, ua, kd):
    """Record shape of a late-bound answer: accepted, UNDERSTOOD, row -> (question, debt), debt RESOLVED by that row."""
    rc, out = res
    r = ua_row(fx, out.get("attempt", "-"))
    return (rc, out.get("status"), out.get("resolved_debt"), r[4:5], r[3:4], queue_status(fx, kd), debt_ref(fx, kd) == out.get("attempt"),
            fx.w("verify")[1].get("result"))


def shape(ua, kd):
    return 0, "UNDERSTOOD", kd, [ua], [kd], "RESOLVED", True, "PASS"


def multi_pending(skill, check):
    """N6, N7a, N7b, N8: the debt is concept-scoped; an answer to either pending question resolves it, once."""
    fx, ws, ua1, ua2, kd = two_pending(skill)
    before = questions(fx, ws, (ua1, ua2))
    say_answer(fx, ws, COMPLETE_A)
    res = assess(fx, ws, ua1, COMPLETE_A, "DEMONSTRATED", "a evicted; c should go")
    check("N6 'devam' on UA-2, correct answer to UA-1: accepted, UNDERSTOOD, the debt RESOLVED by it", bound(fx, res, ua1, kd), shape(ua1, kd))
    check("N6 UA-2 still PENDING; question rows and QUESTION events unchanged",
          (pending(fx), questions(fx, ws, (ua1, ua2)) == before), ([ua2], True))
    ref = debt_ref(fx, kd)
    say_answer(fx, ws, WRONG_2)
    rc, out = assess(fx, ws, ua2, WRONG_2, "NOT_DEMONSTRATED", "names speed only", "--note", "Eksik: sıranın değişme nedeni")
    check("N7a then a wrong answer to UA-2: NEEDS_REVIEW, row keeps '-', the debt stays RESOLVED by the same row; verify PASS",
          (rc, out.get("status"), out.get("resolved_debt"), ua_row(fx, out.get("attempt", "-"))[3:4], queue_status(fx, kd),
           debt_ref(fx, kd) == ref, fx.w("verify")[1].get("result")), (0, "NEEDS_REVIEW", None, ["-"], "RESOLVED", True, "PASS"))
    fx.close()

    fx, ws, ua1, ua2, kd = two_pending(skill)
    say_answer(fx, ws, COMPLETE_A)
    assess(fx, ws, ua1, COMPLETE_A, "DEMONSTRATED", "a evicted; c should go")
    queue = fx.read("docs/learning/state/LEARNING_QUEUE.md")
    say_answer(fx, ws, A_2)
    rc, out = assess(fx, ws, ua2, A_2, "DEMONSTRATED", "a read makes the key most recent")
    check("N7b then a correct answer to UA-2: UNDERSTOOD, row keeps '-', the queue is unchanged; verify PASS",
          (rc, out.get("status"), out.get("resolved_debt"), ua_row(fx, out.get("attempt", "-"))[3:4],
           fx.read("docs/learning/state/LEARNING_QUEUE.md") == queue, fx.w("verify")[1].get("result")),
          (0, "UNDERSTOOD", None, ["-"], True, "PASS"))
    fx.close()

    fx, ws, ua1, ua2, kd = two_pending(skill)
    say_answer(fx, ws, A_2)
    res = assess(fx, ws, ua2, A_2, "DEMONSTRATED", "a read makes the key most recent")
    check("N8 correct answer to UA-2 instead: the same record shape as N6; UA-1 still PENDING",
          (bound(fx, res, ua2, kd), pending(fx)), (shape(ua2, kd), [ua1]))
    fx.close()


def row(i, answer, outcome, subject):
    return {"attempt_id": i, "recorded_at": "-", "concept": "A", "subject_ref": subject, "answer_to": answer, "question": "-",
            "learner_evidence": "e" if answer != "-" else "-", "outcome": outcome, "note": "-"}


def integrity(skill, check):
    """NF-T3: P-29 allows the late binding only for the DEMONSTRATED row that resolved that debt; writer = model."""
    sys.path[:0] = [str(skill / "scripts"), str(Path(__file__).resolve().parents[1] / "phase6"),
                    str(Path(__file__).resolve().parents[1] / "phase7")]
    import persist_model as pm
    import sitl_contract as sc
    c, P = sc.Contract(skill), pm.Protocol(skill)
    resolved = [{"debt_id": "KD-1", "concept": "A", "debt_status": "RESOLVED", "resolution_ref": "U2"},
                {"debt_id": "KD-2", "concept": "B", "debt_status": "OPEN"}]
    open_ = [dict(resolved[0], debt_status="OPEN", resolution_ref="-"), resolved[1]]
    sets = {"late bound, resolved by it": ([row("U1", "-", "PENDING", "-"), row("U2", "U1", "DEMONSTRATED", "KD-1")], resolved, []),
            "late bound, debt not resolved by it": ([row("U1", "-", "PENDING", "-"), row("U2", "U1", "DEMONSTRATED", "KD-1")], open_,
                                                    ["U2"]),
            "late bound NOT_DEMONSTRATED": ([row("U1", "-", "PENDING", "-"), row("U2", "U1", "NOT_DEMONSTRATED", "KD-1")], resolved,
                                            ["U2"]),
            "late bound to another concept's debt": ([row("U1", "-", "PENDING", "-"), row("U2", "U1", "DEMONSTRATED", "KD-2")],
                                                     resolved, ["U2"]),
            "question bound to a debt, answer to another": ([row("U1", "-", "PENDING", "KD-1"),
                                                             row("U2", "U1", "DEMONSTRATED", "KD-2")], resolved, ["U2"]),
            "N9 late bound, debt resolved by another assessment": (
                [row("U1", "-", "PENDING", "-"), row("U2", "U1", "DEMONSTRATED", "KD-1"), row("U3", "-", "PENDING", "KD-1"),
                 row("U4", "U3", "DEMONSTRATED", "KD-1")], [dict(resolved[0], resolution_ref="U4")], ["U2"]),
            "N9 question bound to a debt, answer resolved another debt of the concept": (
                [row("U1", "-", "PENDING", "KD-1"), row("U2", "U1", "DEMONSTRATED", "KD-3")],
                [dict(resolved[0], debt_status="DISMISSED", resolution_ref="-"), dict(resolved[0], debt_id="KD-3")], ["U2"])}
    check("NF-T3 P-29 late binding (writer, model)", {k: (c.attempt_errors(a, d), pm.attempt_errors(P, a, d)) for k, (a, d, _) in sets.items()},
          {k: (e, e) for k, (_, _, e) in sets.items()})


def contract(skill, check):
    """NF-T4: the late binding is documented where the binding rule and the 'devam' path are defined."""
    sk = skill
    ul = (sk / "templates/UNDERSTANDING_LOG_TEMPLATE.md").read_text(encoding="utf-8")
    ic = (sk / "references/07_INTEGRITY_CHECKS.md").read_text(encoding="utf-8")
    wm = (sk / "references/amml/WORK_MODE.md").read_text(encoding="utf-8")
    subject = next(l for l in ul.splitlines() if l.startswith("| `subject_ref` |"))
    p29 = next(l for l in ic.splitlines() if l.startswith("| P-29 |"))
    check("NF-T4 contract: template subject_ref, 07 P-29 and WORK_MODE §4 'devam' describe the late binding",
          ["Değerlendirme satırı sorusunun `subject_ref`'ini taşır." in subject, "İstisna (geç bağ)" in subject,
           "o debt'i kapatan `DEMONSTRATED` satırı" in p29,
           "Mesaj `respond --kind DEFER` ile kaydedilir; soru `PENDING` kalır ve sonra cevaplanabilir." in wm,
           "kavramı `UNDERSTOOD` yapan `DEMONSTRATED` cevap o debt'i kapatır" in wm], [True] * 5)


def run(skill, check):
    sequence(skill, check)
    partial_after_defer(skill, check)
    multi_pending(skill, check)
    contract(skill, check)
    integrity(skill, check)
