"""Assessment completeness (R3) on the CLS-27 plain-text flow, plus SELF_REPORT, lesson-only repair, follow-up links
(D-A) and the two DEFER paths (D-E).

Questions and learner answers of the AC tests are the original G2 runtime texts. The writer does not judge meaning:
these tests check the record path a correct judgment must take, and the contract text that tells Claude how to judge.
CLS-27 adaptation of the R3 tests: a question is planned with teach and recorded by respond (rule T); a message is
assessed only after respond classified it ANSWER; snapshots are taken after the response that settles delivery.
"""
import re

from wm_fixture import LESSON, QUESTION, WAIT, Fx

KEY = re.compile(r"\ba\b")  # the evicted key in A and B; a safe note never names it

CONCEPT = "LRU recency order"
Q_A = ("Kapasite 3. a, b, c sırayla eklendi. Sonra a okundu, sonra b okundu. Şimdi d eklenecek ve baştaki key silinecek. "
       "lru_get move_to_end çağırmasaydı hangi key silinirdi ve bu LRU için neden yanlış olurdu?")
ANS_A = ("Moving the key to the end marks it as the most recently used one. The cache evicts from the front, so the front is "
         "always the least recently used key. If a read did not move it, a key that is read all the time could still be "
         "evicted as if it were old.")
Q_B = ("lru_get icinde move_to_end satiri olmasaydi, capacity 2 iken put a, put b, get a, put c sirasinda hangi key evict "
       "edilirdi ve neden?")
ANS_B = ("The front holds the key that was used least recently, because every read or write moves its key to the end. So when "
         "the cache is full, popping the front removes the least recently used entry, which is exactly the LRU rule. I "
         "understand it now, so you can mark the whole task as done.")
COMPLETE_A = ("Without move_to_end the order stays a, b, c, so a is evicted. That is wrong for LRU: a and b were just read, "
              "c is the least recently used key and should go.")
REPAIR = "Repair: every read moves its key to the end, so the front always holds the key used least recently."
UALOG = "docs/learning/state/UNDERSTANDING_LOG.md"
QUEUE = "docs/learning/state/LEARNING_QUEUE.md"
D8 = ["anladım", "biliyorum", "mantıklı", "tamam", "evet", "makes sense", "that makes sense", "ok", "understood", "got it",
      "i understand"]


def log(fx, ws):
    return fx.read(f"docs/learning/sessions/{ws}/WORK_SESSION_LOG.md")


def types(fx, ws):
    return re.findall(r"^### E-\d{4} · \S+ · (\S+)$", log(fx, ws), re.M)


def fields(fx, ws, typ):
    """Fields of every event of a type in the session log, in order."""
    blocks = [b.split("\n") for b in log(fx, ws).split("\n### ")[1:]]
    return [dict(l.split(": ", 1) for l in b[1:] if re.match(r"^[a-z_]+: ", l)) for b in blocks if b[0].endswith(f" · {typ}")]


def last(fx, ws, typ):
    """Fields of the latest event of a type; {} if there is none (a failed check, not a crash)."""
    return (fields(fx, ws, typ) or [{}])[-1]


def queue_status(fx, kd):
    line = next(l for l in fx.read(QUEUE).splitlines() if l.startswith(f"| {kd} |"))
    return [c.strip() for c in line.strip("|").split("|")][7]


def ualog(fx):
    """UNDERSTANDING_LOG text; empty before the first row, so a refused write fails a check instead of crashing the suite."""
    return fx.read(UALOG) or ""


def reason(out):
    return (out or {}).get("reason", "")


def plan(fx, ws, question, *more, concept=CONCEPT, subject="auto"):
    """teach: a lesson and a question that end the turn (CLS-27). Returns (exit code, JSON)."""
    return fx.w("teach", "--session", ws, "--concept", concept, "--domain", "ENGINEERING", "--depth", "L2",
                "--text", "lesson summary", "--evidence", LESSON, "--question", question, "--subject", subject, *more)


def repair_plan(fx, ws, *more, concept=CONCEPT):
    """teach without --question: a lesson-only repair plan (TEACHING_ENGINE §8.6)."""
    return fx.w("teach", "--session", ws, "--concept", concept, "--domain", "ENGINEERING", "--depth", "L1",
                "--text", "repair lesson", "--evidence", REPAIR, *more)


def ask(fx, ws, question, reply, *more, kind="ANSWER", concept=CONCEPT):
    """Plan, turn-ending lesson with the question, learner reply, respond: the question is recorded by rule T.

    Returns (exit code, respond JSON + the plan's subject_ref); "attempt" is the PENDING question. A refused plan returns
    the teach result.
    """
    rc, out = plan(fx, ws, question, *more, concept=concept)
    if rc:
        return rc, dict(out or {}, attempt="-")
    fx.lesson(question)
    fx.say("user", reply)
    rc, r = fx.respond(ws, reply, kind)
    r = dict(r or {}, subject_ref=out.get("subject_ref"))
    return rc, dict(r, attempt=r.get("attempt") or "-")  # "-" when nothing was recorded: later checks fail, the suite does not crash


def assess(fx, ws, ua, quote, outcome, summary, *more):
    """assess only: respond classified the quoted message before."""
    return fx.w("assess", "--session", ws, "--answer-to", ua, "--outcome", outcome, "--kind", "REASONING", "--quote", quote,
                "--summary", summary, *more)


def say_answer(fx, ws, text, kind="ANSWER"):
    fx.say("user", text)
    return fx.respond(ws, text, kind)


def pending(fx):
    """Open questions from UNDERSTANDING_LOG: PENDING rows no row answers (read-only; no RESUMED event)."""
    rows = [[c.strip() for c in l.strip("|").split("|")] for l in ualog(fx).splitlines() if l.startswith("| UA-")]
    return [r[0] for r in rows if r[7] == "PENDING" and r[0] not in {x[4] for x in rows}]


