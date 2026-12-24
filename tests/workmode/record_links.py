"""NB-1: questions recorded outside Work Mode (Understanding record, 01_OPERATIONAL_CORE write scope) carry their own link state.

Such a question has no QUESTION event. Its UNDERSTANDING_LOG row carries the link in `note`: `follow_up_of: UA-...` or
`follow_up_of: -`. Without that mark a new question would be read as an old record and could close an unrelated gap.
The rows are appended to the log file by the test, as this path has no script; status, follow-up and verify come from the writer.
"""
import sys
from pathlib import Path

from assessment_completeness import CONCEPT, ask, fields, plan, queue_status, ualog
from gap_chains import OA1, OA2, OA3, OQ1, OQ2, OQ3, OTHER, answered, judge, verify
from wm_fixture import Fx

UALOG = "docs/learning/state/UNDERSTANDING_LOG.md"
UNLINKED = "follow_up_of: -"
Q_OLD, Q_NEW = "What does the cache drop when it is full?", "Which operation is constant time here?"


def modules(skill):
    """The writer and the reference model of the skill under test."""
    tests = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(skill / "scripts"), str(tests / "phase6"), str(tests / "phase7")]
    import persist_model as pm
    import sitl_contract as sc
    import sitl_learning as sl
    return sl, sc, pm


def record(skill, fx, answer_to, outcome, note="-", subject="-", question="-"):
    """Append one row the way the Understanding record operation does: to the log file, without a session log event."""
    sc = modules(skill)[1]
    p = fx.proj / UALOG
    text = p.read_text(encoding="utf-8") if p.exists() else (skill / "templates/UNDERSTANDING_LOG_TEMPLATE.md").read_text(encoding="utf-8")
    ua = f"UA-20260101-{1 + len(sc.table(text, sc.UA_HEAD, 'attempt_id')[0]):02d}"
    row = {"attempt_id": ua, "recorded_at": "2026-01-01", "concept": CONCEPT, "subject_ref": subject, "answer_to": answer_to,
           "question": question, "learner_evidence": "-" if answer_to == "-" else "own words", "outcome": outcome, "note": note}
    p.write_text(sc.append_row(text, sc.UA_HEAD, "attempt_id", row), encoding="utf-8", newline="\n")
    return ua


def status(skill, fx):
    """Derived status of the concept: (writer, reference model) on the same rows and QUESTION links."""
    sl, _, pm = modules(skill)
    x = sl.Ctx(fx.proj)
    rows, links = x.state.attempts, x.links()
    return x.c.understanding(rows, CONCEPT, links), pm.understanding(pm.Protocol(skill), rows, CONCEPT, links)


def rows_of(fx):
    return [l for l in ualog(fx).splitlines() if l.startswith("| UA-")]


BOTH = lambda s: (s, s)  # noqa: E731


def pair(skill, fx, outcome, note, subject="-", question=Q_NEW):
    """A recorded question and its assessment. Returns the question's attempt id."""
    q = record(skill, fx, "-", "PENDING", note, subject, question)
    record(skill, fx, q, outcome, "Eksik: silinecek key" if outcome == "NOT_DEMONSTRATED" else "-", subject)
    return q


def unrelated(skill, check):
    """RL-T1, RL-T2: a new unlinked question answered DEMONSTRATED leaves the first gap open, wherever the gap came from."""
    fx = Fx(skill)
    ws = fx.start()
    kd = fx.debt_for(ws, CONCEPT)[1]
    u1 = answered(fx, ws, OQ1, OA1)
    judge(fx, ws, u1, OA1, "NOT_DEMONSTRATED")
    pair(skill, fx, "DEMONSTRATED", UNLINKED, kd)
    check("RL-T1 Work Mode gap, unrelated recorded question DEMONSTRATED: NEEDS_REVIEW (writer, model), debt OPEN, verify PASS",
          (status(skill, fx), queue_status(fx, kd), verify(fx)), (BOTH("NEEDS_REVIEW"), "OPEN", "PASS"))
    rc, out = plan(fx, ws, OTHER, "--follow-up", u1)
    check("RL-T1 the first gap is still a follow-up target", (rc, out.get("result")), (0, "OK"))
    fx.close()

    fx = Fx(skill)
    ws = fx.start()
    u1 = pair(skill, fx, "NOT_DEMONSTRATED", UNLINKED, question=OQ1)
    pair(skill, fx, "DEMONSTRATED", UNLINKED)
    check("RL-T2 recorded gap, unrelated recorded question DEMONSTRATED: NEEDS_REVIEW (writer, model), verify PASS",
          (status(skill, fx), verify(fx)), (BOTH("NEEDS_REVIEW"), "PASS"))
    rc, out = plan(fx, ws, OTHER, "--follow-up", u1)
    check("RL-T2 the recorded gap is a follow-up target in Work Mode", (rc, out.get("result")), (0, "OK"))
    fx.close()


