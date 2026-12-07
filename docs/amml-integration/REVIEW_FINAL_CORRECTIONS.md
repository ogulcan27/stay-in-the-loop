# Final review corrections: F-01 approval lifecycle

Scope: the two remaining F-01 cases only. F-02 and F-03 were accepted in the R2 review. Architecture unchanged. G2 not approved.

| Case | Root cause (R2) | Correction | Tests |
|---|---|---|---|
| Approval not consumed by a no-op | `cmd_note` returned `UNCHANGED_NO_OP` before recording anything, so the approval stayed "after the last completed update" and authorized a later, different revision | The no-op writes a `NOTE_UNCHANGED` session-log event (same revision number, approval id, body hash) through the journaled transaction. `NOTE_UPDATED` and `NOTE_UNCHANGED` both complete an update request and consume its approval. No note revision is written. A candidate rejected by validation consumes nothing and can be corrected and retried | `tests/workmode/review_final.py` noop; WM-M24 (repointed), WM-M37, WM-M38 |
| Approval superseded before the write | Only a recorded `UPDATE_DEFERRED` superseded an approval; a refusal in the transcript that Claude had not yet recorded was ignored | Before writing, `still_approved` re-reads the learner messages sent since the approval (`sitl_session.learner_messages_since`) and classifies each with the existing §2 table. Any `Refusal` message, or an unavailable transcript, blocks the write and asks once for an explicit confirmation. A fresh explicit approval sent after the refusal is valid | review_final superseded; WM-M39..M41 |

Limits:

- The re-check is a conservative word check, not language understanding: a later work message containing a refusal word (for example "not") also requires a fresh confirmation.
- `NOTE_UNCHANGED` is a new writer-owned session-log event type (`templates/WORK_SESSION_LOG_TEMPLATE.md`); no migration is needed because older logs simply do not contain it.