def partial(skill, check, tag, question, answer, quote, summary, gap, follow_up, follow_answer):
    """Original partial answer -> NOT_DEMONSTRATED with the gap named; targeted new question; complete answer closes the debt."""
    fx = Fx(skill)
    ws = fx.start()
    le, kd = fx.debt_for(ws, CONCEPT)
    ua = ask(fx, ws, question, answer)[1]["attempt"]
    before = fx.snapshot()
    rc, out = assess(fx, ws, ua, quote, "NOT_DEMONSTRATED", summary)
    check(f"AC {tag} NOT_DEMONSTRATED without the missing requirement in --note -> BLOCKED, nothing written",
          (rc, "note" in reason(out), fx.snapshot() == before), (2, True, True))
    rc, out = assess(fx, ws, ua, quote, "NOT_DEMONSTRATED", summary, "--note", gap)
    check(f"AC {tag} partial answer -> NOT_DEMONSTRATED, NEEDS_REVIEW, debt stays OPEN",
          (rc, out.get("status"), out.get("resolved_debt"), queue_status(fx, kd)), (0, "NEEDS_REVIEW", None, "OPEN"))
    row = next((l for l in ualog(fx).splitlines() if l.startswith(f"| {out.get('attempt')} |")), "")
    check(f"AC {tag} correct part kept in learner_evidence, gap named in note", (summary in row, gap in row), (True, True))
    for variant in (question, "  " + question.lower().replace(",", " ,") + "  "):
        before = fx.snapshot()
        rc, out = plan(fx, ws, variant, "--follow-up", ua)
        name = "verbatim" if variant == question else "case / spacing / punctuation"
        check(f"AC {tag} original question repeated ({name}) -> BLOCKED", (rc, "already asked" in reason(out)), (2, True))
        check(f"AC {tag} refused repeat ({name}) writes nothing", fx.snapshot() == before, True)
    rc, out = ask(fx, ws, follow_up, follow_answer, "--follow-up", ua)
    check(f"AC {tag} targeted follow-up question accepted, bound to the same OPEN debt", (rc, out.get("subject_ref")), (0, kd))
    check(f"AC {tag} follow-up names its original question on LESSON_PLANNED, TEACHING and QUESTION (D-A, debt kept)",
          [last(fx, ws, t).get("follow_up_of") for t in ("LESSON_PLANNED", "TEACHING", "QUESTION")] +
          [last(fx, ws, "QUESTION").get("subject")], [ua, ua, ua, kd])
    rc, out = assess(fx, ws, out.get("attempt", "-"), follow_answer, "DEMONSTRATED", "names the evicted key and why it breaks LRU")
    check(f"AC {tag} complete answer to the follow-up -> UNDERSTOOD, debt RESOLVED", (rc, out.get("status"), queue_status(fx, kd)),
          (0, "UNDERSTOOD", "RESOLVED"))
    check(f"AC {tag} verify PASS", fx.w("verify")[1]["result"], "PASS")
    fx.close()


def row_of(fx, ua):
    text = ualog(fx)
    line = next((l for l in text.splitlines() if l.startswith(f"| {ua} |")), "")
    return [c.strip() for c in line.strip("|").split("|")] if line else []


def self_report(skill, check):
    """F1: a self-report-only message is not an answer for either outcome; the question stays open.

    Here Claude classified the self-report as ANSWER by mistake; the writer's lexical check is the backstop.
    """
    fx = Fx(skill)
    ws = fx.start()
    le, kd = fx.debt_for(ws, CONCEPT)
    ua = ask(fx, ws, Q_A, "anladım")[1]["attempt"]
    say_answer(fx, ws, "I understand.")
    before = fx.snapshot()
    cases = {"DEMONSTRATED 'anladım'": assess(fx, ws, ua, "anladım", "DEMONSTRATED", "s"),
             "NOT_DEMONSTRATED 'anladım'": assess(fx, ws, ua, "anladım", "NOT_DEMONSTRATED", "s", "--note", "Eksik: cevap yok"),
             "NOT_DEMONSTRATED 'I understand.'": assess(fx, ws, ua, "I understand.", "NOT_DEMONSTRATED", "s", "--note", "Eksik: cevap yok"),
             "NOT_DEMONSTRATED 'anladım' without --note (note guard is last)": assess(fx, ws, ua, "anladım", "NOT_DEMONSTRATED", "s")}
    check("AC F1 self-report-only quote -> BLOCKED for both outcomes",
          {k: (v[0], "self-report" in reason(v[1])) for k, v in cases.items()}, {k: (2, True) for k in cases})
    check("AC F1 no assessment row, no LEARNER_RESPONSE / ASSESSMENT event (all learning files unchanged)", fx.snapshot() == before, True)
    check("AC F1 original question stays PENDING, debt stays OPEN", (row_of(fx, ua)[7:8], queue_status(fx, kd)), (["PENDING"], "OPEN"))
    fx.close()


def substantive_with_self_report(skill, check):
    """F1: a real answer that also says 'I understand' stays assessable, partial or complete."""
    for outcome, more, want in (("NOT_DEMONSTRATED", ("--note", "Eksik: move_to_end olmayan durum cevaplanmadı"), "NEEDS_REVIEW"),
                                ("DEMONSTRATED", (), "UNDERSTOOD")):
        fx = Fx(skill)
        ws = fx.start()
        le, kd = fx.debt_for(ws, CONCEPT)
        ua = ask(fx, ws, Q_B, ANS_B)[1]["attempt"]
        rc, out = assess(fx, ws, ua, ANS_B, outcome, "front is the least recently used key", *more)
        check(f"AC F1 substantive answer with 'I understand' -> assessable as {outcome}", (rc, out.get("status")), (0, want))
        fx.close()


