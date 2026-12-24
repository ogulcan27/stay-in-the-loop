"""Independent review R2 regressions: F-01 update authorization, F-02 concept / subject binding, F-03 note consistency.

Run by tests/workmode/run_tests.py. Each scenario uses the production writer against a fresh fixture project.
"""
from wm_fixture import ANSWER, CS, CS2, Fx

NOTE = "docs/learning/sessions/{}/ADAPTIVE_LEARNING.md"
BODY = "## Recency order\nSource: SESSION (E-0001)\nPresentation: CAUSAL_CHAIN\n\nread -> move to end -> evict head\n"


def write_note(fx, ws, body=BODY, **env):
    cand = fx.proj / f"docs/learning/sessions/{ws}/ADAPTIVE_LEARNING.candidate.md"
    cand.write_text(body, encoding="utf-8")
    return fx.w("note", "--session", ws, "--file", str(cand), **env)


def approve(fx, ws, message, ts, quote=None, *more):
    fx.say("user", message, ts=ts)
    return fx.w("update", "--session", ws, "--action", "approve", "--quote", quote or message, *more)


def reason(out):
    return (out or {}).get("reason", "")


def f01(skill, check):
    """F-01: transcript authorship is necessary but not sufficient for update approval."""
    fx = Fx(skill)
    ws = fx.start()
    refusal = "Adaptive Learning notlarını güncelleme; bu oturumda istemiyorum."
    rc, out = approve(fx, ws, refusal, "2099-01-02T00:00:00Z")
    check("F01 explicit refusal is not an approval -> BLOCKED as a refusal (record as defer)",
          (rc, "refuses or defers" in reason(out), "UPDATE_APPROVED" in fx.read(f"docs/learning/sessions/{ws}/WORK_SESSION_LOG.md")),
          (2, True, False))
    check("F01 refusal: note write BLOCKED, no note file", (write_note(fx, ws)[0], fx.read(NOTE.format(ws))), (2, None))
    msgs = {"deferral": "Şimdi değil, sonra güncelleriz.", "english refusal": "Don't update the learning notes.",
            "english deferral": "Not now, update adaptive learning later.", "unrelated answer": ANSWER,
            "ambiguous": "Notlara bir bakalım mı?", "bare confirmation without suggestion": "Evet."}
    res = {}
    for i, (k, m) in enumerate(msgs.items()):
        rc, out = approve(fx, ws, m, f"2099-01-03T00:00:0{i}Z")
        res[k] = (rc, "refuses or defers" in reason(out))
    refusals = ("deferral", "english refusal", "english deferral")
    check("F01 refusal, deferral, unrelated, ambiguous and unprompted confirmation rejected; refusals named as such", res,
          {k: (2, k in refusals) for k in msgs})
    rc, out = approve(fx, ws, "Notlara bir bakalım mı?", "2099-01-03T00:00:09Z")
    check("F01 ambiguous -> reason asks for an explicit confirmation", "explicit" in reason(out), True)
    rc, out = approve(fx, ws, "Adaptive Learning'i güncelle, sonra da testleri çalıştır.", "2099-01-03T00:00:10Z",
                      "Adaptive Learning'i güncelle")
    check("F01 quote cut from a longer message: the whole message is classified", rc, 2)
    good = {"tr explicit": "Adaptive Learning'i güncelle.", "tr notes + filler": "Öğrenme notlarını güncelle lütfen",
            "en explicit": "Update the learning notes."}
    res = {}
    for i, (k, m) in enumerate(good.items()):
        res[k] = approve(fx, ws, m, f"2099-01-04T00:00:0{i}Z")[0]
        write_note(fx, ws, BODY + f"\n## Step {i}\nSource: UNRESOLVED\n\nx\n")
    check("F01 supported explicit requests accepted", res, {k: 0 for k in good})
    rc, out = fx.w("update", "--session", ws, "--action", "approve", "--quote", "Update the learning notes.")
    check("F01 consumed approval cannot authorize a later revision", (rc, "not credited" in reason(out)), (2, True))
    fx.w("update", "--session", ws, "--action", "suggest", "--text", "milestone")
    check("F01 confirmation after an open suggestion accepted", approve(fx, ws, "Evet", "2099-01-05T00:00:00Z")[0], 0)
    check("F01 same message cannot approve twice", fx.w("update", "--session", ws, "--action", "approve", "--quote", "Evet")[0], 2)
    fx.w("update", "--session", ws, "--action", "defer", "--text", "user deferred")
    rc, out = write_note(fx, ws, BODY + "\n## Later\nSource: UNRESOLVED\n\ny\n")
    check("F01 approval superseded by a later deferral -> note BLOCKED", (rc, "deferred" in reason(out)), (2, True))
    check("F01 confirmation after a deferred suggestion rejected", approve(fx, ws, "Evet, güncelle.", "2099-01-06T00:00:00Z")[0], 2)
    rc, _ = approve(fx, ws, "Adaptive Learning'i güncelle, bugünlük kapatıyoruz.", "2099-01-07T00:00:00Z", None, "--closeout")
    check("F01 closeout request accepted", rc, 0)
    fx.say("user", "Adaptive Learning'i güncelle.", ts="2099-01-08T00:00:00Z", cs=CS2)
    rc, out = fx.w("update", "--session", ws, "--action", "approve", "--quote", "Adaptive Learning'i güncelle.", cs=CS2)
    check("F01 approval from another Claude session -> BLOCKED", rc, 2)
    fx.close()