def forgotten_mark(skill, check):
    """RL-T3: after the first marked question an unmarked one cannot be old; it closes no gap."""
    fx = Fx(skill)
    pair(skill, fx, "NOT_DEMONSTRATED", UNLINKED, question=OQ1)
    pair(skill, fx, "DEMONSTRATED", "-")
    check("RL-T3 unmarked question after a marked recorded one is new: NEEDS_REVIEW", status(skill, fx), BOTH("NEEDS_REVIEW"))
    fx.close()

    fx = Fx(skill)
    ws = fx.start()
    judge(fx, ws, answered(fx, ws, OQ1, OA1), OA1, "NOT_DEMONSTRATED")
    pair(skill, fx, "DEMONSTRATED", "-")
    check("RL-T3 unmarked question after a Work Mode question with '-' is new: NEEDS_REVIEW", status(skill, fx), BOTH("NEEDS_REVIEW"))
    fx.close()


def linked(skill, check):
    """RL-T4: a real follow-up closes its gap across both paths."""
    fx = Fx(skill)
    ws = fx.start()
    u1 = answered(fx, ws, OQ1, OA1)
    judge(fx, ws, u1, OA1, "NOT_DEMONSTRATED")
    pair(skill, fx, "DEMONSTRATED", f"follow_up_of: {u1}")
    check("RL-T4 recorded follow-up closes a Work Mode gap: UNDERSTOOD, verify PASS", (status(skill, fx), verify(fx)),
          (BOTH("UNDERSTOOD"), "PASS"))
    fx.close()

    fx = Fx(skill)
    ws = fx.start()
    u1 = pair(skill, fx, "NOT_DEMONSTRATED", UNLINKED, question=OQ1)
    f = ask(fx, ws, OQ2, OA2, "--follow-up", u1)[1]["attempt"]
    rc, out = judge(fx, ws, f, OA2, "DEMONSTRATED")
    check("RL-T4 Work Mode follow-up closes a recorded gap: UNDERSTOOD, verify PASS",
          (rc, out.get("status"), status(skill, fx), verify(fx)), (0, "UNDERSTOOD", BOTH("UNDERSTOOD"), "PASS"))
    fx.close()


def old_records(skill, check):
    """RL-T5: rows written before the mark existed keep their status, also after new questions; no byte of them changes."""
    fx = Fx(skill)
    ws = fx.start()
    pair(skill, fx, "NOT_DEMONSTRATED", "-", question=Q_OLD)
    pair(skill, fx, "DEMONSTRATED", "-")
    old = rows_of(fx)
    check("RL-T5 old rows without any mark: the later question still closes the gap: UNDERSTOOD, verify PASS",
          (status(skill, fx), verify(fx)), (BOTH("UNDERSTOOD"), "PASS"))
    fx.w("teach", "--session", ws, "--concept", CONCEPT, "--question", OQ3, "--probe")
    fx.say("assistant", OQ3)
    fx.say("user", OA3)
    p = fx.respond(ws, OA3)[1]["attempt"]
    check("RL-T5 a new Work Mode probe ('-') does not reopen the old gap; the old rows are byte-identical",
          (status(skill, fx), rows_of(fx)[:4] == old), (BOTH("UNDERSTOOD"), True))
    judge(fx, ws, p, OA3, "NOT_DEMONSTRATED")
    pair(skill, fx, "DEMONSTRATED", UNLINKED, question=OQ2)
    check("RL-T5 a new gap after old rows is not closed by a new unrelated question: NEEDS_REVIEW", status(skill, fx),
          BOTH("NEEDS_REVIEW"))
    fx.close()


def work_mode_rows(skill, check):
    """RL-T6: Work Mode questions are recorded as before: the link is on QUESTION, the row's note stays '-'."""
    sc = modules(skill)[1]
    fx = Fx(skill)
    ws = fx.start()
    u1 = answered(fx, ws, OQ1, OA1)
    judge(fx, ws, u1, OA1, "NOT_DEMONSTRATED")
    answered(fx, ws, OQ2, OA2, "--follow-up", u1)
    notes = [r["note"] for _, r in sc.table(ualog(fx), sc.UA_HEAD, "attempt_id")[0] if r["answer_to"] == "-"]
    check("RL-T6 Work Mode question rows keep note '-'; QUESTION carries '-' and the follow-up link",
          (notes, [f.get("follow_up_of") for f in fields(fx, ws, "QUESTION")]), (["-", "-"], ["-", u1]))
    fx.close()