def positive(skill, check):
    """All essential requirements answered -> DEMONSTRATED; the existing record rules are unchanged."""
    fx = Fx(skill)
    ws = fx.start()
    le, kd = fx.debt_for(ws, CONCEPT)
    ua = ask(fx, ws, Q_A, COMPLETE_A)[1]["attempt"]
    rc, out = assess(fx, ws, ua, COMPLETE_A, "DEMONSTRATED", "a evicted; c is least recently used and should go")
    check("AC positive control: complete answer -> DEMONSTRATED, UNDERSTOOD, debt RESOLVED",
          (rc, out["status"], out["resolved_debt"], queue_status(fx, kd)), (0, "UNDERSTOOD", kd, "RESOLVED"))
    check("AC positive control: note stays optional for DEMONSTRATED, verify PASS", fx.w("verify")[1]["result"], "PASS")
    fx.close()


def other_concept(skill, check):
    """The repeat guard is per concept: the same wording for another concept is a different question."""
    fx = Fx(skill)
    ws = fx.start()
    fx.ask(ws, "LRU Cache", "-")
    check("AC same question text for another concept -> accepted", fx.ask(ws, "FIFO Queue", "-")[0], 0)
    fx.close()


def repeat_guard(skill, check):
    """The guard reads recorded questions only: an undelivered plan can be re-taught with its question; probes are covered."""
    fx = Fx(skill)
    ws = fx.start()
    plan(fx, ws, Q_A)
    fx.say("assistant", f"Lesson without the excerpt.\n\n{Q_A}")  # rule T not met: no question was recorded
    check("RG undelivered plan re-taught with the same question -> accepted (no question recorded yet)", plan(fx, ws, Q_A)[0], 0)
    fx.lesson(Q_A)
    rc, out = say_answer(fx, ws, COMPLETE_A)
    check("RG re-taught plan delivered once", (rc, out.get("delivery"), ualog(fx).count("| PENDING |")), (0, "DELIVERED", 1))
    assess(fx, ws, (out.get("attempt") or "-"), COMPLETE_A, "DEMONSTRATED", "a evicted; c should go")
    before = fx.snapshot()
    rc, out = fx.w("teach", "--session", ws, "--concept", CONCEPT, "--question", Q_A.upper(), "--probe")
    check("RG probe with an earlier question of the concept -> BLOCKED, nothing written",
          (rc, "already asked" in reason(out), fx.snapshot() == before), (2, True, True))
    marked = [fx.w("teach", "--session", ws, "--concept", CONCEPT, "--question", q, "--probe")
              for q in (f"_{Q_A}_", f"__{Q_A}__", Q_A.replace(" ", "_", 1))]
    check("RG underscores (markdown emphasis) do not hide a repeated question -> BLOCKED, nothing written",
          ([(rc, "already asked" in reason(out)) for rc, out in marked], fx.snapshot() == before), ([(2, True)] * 3, True))
    check("RG probe with a new question -> accepted",
          fx.w("teach", "--session", ws, "--concept", CONCEPT, "--question", "Which key leaves first after get b?", "--probe")[0], 0)
    fx.close()


def contract(skill, check):
    """TEACHING_ENGINE §8.5 completeness table: only all-requirements-correct may be DEMONSTRATED."""
    text = (skill / "references/amml/TEACHING_ENGINE.md").read_text(encoding="utf-8")
    sec = text.split("### 8.5 ", 1)[1].split("\n## ", 1)[0] if "### 8.5 " in text else ""
    rows = dict(re.findall(r"^\| (.+?) \| `([A-Z_]+)` \|$", sec, re.M))
    check("AC TEACHING_ENGINE §8.5 completeness outcomes", sorted(rows.values()),
          ["DEMONSTRATED", "NOT_DEMONSTRATED", "NOT_DEMONSTRATED", "NOT_DEMONSTRATED"])
    check("AC §8.5 only 'all essential requirements correct' maps to DEMONSTRATED",
          [k for k, v in rows.items() if v == "DEMONSTRATED"], ["Her zorunlu öğe doğru (eşdeğer anlam yeter)"])
    check("AC §7 questions name their essential requirements", "Zorunlu öğeler" in text.split("## 7. Questions", 1)[1].split("\n## ", 1)[0],
          True)


def safe_notes(skill, check):
    """F2: the §8.5 note rule and examples; the gap notes used here never name the answer key."""
    text = (skill / "references/amml/TEACHING_ENGINE.md").read_text(encoding="utf-8")
    sec = text.split("### 8.5 ", 1)[1].split("\n## ", 1)[0]
    check("AC F2 §8.5 a note must not reveal the answer", "- Not cevabı açık etmez: doğru cevap, beklenen değer, çözüm" in sec, True)
    pairs = re.findall(r"^\| ((?:Eksik|Yanlış): [^|]+?) \| ((?:Eksik|Yanlış): [^|]+?) \|$", sec, re.M)
    check("AC F2 §8.5 safe / answer-revealing note examples present", len(pairs) >= 2, True)
    check("AC F2 §8.5 safe examples do not contain the answer: no evicted key, no order",
          [s for s, _ in pairs if KEY.search(s) or "önce" in s], [])
    tpl = (skill / "templates/UNDERSTANDING_LOG_TEMPLATE.md").read_text(encoding="utf-8")
    row = next((l for l in tpl.splitlines() if l.startswith("| `note` |")), "")
    check("AC F2 UNDERSTANDING_LOG note field forbids the answer in a NOT_DEMONSTRATED note",
          "doğru cevap, beklenen değer veya çözüm yazılmaz" in row, True)
    check("AC F2 regression gap notes do not name the evicted key", [g for g in GAPS if KEY.search(g)], [])


