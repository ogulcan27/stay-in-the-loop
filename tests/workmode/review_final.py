"""Final review regressions for F-01: approval consumed by a no-op; approval superseded by a later refusal in the transcript.

Run by tests/workmode/run_tests.py. Each scenario uses the production writer against a fresh fixture project.
"""
from review_r2 import BODY, NOTE, approve, reason, write_note
from wm_fixture import ANSWER, CS, Fx

LOG = "docs/learning/sessions/{}/WORK_SESSION_LOG.md"
OTHER = BODY + "\n## Next step\nSource: UNRESOLVED\n\nRevisit TTL.\n"


def noop(skill, check):
    """A completed no-op consumes its approval without a revision; a later revision needs fresh approval."""
    fx = Fx(skill)
    ws = fx.start()
    fx.teach(ws, "LRU Cache")
    fx.ask(ws, "LRU Cache", "-")
    approve(fx, ws, "Adaptive Learning'i güncelle.", "2099-01-02T00:00:00Z")
    check("FN1 revision 1 written", write_note(fx, ws)[1]["revision"], "1")
    approve(fx, ws, "Öğrenme notlarını güncelle.", "2099-01-03T00:00:00Z")
    doc = fx.read(NOTE.format(ws))
    rc, out = write_note(fx, ws)
    check("FN1 identical body and status -> no-op, revision not incremented, note bytes unchanged",
          (rc, out["status"], out["revision"], fx.read(NOTE.format(ws)) == doc), (0, "UNCHANGED_NO_OP", 1, True))
    check("FN1 no-op consumption recorded in the session log (traceable)", "NOTE_UNCHANGED" in fx.read(LOG.format(ws)), True)
    rc, out = write_note(fx, ws, OTHER)
    check("FN1 later different body without a new approval -> BLOCKED, note unchanged",
          (rc, "no user approval" in reason(out), fx.read(NOTE.format(ws)) == doc), (2, True, True))
    rc, out = fx.w("update", "--session", ws, "--action", "approve", "--quote", "Öğrenme notlarını güncelle.")
    check("FN1 the consumed approval message cannot be credited again", (rc, "not credited" in reason(out)), (2, True))
    approve(fx, ws, "Update the learning notes.", "2099-01-04T00:00:00Z")
    rc, out = write_note(fx, ws, OTHER + "\n## Broken\n\nno source\n")
    check("FN1 failed validation does not consume the approval", (rc, fx.read(LOG.format(ws)).count("NOTE_UNCHANGED")), (2, 1))
    rc, out = write_note(fx, ws, OTHER)
    check("FN1 corrected retry under the same approval -> revision 2", (rc, out["status"], out["revision"]), (0, "UPDATED", "2"))
    approve(fx, ws, "Adaptive Learning'i güncelle.", "2099-01-05T00:00:00Z")
    rc, _ = write_note(fx, ws, OTHER, SITL_FAULT="after_journal")
    fx.w("recover", "--break-lock")
    rc2, out = write_note(fx, ws, BODY)
    check("FN1 interrupted no-op: recovery completes the consumption; later revision BLOCKED",
          (rc, fx.read(LOG.format(ws)).count("NOTE_UNCHANGED"), rc2, "no user approval" in reason(out)), (97, 2, 2, True))
    fx.close()


def superseded(skill, check):
    """A refusal or deferral sent after the approval blocks the write even before UPDATE_DEFERRED is recorded."""
    res = {}
    later = {"tr refusal": "Hayır, güncelleme.", "en refusal": "Don't update the learning notes.",
             "tr deferral": "Şimdi değil, sonra güncelleriz."}
    for k, m in later.items():
        fx = Fx(skill)
        ws = fx.start()
        approve(fx, ws, "Adaptive Learning'i güncelle.", "2099-01-02T00:00:00Z")
        fx.say("user", m, ts="2099-01-03T00:00:00Z")
        rc, out = write_note(fx, ws)
        res[k] = (rc, "explicit confirmation" in reason(out), fx.read(NOTE.format(ws)))
        fx.close()
    check("FS1 later refusal / deferral in the transcript -> note BLOCKED, ask for confirmation, nothing written", res,
          {k: (2, True, None) for k in later})

    fx = Fx(skill)
    ws = fx.start()
    approve(fx, ws, "Adaptive Learning'i güncelle.", "2099-01-02T00:00:00Z")
    fx.attach("queued_command", ts="2099-01-03T00:00:00Z", prompt="Hayır, güncelleme.")
    check("FS1 refusal queued while Claude was working -> BLOCKED", write_note(fx, ws)[0], 2)
    approve(fx, ws, "Adaptive Learning'i güncelle.", "2099-01-04T00:00:00Z")
    check("FS1 fresh explicit approval after the refusal -> UPDATED", write_note(fx, ws)[1]["status"], "UPDATED")
    approve(fx, ws, "Update the learning notes.", "2099-01-05T00:00:00Z")
    fx.say("user", ANSWER, ts="2099-01-06T00:00:00Z")
    check("FS1 unrelated later message does not cancel a valid approval", write_note(fx, ws, OTHER)[1]["status"], "UPDATED")
    approve(fx, ws, "Adaptive Learning'i güncelle, bugünlük kapatıyoruz.", "2099-01-07T00:00:00Z", None, "--closeout")
    check("FS1 approved closeout update kept", write_note(fx, ws, OTHER + "\n## Close\nSource: UNRESOLVED\n\nz\n")[1]["status"], "UPDATED")
    approve(fx, ws, "Öğrenme notlarını güncelle.", "2099-01-08T00:00:00Z")
    (fx.cfg / "projects/p" / f"{CS}.jsonl").unlink()
    rc, out = write_note(fx, ws, BODY)
    check("FS1 transcript unavailable at write time -> BLOCKED (uncertain, ask)", (rc, "explicit confirmation" in reason(out)), (2, True))
    fx.close()


def run(skill, check):
    noop(skill, check)
    superseded(skill, check)
