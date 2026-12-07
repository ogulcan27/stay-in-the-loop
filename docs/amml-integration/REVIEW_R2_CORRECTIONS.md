# Independent review R2 corrections

Scope: findings F-01, F-02 and F-03 only. Accepted R1 architecture unchanged. G2 not approved.

| Finding | Root cause (R1) | Correction | Tests |
|---|---|---|---|
| F-01 update authorization | `update --action approve` checked only that the quote is a user message after the last revision | Whole message classified by `references/amml/ADAPTIVE_LEARNING_UPDATE.md` §2 (Refusal, Explicit, Closeout, Confirm only after an open suggestion; everything else ambiguous, ask once). An approval message counts once; a later `UPDATE_DEFERRED` supersedes it | `tests/workmode/review_r2.py` f01; WM-M21..M27 |
| F-02 concept and subject binding | Status keyed by name with no identity check; historical LE accepted if it exists in any pass; any PENDING question assessable | `sitl_contract.identities` reads existing identity sources (project concept files, personal registry when readable). P-05 / P-06 conflicts block learning records for that name. CH subject must be an ACTIVE identity of that name. Historical LE must be linked to exactly this concept by queue §B, Concept Home / pointer appearances or the graph. A question is assessed only in its own work session | f02; WM-M28..M34 |
| F-03 note consistency | No-op decided on body alone; SUPPLEMENTARY source optional in the writer | No-op only when body and derived status / debt table are unchanged; revision `change` = BODY, STATUS or BODY+STATUS. SUPPLEMENTARY requires a non-empty source | f03; WM-M35..M36 |

Limits:

- The approval classifier is a fixed word table. It does not understand free language; anything outside the table is ambiguous and needs an explicit confirmation.
- Identity resolution reads the personal registry only when `personal_library_path` is configured and readable; otherwise project concept files are the source.
- Existing UNDERSTANDING_LOG rows are not rewritten. Status remains keyed by `concept` (I-1); ambiguous names are blocked instead of re-keyed.