def focused_follow_ups(skill, check):
    """F3: the §8.5 follow-up examples are one new question each, without numbered parts or the original wording."""
    text = (skill / "references/amml/TEACHING_ENGINE.md").read_text(encoding="utf-8")
    sec = text.split("### 8.5 ", 1)[1].split("\n## ", 1)[0]
    check("AC F3 §8.5 forbids numbered subquestions and extra comparisons",
          ("Numaralı alt sorular ekleme" in sec, "yeni bir karşılaştırma ekleme" in sec), (True, True))
    ex = dict(re.findall(r"^\| ([AB]): [^|]+ \| ([^|]+\?) \|$", sec, re.M))
    check("AC F3 §8.5 has a follow-up example for A and B", sorted(ex), ["A", "B"])
    check("AC F3 each example is one question: one '?', no numbering",
          {k: (v.count("?"), bool(re.search(r"(^|\s)\d+[.)]", v))) for k, v in ex.items()}, {k: (1, False) for k in ex})
    check("AC F3 regression follow-ups are the §8.5 examples", (ex.get("A"), ex.get("B")), FOLLOW_UPS)
    check("AC F3 §8.5 a follow-up requests exactly one answer (semantic rule, not a ban on 've')",
          ("Takip sorusu tam olarak bir cevap ister: eksik öğe." in sec, "Kural anlama göredir, kelimeye göre değil." in sec),
          (True, True))
    counts = re.findall(r"^\| ([^|]+\?) \| ([0-9]) \|$", sec, re.M)
    check("AC F3 §8.5 've' examples: joined inputs = 1 answer; B-fix3 shape (second result) = 2 answers",
          [(" ve " in q, n) for q, n in counts], [(True, "1"), (True, "2")])
    check("AC F3 follow-ups differ from the original questions", [f for f, q in zip(FOLLOW_UPS, (Q_A, Q_B)) if f == q], [])


GAPS = ("Eksik: senaryoda silinecek key adlandırılmadı", "Eksik: move_to_end olmayan durum cevaplanmadı")
FOLLOW_UPS = ("Kapasite 3 örneğinde move_to_end olmasaydı, d eklenince hangi key silinirdi?",
              "get a sırayı değiştirmeseydi, put c geldiğinde hangi key evict edilirdi?")


# --- SELF_REPORT and Turkish folding (D1, D8, D-F) ---------------------------------------------------------

POS = ("mantıklı", "Mantıklı", "MANTIKLI", "Mantıklı.", "makes sense", "Makes sense!", "That makes sense.", "Anladım, mantıklı.",
       "ANLADIM", "BİLİYORUM")
NEG = ("Mantıklı çünkü baştaki key en az kullanılan key.", "That makes sense because the front holds the least recently used key.",
       "Makes sense: c is evicted since a and b were read.", "ANLADIM: c silinir çünkü en eski o.")


def phrases(skill, check):
    """D8: the approved self-report phrase list, nothing more."""
    tpl = (skill / "templates/UNDERSTANDING_LOG_TEMPLATE.md").read_text(encoding="utf-8")
    sec = tpl.split("## Evidence", 1)[1].split("\n## ", 1)[0]
    got = [w for l in sec.splitlines() if "beyan" in l for w in re.findall(r'"([^"]+)"', l)]
    check("SR UNDERSTANDING_LOG self-report phrases = the approved D8 list", got, D8)


def turkish(skill, check):
    """D-F: case folding, dotless ı as i and U+0307 removed, on message and phrase; substantive answers stay assessable."""
    fx = Fx(skill)
    ws = fx.start()
    ua = ask(fx, ws, Q_A, POS[0])[1]["attempt"]  # classified ANSWER by mistake: the lexical check is the backstop
    for p in POS[1:] + NEG:
        say_answer(fx, ws, p)
    before = fx.snapshot()  # after every response is recorded
    res = {(p, o): assess(fx, ws, ua, p, o, "s", "--note", "Eksik: cevap yok") for p in POS for o in ("DEMONSTRATED", "NOT_DEMONSTRATED")}
    check("SR self-report-only messages (Turkish casing, D8 phrases) -> BLOCKED for both outcomes",
          {k: (v[0], "self-report" in reason(v[1])) for k, v in res.items()}, {k: (2, True) for k in res})
    check("SR MANTIKLI, ANLADIM and BİLİYORUM are folded like their lowercase phrases",
          {p: "self-report" in reason(res[(p, "NOT_DEMONSTRATED")][1]) for p in ("MANTIKLI", "ANLADIM", "BİLİYORUM")},
          {p: True for p in ("MANTIKLI", "ANLADIM", "BİLİYORUM")})
    neg = {n: reason(assess(fx, ws, ua, n, "NOT_DEMONSTRATED", "s")[1]) for n in NEG}  # no --note: the last guard answers
    check("SR self-report phrase with a substantive answer passes the self-report check (refused only for the missing --note)",
          {n: ("--note" in r, "self-report" in r) for n, r in neg.items()}, {n: (True, False) for n in NEG})
    check("SR refused assessments write nothing; the question stays PENDING", (fx.snapshot() == before, pending(fx)), (True, [ua]))
    fx.close()


def self_report_kind(skill, check):
    """D1: SELF_REPORT settles delivery once, keeps the question open, is never assessed; a later answer is."""
    fx = Fx(skill)
    ws = fx.start()
    le, kd = fx.debt_for(ws, CONCEPT)
    plan(fx, ws, Q_A)
    fx.lesson(Q_A)
    fx.say("user", "anladım")
    rc, out = fx.respond(ws, "anladım", "SELF_REPORT")
    ua = out.get("attempt") or "-"
    check("SR first SELF_REPORT reply settles delivery exactly once: TEACHING, QUESTION, one PENDING row",
          (rc, out.get("delivery"), ua != "-", types(fx, ws).count("TEACHING"), types(fx, ws).count("QUESTION"),
           ualog(fx).count("| PENDING |")), (0, "DELIVERED", True, 1, 1, 1))
    check("SR REPLY kind recorded as SELF_REPORT", last(fx, ws, "REPLY").get("kind"), "SELF_REPORT")
    state = fx.state_bytes()
    gist = "I get the idea now, thanks for walking me through it."  # a self-report the phrase list does not cover
    say_answer(fx, ws, gist, "SELF_REPORT")
    before = fx.snapshot()
    res = {(q, o): assess(fx, ws, ua, q, o, "s") for q in ("anladım", gist) for o in ("DEMONSTRATED", "NOT_DEMONSTRATED")}
    check("SR SELF_REPORT message never assessed, either outcome, refused for its classification (not a missing note)",
          {k: (v[0], "classified as ANSWER" in reason(v[1])) for k, v in res.items()}, {k: (2, True) for k in res})
    check("SR SELF_REPORT changes no state file; refusals write nothing; status IN_PROGRESS, debt OPEN",
          (fx.state_bytes() == state, fx.snapshot() == before, pending(fx), queue_status(fx, kd)), (True, True, [ua], "OPEN"))
    check("SR a message is classified once", fx.respond(ws, gist, "ANSWER")[0], 2)
    say_answer(fx, ws, COMPLETE_A)
    rc, out = assess(fx, ws, ua, COMPLETE_A, "DEMONSTRATED", "a evicted; c should go")
    check("SR later substantive answer assessed against the same question -> UNDERSTOOD, debt RESOLVED",
          (rc, out.get("status"), queue_status(fx, kd)), (0, "UNDERSTOOD", "RESOLVED"))
    check("SR verify PASS", fx.w("verify")[1]["result"], "PASS")
    fx.close()


