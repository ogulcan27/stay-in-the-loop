# AMML → Stay in the Loop provenance (CLS-24 / CLS-25)

Status: candidate for independent review. Not accepted. G2 not approved.

Source archives were read only. Nothing in them was changed or copied whole. The review ZIP has their local paths and SHA-256 values in `SOURCE_REQUIREMENTS.md`.

| Short name | Source |
|---|---|
| SPEC | AMML v0.3.2 consolidated design spec (`AMML_V032_CONSOLIDATION_20261110_1555/03_…DESIGN_SPEC_DRAFT.md`) |
| PLAN | AMML v0.3.2 E-07 pilot readiness plan (`…/07_E07_PILOT_READINESS_PLAN.md`), gate G2 in §6 |
| OV | S2.1 pilot overlay v0.1.3 candidate (`AMML_S2_1_RUN_20261119_1600/…/02_PILOT_OVERLAY_E07_v0.1.3_CANDIDATE.md`) |
| IA | AMML × Stay in the Loop integration assessment (X-1..X-7, §3.3, §6, §7) |
| S2R | S2 independent review (`REVIEW_20261119_S2_IND/00_REVIEW_VERDICT.md`); S2 `10_OPEN_DECISIONS.md` OD-17 |
| I-1 | CLS-23 unified learning contract (commit `97cbc9a`, R2 review ZIP `a19db7f7…87a607f8`) |

Disposition: **REUSED** (rule kept, wording adapted to the skill), **ADAPTED** (rule kept, mechanism changed), **SUPERSEDED** (replaced by a skill mechanism), **DEFERRED** (not in this scope), **DROPPED** (pilot apparatus only).

## Teaching engine (`references/amml/TEACHING_ENGINE.md`)

| Capability | Source | Destination | Disposition | Reason |
|---|---|---|---|---|
| Five teaching modes, first-match order | SPEC §5; OV-M1..M6, OV-M14 | §4 | REUSED | Accepted general-purpose modes (D-19) |
| Checkpoint factors, routine never teaches | SPEC §6.1–6.2; OV-D1, D2, D4, D4a | §5 | REUSED | D-16 |
| Intensity STANDARD / LIGHT / DEEP, per-task override | SPEC §6.3; OV-M8, M9 | §5 | REUSED | D-16 |
| Core Teaching Loop | SPEC §7; OV-Q1 | §6 | ADAPTED | Step names Basit / Benzetme / Proje bağlamı; ULA L0–L4 stay canonical (IA X-5) |
| Three domains: Theory, Engineering, System Design | SPEC §14 (domain independence) | §2 | ADAPTED | Domains are a label on events and questions; one loop for all |
| One focused, non-leading question; turn ends | SPEC §13; OV-Q2, Q3, W8, S1, S2 | §7 | REUSED | — |
| Evidence only from the learner's answer; self-report is not evidence | SPEC §8; OV-Q4; IA X-4 | §8.1 | REUSED | Same rule as I-1 |
| Runtime evidence check (quote in transcript, after question, not copied) | new | §8.2, `scripts/sitl_session.py` | NEW | S2R found status rows written without learner evidence (S2-F05); the rule is now enforced, not only instructed |
| Five-cause audit before diagnosing the learner | SPEC §10.1; OV-Q5, M7 | §8.3 | REUSED | PROPOSED in SPEC; kept as instruction |
| Repair with a changed representation | SPEC §10.2; OV-Q6 | §8.4 | REUSED | — |
| No re-asking UNDERSTOOD concepts, optional probe | OV-Q7 | §9, writer `teach --probe` | REUSED + enforced | — |
| Deferral creates learning debt | SPEC §8.4; OV-L1, L2, M13, W7a | §10 | ADAPTED | Debt goes to queue §B (one authority), not a pilot register (OV-L4 SUPERSEDED) |

## Work Mode (`references/amml/WORK_MODE.md`)

