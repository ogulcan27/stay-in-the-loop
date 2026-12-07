# G2 readiness record (CLS-24 / CLS-25)

**G2 is not approved.** This record is input to the independent review and to the user's decision. It contains no approval and no recommendation.

## Binding definition

| Source | Text (summary) |
|---|---|
| AMML v0.3.2 `07_E07_PILOT_READINESS_PLAN.md` §6 | "G2 Implementation readiness — The pilot overlay (session instructions, log template) exists and is checked". Status there: NOT READY |
| S2 `10_OPEN_DECISIONS.md` OD-17 | Only the user decides G2, after the independent review. The S-S2 §5 condition "all required scenarios PASS" was not met (R5 PARTIAL) |
| S2 independent review `00_REVIEW_VERDICT.md` | S2 PARTIAL, corrective work required. Blocking: S2-F01 (TEACH_AFTER vs Review order undefined), S2-F02 (recovery without record). Readiness for G2: not ready |

Under Architecture B the object of G2 changes: the pilot overlay is replaced by this skill (`references/amml/`, templates, writer). G3–G5 (work item authorization, live run, learner) are out of scope.

## Criteria and evidence

| # | Criterion | Evidence in this candidate | State |
|---|---|---|---|
| 1 | Teaching instructions exist | `references/amml/TEACHING_ENGINE.md`, `WORK_MODE.md`, `ADAPTIVE_LEARNING_UPDATE.md` | PRESENT |
| 2 | Log template exists | `templates/WORK_SESSION_LOG_TEMPLATE.md`, `ADAPTIVE_LEARNING_TEMPLATE.md` | PRESENT |
| 3 | Instructions and templates are checked | static suite (references, language, portability), workmode suite, mutations WM-M1..M19 | See final run log |
| 4 | S2-F01 addressed | WORK_MODE §4, §10: verified work first; learning never gates work unless criteria or the user say so; two-part report | DESIGN ONLY: not tested with a live learner |
| 5 | S2-F02 addressed | Deterministic `work resume` recovery view; hook reminder after compaction; writer recovery with journal | TESTED (fixtures, runtime check); live learner NOT RUN |
| 6 | S2-F05 (unlabelled status) addressed | Writer credits status only from a transcript-verified learner quote; note status is derived | TESTED (fixtures) |
| 7 | All required scenarios PASS (S-S2 §5) | S2 scenarios were not rerun (integration assessment §6). This candidate has its own suites only | NOT MET as defined; needs the user's ruling on what replaces S2 |
| 8 | Independent review | Not done | PENDING |
| 9 | Real-user pilot | Not done (out of scope) | NOT RUN |

## Known limits relevant to G2

- When to teach, question quality and answer judgment are instruction-only (model judgment). No test measures learning gain.
- Evidence crediting depends on the Claude Code transcript format (verified on 2.1.335).
- The runtime check used a scripted test learner, not a person.