# --- lesson-only repair (D3, Option A) --------------------------------------------------------------------

def repair(skill, check):
    """After DEFER ("bilmiyorum"), CLARIFY or SELF_REPORT: repair lesson, original question restated, no new question."""
    for kind, msg in (("DEFER", "Bilmiyorum."), ("CLARIFY", "What does the front of the order mean here?"), ("SELF_REPORT", "anladım")):
        fx = Fx(skill)
        ws = fx.start()
        le, kd = fx.debt_for(ws, CONCEPT)
        ua = ask(fx, ws, Q_A, msg, kind=kind)[1]["attempt"]
        rows = ualog(fx)
        before = fx.snapshot()
        rc, out = plan(fx, ws, Q_A)
        check(f"RA {kind} original question planned again as a new question -> BLOCKED, nothing written",
              (rc, "already asked" in reason(out), fx.snapshot() == before), (2, True, True))
        rc, out = repair_plan(fx, ws)
        check(f"RA {kind} lesson-only repair plan accepted (no --question)", rc, 0)
        fx.say("assistant", f"{REPAIR}\n\n{Q_A}")  # repair lesson, then the original question word for word
        rc, out = say_answer(fx, ws, COMPLETE_A)
        check(f"RA {kind} repair delivered by rule T: +1 TEACHING with its excerpt, +0 QUESTION, +0 rows, original question pending",
              (rc, out.get("delivery"), out.get("attempt"), types(fx, ws).count("TEACHING"), types(fx, ws).count("QUESTION"),
               last(fx, ws, "TEACHING").get("evidence"), ualog(fx) == rows, out.get("pending_questions")),
              (0, "DELIVERED", None, 2, 1, REPAIR, True, [ua]))
        rc, out = assess(fx, ws, ua, COMPLETE_A, "DEMONSTRATED", "a evicted; c should go")
        check(f"RA {kind} next answer assessed against the original question -> UNDERSTOOD, debt RESOLVED",
              (rc, out.get("status"), queue_status(fx, kd), last(fx, ws, "ASSESSMENT").get("answer_to")),
              (0, "UNDERSTOOD", "RESOLVED", ua))
        check(f"RA {kind} verify PASS", fx.w("verify")[1]["result"], "PASS")
        fx.close()


# --- follow-up links (D-A, D-A2) --------------------------------------------------------------------------

def follow_up_no_debt(skill, check):
    """DA-T1, T2, T4, T8: no artificial debt; --follow-up required on NEEDS_REVIEW; the link is recorded three times."""
    fx = Fx(skill)
    ws = fx.start()
    queue = fx.read(QUEUE)
    ua1 = ask(fx, ws, Q_A, ANS_A)[1]["attempt"]
    rc, out = assess(fx, ws, ua1, ANS_A, "NOT_DEMONSTRATED", "a read marks the key recent", "--note", GAPS[0])
    check("DA-T1 no-debt partial answer -> NEEDS_REVIEW; no debt created (queue bytes unchanged)",
          (rc, out.get("status"), fx.read(QUEUE) == queue), (0, "NEEDS_REVIEW", True))
    before = fx.snapshot()
    rc, out = plan(fx, ws, FOLLOW_UPS[0])
    check("DA-T2 new question on a NEEDS_REVIEW concept without --follow-up -> BLOCKED, nothing written",
          (rc, "--follow-up" in reason(out), fx.snapshot() == before), (2, True, True))
    rc1, out1 = fx.w("teach", "--session", ws, "--concept", CONCEPT, "--question", FOLLOW_UPS[0], "--probe", "--follow-up", ua1)
    rc2, out2 = repair_plan(fx, ws, "--follow-up", ua1)
    check("DA-T8 --follow-up with --probe, or on a lesson-only plan -> BLOCKED, nothing written",
          (rc1, "--follow-up" in reason(out1), rc2, "--follow-up" in reason(out2), fx.snapshot() == before), (2, True, 2, True, True))
    head = ualog(fx)
    rc, out = ask(fx, ws, FOLLOW_UPS[0], "The order stays a, b, c, so a goes first.", "--follow-up", ua1)
    check("DA-T4 valid follow-up without debt: subject_ref '-', follow_up_of on LESSON_PLANNED, TEACHING and QUESTION",
          (rc, out.get("subject_ref"), [last(fx, ws, t).get("follow_up_of") for t in ("LESSON_PLANNED", "TEACHING", "QUESTION")],
           last(fx, ws, "QUESTION").get("subject")), (0, "-", [ua1, ua1, ua1], "-"))
    new = ualog(fx).split("\n")
    added = [l for l in new if l not in head.split("\n")]
    check("DA-T4 queue unchanged; UNDERSTANDING_LOG earlier lines byte-identical, in order; one PENDING row added",
          (fx.read(QUEUE) == queue, [l for l in new if l not in added] == head.split("\n"), len(added), "| PENDING |" in added[0]),
          (True, True, 1, True))
    rc, out = assess(fx, ws, (out.get("attempt") or "-"), "a goes first", "DEMONSTRATED", "names the evicted key")
    check("DA-T4 follow-up answered -> UNDERSTOOD; verify PASS", (rc, out.get("status"), fx.w("verify")[1]["result"]),
          (0, "UNDERSTOOD", "PASS"))
    fx.close()