| Capability | Source | Destination | Disposition | Reason |
|---|---|---|---|---|
| Explicit activation, third state | IA X-1; OV-A1 | §1–§2, SKILL.md | ADAPTED | `/stay-in-the-loop work`; `disable-model-invocation` unchanged |
| Activation persists in the session | IA §6 (D-5) | §3, frontmatter `UserPromptSubmit` hook | NEW | Verified runtime mechanism (RUNTIME_EVIDENCE.md) |
| No authority inherited by a new session | OV-A8 (D-S2.1-01 undecided) | §3, §11 | ADAPTED | New session = no hook; resume only on explicit user command (conservative default) |
| Reply kinds separate; learning reply is not work authorization | SPEC §10.3; OV-R1..R4; IA §6 (D-7) | §5 | REUSED | Default from IA §6: Work Mode grants no state-changing authority |
| Work and learning ledgers separate; task-end two-part report | SPEC §3, §11; OV-T1..T3, L3, L7 | §4, §10 | REUSED | — |
| TEACH_AFTER vs completion order | OV-L7a..c; S2R S2-F01 | §4 | ADAPTED | Defined: verified work is reported first; learning never gates work unless the user's criteria say so |
| Recovery after compaction / new session | SPEC §12; OV-C1..C8 | §11, hook reminder, `work resume` | ADAPTED | Recovery view from the writer replaces the T5 apparatus; S2R S2-F02 addressed by a deterministic recovery view |
| Debt origin in Work Mode | IA X-6 | §7; 03 §14.1; 07 E-07, L-03 | NEW | Session `LEARNING_EVENT` (`LE-<WS>-NN`) is a valid origin; no new debt type |
| Session log (append-only) | OV-K4; SPEC §15 | §6, `templates/WORK_SESSION_LOG_TEMPLATE.md` | ADAPTED | One log per work session in the project; never a status authority (OV-K1) |
| Crash-safe writes | 06 §22, §22.1 (skill) | §9, `scripts/sitl_store.py` | NEW | Journal + atomic replace + roll-forward; stale lock = user decision (06 §22.1) |
| Pilot gates G2/G3, pin hashes, T1–T7, elapsed.py, Jira card coupling | OV-A2, A4, K2, C3; OV-E1..E3 | — | DROPPED | Pilot apparatus of another project (IA §6) |
| Learning interval threshold (12 h) | OV-C3 | — | DEFERRED | Pilot-specific |

## Adaptive Learning update (`references/amml/ADAPTIVE_LEARNING_UPDATE.md`)

| Capability | Source | Destination | Disposition | Reason |
|---|---|---|---|---|
| User-approved update: suggest, defer, request, closeout | CLS-25 scope | §2; writer `update` | NEW | Approval is verified in the transcript and classified by the §2 table (R2, F-01) |
| Source-grounded synthesis, supplementary material labelled | CLS-25 scope; OV-K1a | §3–§5; `scripts/sitl_notes.py` | NEW | Every section carries `Source:`; SESSION needs real event ids; SUPPLEMENTARY needs its source (R2, F-03) |
| Topic-adaptive presentation | CLS-25 scope; SPEC §13 | §6; `templates/ADAPTIVE_LEARNING_TEMPLATE.md` | NEW | Fixed strategy vocabulary; the writer checks it |
| Note never holds status as a source | OV-K1; I-1 | §4, derived status table | REUSED | Status section is generated from `UNDERSTANDING_LOG` |
| Navigation link | CLS-25 scope | 09 §3.1 `Learning Sessions` line | NEW | Link only; newest `sessions_max` |

## Integration conflicts

| Id | Resolution | Where |
|---|---|---|
| X-1 | Third state: Work Mode | SKILL.md §1, WORK_MODE §1 |
| X-2 | Quiz ban narrowed to ULA artifacts; scoring and spaced repetition still banned | 04 Must Not, 04 §8, SKILL.md, TEACHING_ENGINE §11 |
| X-3, X-4 | Done in I-1 (CLS-23) | 06 §20, UNDERSTANDING_LOG |
| X-5 | Loop step names, not level numbers | TEACHING_ENGINE §3, §6 |
| X-6 | Work-session learning events are debt origins | 03 §14.1, queue template, 07 E-07 / L-03, final_integrity L-03 |
| X-7 | Human Sync stays a compressor; teaching happens only in Work Mode | WORK_MODE §4 |

## Reused evidence

S1/S2/S2.1 runs used simulated learners and the pilot overlay. Per IA §6 they count as reference for behaviour principles, not as evidence for this skill text. They were not rerun. This candidate's evidence is its own: `tests/workmode`, the mutation matrix and the runtime check in RUNTIME_EVIDENCE.md.