def follow_up_only(skill, check):
    """RL-T8 (G-2): a Work Mode follow-up as the only new record ends the old records; its own link stays in force."""
    sc = modules(skill)[1]

    def old_project():
        """Old rows: a gap an old question closed, then an open gap. The first new record is a Work Mode follow-up of it."""
        fx = Fx(skill)
        ws = fx.start()
        pair(skill, fx, "NOT_DEMONSTRATED", "-", question=Q_OLD)
        pair(skill, fx, "DEMONSTRATED", "-")
        gap = pair(skill, fx, "NOT_DEMONSTRATED", "-", question=OQ1)
        return fx, ws, gap, answered(fx, ws, OQ2, OA2, "--follow-up", gap)

    def gaps(fx):
        """Open gaps: (writer, reference model)."""
        sl, _, pm = modules(skill)
        x = sl.Ctx(fx.proj)
        return sc.open_gaps(x.state.attempts, CONCEPT, x.links()), pm.open_gaps(x.state.attempts, CONCEPT, x.links())

    fx, ws, gap, f = old_project()
    old = rows_of(fx)[:6]
    judge(fx, ws, f, OA2, "NOT_DEMONSTRATED")
    check("RL-T8 old rows before the follow-up keep the old rule: only the open gap and the follow-up's gap are open", gaps(fx),
          BOTH([gap, f]))
    q = pair(skill, fx, "DEMONSTRATED", "-", question=OQ3)
    check("RL-T8 unmarked question after a Work Mode follow-up is new: both gaps open, NEEDS_REVIEW, verify PASS",
          (gaps(fx), status(skill, fx), verify(fx)), (BOTH([gap, f]), BOTH("NEEDS_REVIEW"), "PASS"))
    x = modules(skill)[0].Ctx(fx.proj)
    links = sc.question_links(x.state.attempts, x.links())
    check("RL-T8 the follow-up keeps its link, the unmarked question counts as '-', old rows have none and are byte-identical",
          (links, rows_of(fx)[:6] == old), ({f: gap, q: "-"}, True))
    rc, out = plan(fx, ws, OTHER, "--follow-up", f)
    check("RL-T8 the gap is still a follow-up target", (rc, out.get("result")), (0, "OK"))
    fx.close()

    fx, ws, gap, f = old_project()
    record(skill, fx, f, "DEMONSTRATED")
    check("RL-T8 a Work Mode follow-up assessed outside Work Mode closes the gap it is linked to: UNDERSTOOD, verify PASS",
          (gaps(fx), status(skill, fx), verify(fx)), (BOTH([]), BOTH("UNDERSTOOD"), "PASS"))
    fx.close()

    fx, ws, gap, f = old_project()
    other = pair(skill, fx, "NOT_DEMONSTRATED", UNLINKED, question=OQ3)
    record(skill, fx, f, "DEMONSTRATED")
    check("RL-T8 the follow-up closes only its own gap, not another one: NEEDS_REVIEW", (gaps(fx), status(skill, fx)),
          (BOTH([other]), BOTH("NEEDS_REVIEW")))
    fx.close()


def contract(skill, check):
    """RL-T7: the texts Claude follows on this path define the mark, the write refusal and what an old record is."""
    ul = (skill / "templates/UNDERSTANDING_LOG_TEMPLATE.md").read_text(encoding="utf-8")
    kp = (skill / "references/06_KNOWLEDGE_PERSISTENCE.md").read_text(encoding="utf-8")
    ic = (skill / "references/07_INTEGRITY_CHECKS.md").read_text(encoding="utf-8")
    note = next(l for l in ul.splitlines() if l.startswith("| `note` |"))
    state = ul.split("## Understanding status (derived)", 1)[1].split("\n## ", 1)[0]
    te = (skill / "references/amml/TEACHING_ENGINE.md").read_text(encoding="utf-8")
    p29 = next(l for l in ic.splitlines() if l.startswith("| P-29 |"))
    check("RL-T7 template note: a question recorded outside Work Mode carries follow_up_of UA-... or '-'",
          ["Work Mode dışında yazılan soru satırında zorunlu" in note, "`follow_up_of: UA-…`" in note, "`follow_up_of: -`" in note],
          [True] * 3)
    check("RL-T7 status: a question after the first marked one is never an old record", "ilk işaretli sorudan sonraki" in state, True)
    check("RL-T7 status: any link state ends the old records, a Work Mode follow-up link too",
          "(`QUESTION` kaydında veya `note` alanında `follow_up_of`: `UA-…` ya da `-`)" in state, True)
    check("RL-T7 06 §20.1 and 07 P-29: a new question without a link state is not written",
          ["Yeni soru satırı takip bağını taşır" in kp.split("### 20.1 ", 1)[1].split("\n### ", 1)[0],
           "yeni soru satırı takip bağı taşımıyor" in p29], [True, True])
    check("RL-T7 TEACHING_ENGINE §8.5: a question asked outside Work Mode carries its link in note",
          "Work Mode dışında sorulan soru bağını `UNDERSTANDING_LOG` `note` alanında taşır" in te, True)


def run(skill, check):
    unrelated(skill, check)
    forgotten_mark(skill, check)
    linked(skill, check)
    old_records(skill, check)
    work_mode_rows(skill, check)
    follow_up_only(skill, check)
    contract(skill, check)
