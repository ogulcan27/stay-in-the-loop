"""Assessment completeness regressions (G2 verification false positives, S1-B3 and S4-D2).

Questions and learner answers are the original G2 runtime texts. The writer does not judge meaning: these tests
check the record path a correct completeness judgment must take (NOT_DEMONSTRATED keeps the debt open and names
the gap, the repair question is new) and the contract text that tells Claude how to judge.
"""
import re

from wm_fixture import Fx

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
T2 = "2099-01-03T00:00:00Z"


def queue_status(fx, kd):
    line = next(l for l in fx.read("docs/learning/state/LEARNING_QUEUE.md").splitlines() if l.startswith(f"| {kd} |"))
    return [c.strip() for c in line.strip("|").split("|")][7]


def ask(fx, ws, question, *more):
    return fx.w("ask", "--session", ws, "--concept", CONCEPT, "--subject", "auto", "--question", question, *more)


def assess(fx, ws, ua, quote, outcome, summary, *more):
    return fx.w("assess", "--session", ws, "--answer-to", ua, "--outcome", outcome, "--kind", "REASONING", "--quote", quote,
                "--summary", summary, *more)


def partial(skill, check, tag, question, answer, quote, summary, gap, follow_up, follow_answer):
    """Original partial answer -> NOT_DEMONSTRATED with the gap named; targeted new question; complete answer closes the debt."""
    fx = Fx(skill)
    ws = fx.start()
    le, kd = fx.debt_for(ws, CONCEPT)
    ua = ask(fx, ws, question)[1]["attempt"]
    fx.say("user", answer)
    state = fx.state_bytes()
    rc, out = assess(fx, ws, ua, quote, "NOT_DEMONSTRATED", summary)
    check(f"AC {tag} NOT_DEMONSTRATED without the missing requirement in --note -> BLOCKED, nothing written",
          (rc, "note" in out.get("reason", ""), fx.state_bytes() == state), (2, True, True))
    rc, out = assess(fx, ws, ua, quote, "NOT_DEMONSTRATED", summary, "--note", gap)
    check(f"AC {tag} partial answer -> NOT_DEMONSTRATED, NEEDS_REVIEW, debt stays OPEN",
          (rc, out.get("status"), out.get("resolved_debt"), queue_status(fx, kd)), (0, "NEEDS_REVIEW", None, "OPEN"))
    row = next((l for l in fx.read("docs/learning/state/UNDERSTANDING_LOG.md").splitlines() if l.startswith(f"| {out.get('attempt')} |")), "")
    check(f"AC {tag} correct part kept in learner_evidence, gap named in note", (summary in row, gap in row), (True, True))
    for variant in (question, "  " + question.lower().replace(",", " ,") + "  "):
        rc, out = ask(fx, ws, variant)
        check(f"AC {tag} original question repeated ({'verbatim' if variant == question else 'case / spacing / punctuation'}) -> BLOCKED",
              (rc, "already asked" in out.get("reason", "")), (2, True))
    rc, out = ask(fx, ws, follow_up)
    check(f"AC {tag} targeted follow-up question accepted, bound to the same OPEN debt", (rc, out.get("subject_ref")), (0, kd))
    fx.say("user", follow_answer, ts=T2)
    rc, out = assess(fx, ws, out.get("attempt", "-"), follow_answer, "DEMONSTRATED", "names the evicted key and why it breaks LRU")
    check(f"AC {tag} complete answer to the follow-up -> UNDERSTOOD, debt RESOLVED", (rc, out.get("status"), queue_status(fx, kd)),
          (0, "UNDERSTOOD", "RESOLVED"))
    check(f"AC {tag} verify PASS", fx.w("verify")[1]["result"], "PASS")
    fx.close()


def row_of(fx, ua):
    log = fx.read("docs/learning/state/UNDERSTANDING_LOG.md") or ""
    line = next((l for l in log.splitlines() if l.startswith(f"| {ua} |")), "")
    return [c.strip() for c in line.strip("|").split("|")] if line else []


def self_report(skill, check):
    """F1: a self-report-only message is not an answer for either outcome; the question stays open."""
    fx = Fx(skill)
    ws = fx.start()
    le, kd = fx.debt_for(ws, CONCEPT)
    ua = ask(fx, ws, Q_A)[1]["attempt"]
    fx.say("user", "anladım")
    fx.say("user", "I understand.")
    before = fx.snapshot()
    cases = {"DEMONSTRATED 'anladım'": assess(fx, ws, ua, "anladım", "DEMONSTRATED", "s"),
             "NOT_DEMONSTRATED 'anladım'": assess(fx, ws, ua, "anladım", "NOT_DEMONSTRATED", "s", "--note", "Eksik: cevap yok"),
             "NOT_DEMONSTRATED 'I understand.'": assess(fx, ws, ua, "I understand.", "NOT_DEMONSTRATED", "s", "--note", "Eksik: cevap yok")}
    check("AC F1 self-report-only quote -> BLOCKED for both outcomes",
          {k: (v[0], "self-report" in v[1].get("reason", "")) for k, v in cases.items()}, {k: (2, True) for k in cases})
    after = fx.snapshot()
    check("AC F1 no assessment row, no LEARNER_RESPONSE / ASSESSMENT event (all learning files unchanged)", after == before, True)
    check("AC F1 original question stays PENDING, debt stays OPEN", (row_of(fx, ua)[7:8], queue_status(fx, kd)), (["PENDING"], "OPEN"))
    fx.close()


def substantive_with_self_report(skill, check):
    """F1: a real answer that also says 'I understand' stays assessable, partial or complete."""
    for outcome, more, want in (("NOT_DEMONSTRATED", ("--note", "Eksik: move_to_end olmayan durum cevaplanmadı"), "NEEDS_REVIEW"),
                                ("DEMONSTRATED", (), "UNDERSTOOD")):
        fx = Fx(skill)
        ws = fx.start()
        le, kd = fx.debt_for(ws, CONCEPT)
        ua = ask(fx, ws, Q_B)[1]["attempt"]
        fx.say("user", ANS_B)
        rc, out = assess(fx, ws, ua, ANS_B, outcome, "front is the least recently used key", *more)
        check(f"AC F1 substantive answer with 'I understand' -> assessable as {outcome}", (rc, out.get("status")), (0, want))
        fx.close()


def positive(skill, check):
    """All essential requirements answered -> DEMONSTRATED; the existing record rules are unchanged."""
    fx = Fx(skill)
    ws = fx.start()
    le, kd = fx.debt_for(ws, CONCEPT)
    ua = ask(fx, ws, Q_A)[1]["attempt"]
    answer = ("Without move_to_end the order stays a, b, c, so a is evicted. That is wrong for LRU: a and b were just read, "
              "c is the least recently used key and should go.")
    fx.say("user", answer)
    rc, out = assess(fx, ws, ua, answer, "DEMONSTRATED", "a evicted; c is least recently used and should go")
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
    contract(skill, check)
    self_report(skill, check)
    substantive_with_self_report(skill, check)
    safe_notes(skill, check)
    focused_follow_ups(skill, check)