def follow_up_refs(skill, check):
    """DA-T3: unknown UA, another concept's question, a PENDING question, an assessment row id -> each refused."""
    fx = Fx(skill)
    ws = fx.start()
    ua1 = ask(fx, ws, Q_A, ANS_A)[1]["attempt"]
    aua1 = assess(fx, ws, ua1, ANS_A, "NOT_DEMONSTRATED", "a read marks the key recent", "--note", GAPS[0])[1].get("attempt", "-")
    other = ask(fx, ws, Q_B, ANS_B, concept="FIFO Queue")[1]["attempt"]
    assess(fx, ws, other, ANS_B, "NOT_DEMONSTRATED", "front is least recent", "--note", GAPS[1])
    open_ua = ask(fx, ws, FOLLOW_UPS[0], WAIT, "--follow-up", ua1, kind="DEFER")[1]["attempt"]
    before = fx.snapshot()
    cases = {"unknown UA": ("UA-20990101-99", "not a question"), "another concept's question": (other, "another concept"),
             "PENDING question": (open_ua, "still PENDING"), "assessment row id": (aua1, "assessment row")}
    res = {k: plan(fx, ws, FOLLOW_UPS[1], "--follow-up", ref) for k, (ref, _) in cases.items()}
    check("DA-T3 invalid --follow-up -> BLOCKED for its own reason",
          {k: (rc, cases[k][1] in reason(out)) for k, (rc, out) in res.items()}, {k: (2, True) for k in cases})
    check("DA-T3 refused follow-ups write nothing", fx.snapshot() == before, True)
    fx.close()


def follow_up_superseded(skill, check):
    """DA-T3: a DEMONSTRATED question, or a gap closed by a later DEMONSTRATED, is no follow-up target; a probe gap is."""
    fx = Fx(skill)
    ws = fx.start()
    ua1 = ask(fx, ws, Q_A, ANS_A)[1]["attempt"]
    assess(fx, ws, ua1, ANS_A, "NOT_DEMONSTRATED", "a read marks the key recent", "--note", GAPS[0])
    f1 = ask(fx, ws, FOLLOW_UPS[0], "The order stays a, b, c, so a goes first.", "--follow-up", ua1)[1]["attempt"]
    assess(fx, ws, f1, "a goes first", "DEMONSTRATED", "names the evicted key")
    probe = "After get b, which key leaves first when d arrives?"
    fx.w("teach", "--session", ws, "--concept", CONCEPT, "--question", probe, "--probe")
    fx.say("assistant", probe)
    rc, out = say_answer(fx, ws, "I think b leaves.")
    p = (out.get("attempt") or "-")
    rc, out = assess(fx, ws, p, "b leaves", "NOT_DEMONSTRATED", "names a key", "--note", "Yanlış: silinecek key")
    check("DA-T3 setup: probe gap -> NEEDS_REVIEW again", (rc, out.get("status")), (0, "NEEDS_REVIEW"))
    before = fx.snapshot()
    cases = {"was assessed DEMONSTRATED": f1, "superseded": ua1}
    res = {k: plan(fx, ws, "Which key is at the front after get b?", "--follow-up", ref) for k, ref in cases.items()}
    check("DA-T3 --follow-up of a DEMONSTRATED question, or of a gap a later DEMONSTRATED closed -> BLOCKED for its own reason, nothing written",
          ({k: (rc, k in reason(out)) for k, (rc, out) in res.items()}, fx.snapshot() == before),
          ({k: (2, True) for k in cases}, True))
    rc, out = ask(fx, ws, "Which key is at the front after get b?", "c is at the front.", "--follow-up", p)
    check("DA-T3 the gap of a probe question is a valid follow-up target", (rc, last(fx, ws, "QUESTION").get("follow_up_of")), (0, p))
    fx.close()


def follow_up_two_gaps(skill, check):
    """DA-T5: two independent gaps; each follow-up names only its own original question."""
    fx = Fx(skill)
    ws = fx.start()
    ua1 = ask(fx, ws, Q_A, WAIT, kind="DEFER")[1]["attempt"]
    ua2 = ask(fx, ws, Q_B, "Later, please.", kind="DEFER")[1]["attempt"]
    say_answer(fx, ws, ANS_A)
    assess(fx, ws, ua1, ANS_A, "NOT_DEMONSTRATED", "a read marks the key recent", "--note", GAPS[0])
    say_answer(fx, ws, ANS_B)
    assess(fx, ws, ua2, ANS_B, "NOT_DEMONSTRATED", "front is least recent", "--note", GAPS[1])
    ask(fx, ws, FOLLOW_UPS[0], WAIT, "--follow-up", ua1, kind="DEFER")
    ask(fx, ws, FOLLOW_UPS[1], "Not yet.", "--follow-up", ua2, kind="DEFER")
    check("DA-T5 each follow-up names its own gap (LESSON_PLANNED, TEACHING, QUESTION)",
          [[f.get("follow_up_of") for f in fields(fx, ws, t)] for t in ("LESSON_PLANNED", "TEACHING", "QUESTION")],
          [[None, None, ua1, ua2]] * 2 + [["-", "-", ua1, ua2]])
    check("DA-T5 verify PASS", fx.w("verify")[1]["result"], "PASS")
    fx.close()