def concept_file(fx, cid, name, status="ACTIVE", appearances="-", aliases="-"):
    d = fx.proj / "docs/learning/concepts"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{cid}.md").write_text(f"# Concept Home — {name}\n\n## Identity\n\n```text\nConcept ID:     {cid}\nCanonical Name: {name}\n"
                                 f"Aliases:        {aliases}\nStatus:         {status}\nHome Mode:      LOCAL_TEMPORARY\n"
                                 f"Project Appearances: {appearances}\n```\n", encoding="utf-8")


def pass_event(fx, le):
    d = fx.proj / "docs/learning/passes/LP-01"
    d.mkdir(parents=True, exist_ok=True)
    (d / "LEARNING_PASS.md").write_text(f"# Learning Pass\n\n## Learning Events\n\n### {le} — historical event\n\n```text\nEvent ID: {le}\n```\n",
                                        encoding="utf-8")


def f02(skill, check):
    """F-02: identity is resolved through CH / LE records, not by name alone; ambiguity fails safely."""
    fx = Fx(skill)
    ws = fx.start()
    concept_file(fx, "CH-aaaa0001", "Consistent Hashing")
    concept_file(fx, "CH-aaaa0002", "Consistent Hashing")
    before = fx.state_bytes()
    rc1, out1 = fx.ask(ws, "Consistent Hashing", "CH-aaaa0001")
    rc2, out2 = fx.ask(ws, "Consistent Hashing", "CH-aaaa0002")
    check("F02 same Canonical Name on two ACTIVE identities -> BLOCKED (P-05), nothing written",
          (rc1, rc2, "P-05" in reason(out1), fx.state_bytes() == before), (2, 2, True, True))
    check("F02 ambiguous identity also blocks learning events", fx.w("learn-event", "--session", ws, "--concept", "Consistent Hashing",
                                                                    "--domain", "THEORY", "--text", "x")[0], 2)
    fx.close()

    fx = Fx(skill)
    ws = fx.start()
    concept_file(fx, "CH-bbbb0001", "Bloom Filter", aliases="approximate set")
    concept_file(fx, "CH-bbbb0002", "Bloom Filter", status="MERGED")
    fx.teach(ws, "Bloom Filter")
    rc, out = fx.ask(ws, "Bloom Filter", "CH-bbbb0001")
    check("F02 one ACTIVE + one MERGED identity: valid CH binding kept", (rc, out["subject_ref"]), (0, "CH-bbbb0001"))
    q2 = "Why can a Bloom filter report a false 'yes' but never a false 'no'?"  # a new question: the first one is recorded
    fx.teach(ws, "Bloom Filter", question=q2)
    rc, out = fx.ask(ws, "Bloom Filter", "CH-bbbb0002", question=q2)
    check("F02 MERGED identity cannot be a subject", (rc, "is not an ACTIVE concept identity" in reason(out)), (2, True))
    rc, out = fx.ask(ws, "Approximate Set", "-")
    check("F02 concept name = alias of another identity -> BLOCKED (P-06)", (rc, "P-06" in reason(out)), (2, True))
    pass_event(fx, "LE-LP01-01")
    fx.teach(ws, "Rate Limiter")
    rc, out = fx.ask(ws, "Rate Limiter", "LE-LP01-01")
    check("F02 historical LE not linked to the concept -> BLOCKED", rc, 2)
    concept_file(fx, "CH-bbbb0003", "Rate Limiter", appearances="LE-LP01-01")
    fx.teach(ws, "Rate Limiter")
    check("F02 historical LE linked by its Concept Home -> accepted", fx.ask(ws, "Rate Limiter", "LE-LP01-01")[0], 0)
    fx.teach(ws, "Token Bucket")
    check("F02 unknown LE -> BLOCKED", fx.ask(ws, "Token Bucket", "LE-LP01-99")[0], 2)
    fx.teach(ws, "Token Bucket")
    check("F02 non-debt attempt without subject kept", fx.ask(ws, "Token Bucket", "-")[0], 0)
    le, kd = fx.debt_for(ws, "Sliding Window")
    fx.teach(ws, "Sliding Window")
    check("F02 valid KD binding kept", fx.ask(ws, "Sliding Window", "auto")[1]["subject_ref"], kd)
    home = fx.proj / "docs/learning/concepts/CH-bbbb0004.md"
    concept_file(fx, "CH-bbbb0004", "Leaky Bucket")
    rows = "\n## Project Appearances\n\n| project_id | project_name | event_id | learning_pass_id | experience_id | date |\n|---|---|---|---|---|---|\n"
    home.write_text(home.read_text(encoding="utf-8") + rows + "| PRJ-other | other | LE-LP01-02 | LP-01 | - | 2099-01-01 |\n", encoding="utf-8")
    pass_event(fx, "LE-LP01-02")
    fx.teach(ws, "Leaky Bucket")
    check("F02 Concept Home appearance of another project does not link the LE", fx.ask(ws, "Leaky Bucket", "LE-LP01-02")[0], 2)
    home.write_text(home.read_text(encoding="utf-8") + "| PRJ-0000test | test | LE-LP01-02 | LP-01 | - | 2099-01-01 |\n", encoding="utf-8")
    fx.teach(ws, "Leaky Bucket")
    check("F02 Concept Home appearance of this project links the LE", fx.ask(ws, "Leaky Bucket", "LE-LP01-02")[0], 0)
    fx.close()

    fx = Fx(skill)
    ws = fx.start()
    lib = fx.tmp / "library"
    (lib / "registry").mkdir(parents=True)
    (lib / "registry/CONCEPT_REGISTRY.md").write_text(
        "# Concept Registry\n\n## Concepts\n\n| Concept ID | Canonical Name | Aliases | Short Meaning | Home | Status |\n|---|---|---|---|---|---|\n"
        "| CH-cccc0001 | Cache Stampede | Thundering Herd | many misses at once | concepts/CH-cccc0001.md | ACTIVE |\n", encoding="utf-8")
    cfg = fx.proj / "docs/learning/state/LEARNING_CONFIG.md"
    cfg.write_text(cfg.read_text(encoding="utf-8") + f"personal_library_path: {lib.as_posix()}\n", encoding="utf-8")
    concept_file(fx, "CH-cccc0001", "Thundering Herd")  # pointer label not yet refreshed after a rename (06 P-24)
    fx.teach(ws, "Cache Stampede")
    check("F02 renamed concept: registry name binds the CH", fx.ask(ws, "Cache Stampede", "CH-cccc0001")[0], 0)
    check("F02 renamed concept: old label is an alias, not a second identity", fx.ask(ws, "Thundering Herd", "CH-cccc0001")[0], 2)
    fx.close()

    fx = Fx(skill)
    ws1 = fx.start()
    fx.teach(ws1, "LRU Cache")
    q = fx.ask(ws1, "LRU Cache", "-")[1]["attempt"]
    fx.w("work", "stop", "--session", ws1, "--reason", "done")
    ws2 = fx.start(cs=CS2)
    fx.say("user", ANSWER, cs=CS2)
    rc, out = fx.assess(ws2, q, ANSWER, cs=CS2)
    check("F02 question of another work session cannot be assessed here", (rc, "not a question of" in reason(out)), (2, True))
    fx.close()