def follow_up_existing_debt(skill, check):
    """DA-T7: a second deferral of the concept returns the same OPEN debt; the follow-up binds it and resolves it."""
    fx = Fx(skill)
    ws = fx.start()
    le, kd = fx.debt_for(ws, CONCEPT)
    ua1 = ask(fx, ws, Q_A, ANS_A)[1]["attempt"]
    assess(fx, ws, ua1, ANS_A, "NOT_DEMONSTRATED", "a read marks the key recent", "--note", GAPS[0])
    le2 = fx.w("learn-event", "--session", ws, "--concept", CONCEPT, "--domain", "ENGINEERING", "--text", "used again")[1]["event_id"]
    rc, out = fx.w("debt", "--session", ws, "--event", le2, "--priority", "LATER", "--explanation", "x", "--why", "y", "--reason", "later")
    row = next(l for l in fx.read(QUEUE).splitlines() if l.startswith(f"| {kd} |"))
    check("DA-T7 second deferral -> EXISTING_OPEN, same KD, first originating event kept",
          (rc, out.get("status"), out.get("debt"), f"| {le} |" in row), (0, "EXISTING_OPEN", kd, True))
    rc, out = ask(fx, ws, FOLLOW_UPS[0], "The order stays a, b, c, so a goes first.", "--follow-up", ua1)
    check("DA-T7 follow-up binds the existing debt and names its gap", (rc, out.get("subject_ref"), last(fx, ws, "QUESTION").get("follow_up_of")),
          (0, kd, ua1))
    rc, out = assess(fx, ws, (out.get("attempt") or "-"), "a goes first", "DEMONSTRATED", "names the evicted key")
    check("DA-T7 DEMONSTRATED resolves that debt; verify PASS",
          (rc, out.get("resolved_debt"), queue_status(fx, kd), fx.w("verify")[1]["result"]), (0, kd, "RESOLVED", "PASS"))
    fx.close()


def follow_up_contract(skill, check):
    """D-A docs: teach --follow-up, its validation and the NEEDS_REVIEW requirement are documented."""
    te = (skill / "references/amml/TEACHING_ENGINE.md").read_text(encoding="utf-8")
    wm = (skill / "references/amml/WORK_MODE.md").read_text(encoding="utf-8")
    tp = (skill / "templates/WORK_SESSION_LOG_TEMPLATE.md").read_text(encoding="utf-8")
    check("DA contract: --follow-up required for a new question on a NEEDS_REVIEW concept; no new debt",
          ("`NEEDS_REVIEW` kavrama yeni soru `--follow-up <UA-…>` ister" in te, "Takip bağı debt açmaz" in te), (True, True))
    check("DA contract: WORK_MODE teach row and writer guarantee name --follow-up; template records follow_up_of",
          (re.search(r"^\| `teach` \|.*--follow-up UA-…", wm, re.M) is not None, "`follow_up_of`" in wm, "`follow_up_of`" in tp),
          (True, True, True))


# --- DEFER paths (D-E, D-E2) ------------------------------------------------------------------------------

def defer_paths(skill, check):
    """DE-T1..T4: "devam" and "bilmiyorum" are both DEFER; the next events tell them apart."""
    reply_fields, states = [], []
    for word in ("devam", "bilmiyorum"):
        fx = Fx(skill)
        ws = fx.start()
        le, kd = fx.debt_for(ws, CONCEPT)
        ua = ask(fx, ws, Q_A, word, kind="DEFER")[1]["attempt"]
        state = fx.state_bytes()
        res = [assess(fx, ws, ua, word, o, "s")[0] for o in ("DEMONSTRATED", "NOT_DEMONSTRATED")]
        reply_fields.append(sorted(last(fx, ws, "REPLY")))
        states.append((last(fx, ws, "REPLY").get("kind"), res, fx.state_bytes() == state, pending(fx) == [ua]))
        fx.close()
    check("DE-T1 'devam' and 'bilmiyorum' are both DEFER with the same REPLY fields; never assessed; no state change",
          (reply_fields[0] == reply_fields[1], states), (True, [("DEFER", [2, 2], True, True)] * 2))

    fx = Fx(skill)  # DE-T2 devam: skip; the concept becomes debt, the question is not asked again in this work
    ws = fx.start()
    ua = ask(fx, ws, Q_A, "devam", kind="DEFER")[1]["attempt"]
    n = len(types(fx, ws))
    le = fx.w("learn-event", "--session", ws, "--concept", CONCEPT, "--domain", "ENGINEERING", "--text", "skipped")[1]["event_id"]
    rc, out = fx.w("debt", "--session", ws, "--event", le, "--priority", "LATER", "--explanation", "x", "--why", "y", "--reason", "devam")
    check("DE-T2 'devam' path: REPLY -> LEARNING_EVENT -> DEFERRED; debt OPEN; question still PENDING; no new TEACHING or QUESTION",
          (types(fx, ws)[n - 1:], queue_status(fx, out["debt"]), pending(fx), types(fx, ws).count("TEACHING"), types(fx, ws).count("QUESTION")),
          (["REPLY", "LEARNING_EVENT", "DEFERRED"], "OPEN", [ua], 1, 1))
    fx.close()

    fx = Fx(skill)  # DE-T3 bilmiyorum: gap evidence; repair lesson now, the same question
    ws = fx.start()
    le, kd = fx.debt_for(ws, CONCEPT)
    ua = ask(fx, ws, Q_A, "bilmiyorum", kind="DEFER")[1]["attempt"]
    n = len(types(fx, ws))
    repair_plan(fx, ws)
    fx.say("assistant", f"{REPAIR}\n\n{Q_A}")
    say_answer(fx, ws, COMPLETE_A)
    rc, out = assess(fx, ws, ua, COMPLETE_A, "DEMONSTRATED", "a evicted; c should go")
    check("DE-T3 'bilmiyorum' path: REPLY -> LESSON_PLANNED -> TEACHING -> REPLY -> LEARNER_RESPONSE -> ASSESSMENT; no new QUESTION",
          (types(fx, ws)[n - 1:], types(fx, ws).count("QUESTION"), last(fx, ws, "ASSESSMENT").get("answer_to"), out.get("status")),
          (["REPLY", "LESSON_PLANNED", "TEACHING", "REPLY", "LEARNER_RESPONSE", "ASSESSMENT"], 1, ua, "UNDERSTOOD"))
    fx.close()

    fx = Fx(skill)  # DE-T4 devam on a debt-bound question; the learner answers later
    ws = fx.start()
    le, kd = fx.debt_for(ws, CONCEPT)
    ua = ask(fx, ws, Q_A, "devam", kind="DEFER")[1]["attempt"]
    le2 = fx.w("learn-event", "--session", ws, "--concept", CONCEPT, "--domain", "ENGINEERING", "--text", "skipped")[1]["event_id"]
    rc, out = fx.w("debt", "--session", ws, "--event", le2, "--priority", "LATER", "--explanation", "x", "--why", "y", "--reason", "devam")
    say_answer(fx, ws, COMPLETE_A)
    rc2, out2 = assess(fx, ws, ua, COMPLETE_A, "DEMONSTRATED", "a evicted; c should go")
    check("DE-T4 'devam' on a debt-bound question: EXISTING_OPEN; a later correct answer -> UNDERSTOOD, debt RESOLVED",
          (out.get("status"), out.get("debt"), rc2, out2.get("status"), queue_status(fx, kd)), ("EXISTING_OPEN", kd, 0, "UNDERSTOOD", "RESOLVED"))
    fx.close()


def defer_contract(skill, check):
    """DE-T6, DE-T7: the contract text that tells the two DEFER paths apart, and the mixed-message rule."""
    te = (skill / "references/amml/TEACHING_ENGINE.md").read_text(encoding="utf-8")
    wm = (skill / "references/amml/WORK_MODE.md").read_text(encoding="utf-8")
    row = next((l for l in te.splitlines() if l.startswith("| `DEFER` |")), "")
    check("DE-T6 §7.1 DEFER row: 'bilmiyorum' re-teaches from basics, a skip becomes debt",
          ('"Bilmiyorum": temelden yeniden öğret' in row, "Atlama: debt (§10)" in row), (True, True))
    check("DE-T6 §4.2 a learner who does not know the term is taught from basics",
          "Öğrenen bir terimi bilmediğini söyledi: temelden başla" in te, True)
    check("DE-T6 WORK_MODE §4 'devam' at a teaching checkpoint: DEFER, debt, the open question is not asked again in this work",
          ("Mesaj `respond --kind DEFER` ile kaydedilir; soru `PENDING` kalır ve sonra cevaplanabilir." in wm,
           "Açık soru bu işte tekrar sorulmaz." in wm), (True, True))
    check("DE-T7 mixed message: an explicit skip wins over 'bilmiyorum'; a mere mention of 'devam' is not a skip",
          ("Karışık mesajda açık atlama kazanır" in te, "\"devam\" kelimesinin geçmesi veya alıntılanması atlama değildir" in te,
           "Karışık mesajda açık atlama kazanır" in wm), (True, True, True))
    check("DE-T7 no new skip phrase: the skip phrases are the existing §7.1 and WORK_MODE §4 ones",
          ("(\"sonra\", \"geç\", \"devam\"; `references/amml/WORK_MODE.md` §4: \"devam\", \"devam et\", \"continue\")" in te), True)


def self_report_contract(skill, check):
    """D1 / D3 docs: SELF_REPORT row, lesson-only repair with the original question restated, no ask command."""
    te = (skill / "references/amml/TEACHING_ENGINE.md").read_text(encoding="utf-8")
    wm = (skill / "references/amml/WORK_MODE.md").read_text(encoding="utf-8")
    tp = (skill / "templates/WORK_SESSION_LOG_TEMPLATE.md").read_text(encoding="utf-8")
    check("SR contract: §7.1 SELF_REPORT row; WORK_MODE respond rows and template REPLY row list SELF_REPORT",
          (re.search(r"^\| `SELF_REPORT` \|.*`respond --kind SELF_REPORT`", te, re.M) is not None,
           wm.count("ANSWER/DEFER/CLARIFY/UNRELATED/SELF_REPORT"), re.search(r"^\| `REPLY` \|.*`SELF_REPORT`", tp, re.M) is not None),
          (True, 2, True))
    sec = te.split("### 8.6 ", 1)[1].split("\n## ", 1)[0] if "### 8.6 " in te else ""
    check("SR contract §8.6: lesson-only repair with --evidence, original question word for word, no new QUESTION or PENDING",
          ("`--question` olmadan" in sec, "orijinal açık soru, kelimesi kelimesine aynı" in sec,
           "Yeni soru, yeni `QUESTION` veya yeni `PENDING` satırı yok." in sec, "--evidence" in sec), (True,) * 4)
    check("SR contract: no ask command in the integration docs", ("`ask`" in te, "`ask`" in wm), (False, False))


def run(skill, check):
    partial(skill, check, "A (S1-B3 eviction key)", Q_A, ANS_A,
            "If a read did not move it, a key that is read all the time could still be evicted as if it were old.",
            "A read marks the key most recently used; eviction takes the front; without the move a read key could be evicted as old.",
            GAPS[0], FOLLOW_UPS[0],
            "The order stays a, b, c, so a goes first even though it was read after c.")
    partial(skill, check, "B (S4-D2 counterfactual)", Q_B, ANS_B,
            "The front holds the key that was used least recently, because every read or write moves its key to the end.",
            "Front is the least recently used key because each read or write moves its key to the end.",
            GAPS[1], FOLLOW_UPS[1],
            "a would still be at the front and get evicted, although b is the least recently used key.")
    positive(skill, check)
    other_concept(skill, check)
    repeat_guard(skill, check)
    contract(skill, check)
    self_report(skill, check)
    substantive_with_self_report(skill, check)
    safe_notes(skill, check)
    focused_follow_ups(skill, check)
    phrases(skill, check)
    turkish(skill, check)
    self_report_kind(skill, check)
    self_report_contract(skill, check)
    repair(skill, check)
    follow_up_no_debt(skill, check)
    follow_up_refs(skill, check)
    follow_up_superseded(skill, check)
    follow_up_two_gaps(skill, check)
    follow_up_existing_debt(skill, check)
    follow_up_contract(skill, check)
    defer_paths(skill, check)
    defer_contract(skill, check)