def f03(skill, check):
    """F-03: an approved update reflects the current derived status and debt; SUPPLEMENTARY needs a source."""
    fx = Fx(skill)
    ws = fx.start()
    fx.teach(ws, "LRU Cache")
    q = fx.ask(ws, "LRU Cache", "-")[1]["attempt"]
    approve(fx, ws, "Adaptive Learning'i güncelle.", "2099-01-02T00:00:00Z")
    write_note(fx, ws)
    check("F03 first note shows IN_PROGRESS", "| LRU Cache | IN_PROGRESS | - |" in fx.read(NOTE.format(ws)), True)
    fx.say("user", ANSWER, ts="2099-01-03T00:00:00Z")
    fx.assess(ws, q, ANSWER)
    approve(fx, ws, "Öğrenme notlarını güncelle.", "2099-01-04T00:00:00Z")
    state = fx.state_bytes()
    rc, out = write_note(fx, ws)
    doc = fx.read(NOTE.format(ws))
    check("F03 status-only change: same body, approved -> revision 2 with current status",
          ((out or {}).get("status"), (out or {}).get("revision"), "| LRU Cache | UNDERSTOOD | - |" in doc), ("UPDATED", "2", True))
    check("F03 revision records a STATUS change with the unchanged body hash",
          [r.split("|")[5].strip() for r in doc.split("## Revisions")[1].strip().split("\n")[2:]], ["BODY", "STATUS"])
    check("F03 note generation leaves authoritative state unchanged", fx.state_bytes(), state)
    approve(fx, ws, "Update the learning notes.", "2099-01-05T00:00:00Z")
    check("F03 unchanged body and status -> legitimate no-op", write_note(fx, ws)[1]["status"], "UNCHANGED_NO_OP")
    fx.teach(ws, "Write-through Cache")
    fx.ask(ws, "Write-through Cache", "-")
    approve(fx, ws, "Adaptive Learning'i güncelle.", "2099-01-06T00:00:00Z")
    write_note(fx, ws)
    row = "| Write-through Cache | IN_PROGRESS |"
    first = fx.read(NOTE.format(ws)).split(row)[1].split("\n")[0]
    le, kd = fx.debt_for(ws, "Write-through Cache")
    approve(fx, ws, "Öğrenme notlarını güncelle.", "2099-01-07T00:00:00Z")
    rc, out = write_note(fx, ws)
    doc = fx.read(NOTE.format(ws))
    check("F03 debt-only change (status unchanged) reflected", ((out or {}).get("status"), first, doc.split(row)[1].split("\n")[0]),
          ("UPDATED", " - |", f" {kd} |"))
    approve(fx, ws, "Update adaptive learning.", "2099-01-08T00:00:00Z")
    bad = {"no reference": "## Extra\nSource: SUPPLEMENTARY\n\nx\n", "empty reference": "## Extra\nSource: SUPPLEMENTARY ()\n\nx\n",
           "blank reference": "## Extra\nSource: SUPPLEMENTARY (  )\n\nx\n"}
    check("F03 SUPPLEMENTARY without a source reference rejected", {k: write_note(fx, ws, v)[0] for k, v in bad.items()}, {k: 2 for k in bad})
    check("F03 SUPPLEMENTARY with a source accepted", write_note(fx, ws, BODY + "\n## Extra\nSource: SUPPLEMENTARY (api/cache.py)\n\nx\n")[0], 0)
    fx.close()

    fx = Fx(skill)
    ws = fx.start()
    fx.teach(ws, "LRU Cache")
    q = fx.ask(ws, "LRU Cache", "-")[1]["attempt"]
    approve(fx, ws, "Adaptive Learning'i güncelle.", "2099-01-02T00:00:00Z")
    write_note(fx, ws)
    fx.say("user", ANSWER, ts="2099-01-03T00:00:00Z")
    fx.assess(ws, q, ANSWER)
    approve(fx, ws, "Öğrenme notlarını güncelle.", "2099-01-04T00:00:00Z")
    rc, _ = write_note(fx, ws, SITL_FAULT="after_journal")
    fx.w("recover", "--break-lock")
    check("F03 interrupted status-only update completed by recovery", (rc, "| LRU Cache | UNDERSTOOD | - |" in fx.read(NOTE.format(ws))), (97, True))
    fx.close()


def run(skill, check):
    f01(skill, check)
    f02(skill, check)
    f03(skill, check)
