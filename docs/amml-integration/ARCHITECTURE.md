# Architecture B: one skill, internal AMML module (CLS-24 / CLS-25)

One user-invocable skill: `/stay-in-the-loop`. AMML is an internal teaching module inside it. There is one learning authority.

## Authority

| Record | Path (project) | Role | Writer |
|---|---|---|---|
| Understanding log | `docs/learning/state/UNDERSTANDING_LOG.md` | AUTHORITATIVE: attempts and outcomes; status is derived from it | Learning pass (06 §20) or `sitl_learning.py ask/assess` |
| Learning queue §B | `docs/learning/state/LEARNING_QUEUE.md` | AUTHORITATIVE: knowledge debt | Learning pass or `sitl_learning.py debt/assess` |
| Work session log | `docs/learning/sessions/<WS>/WORK_SESSION_LOG.md` | EVIDENCE + RECOVERY, append-only, no status | `sitl_learning.py` only |
| Adaptive Learning note | `docs/learning/sessions/<WS>/ADAPTIVE_LEARNING.md` | DERIVED, user-approved revisions | `sitl_learning.py note` only |
| Knowledge view | `docs/learning/STAY_IN_THE_LOOP.md` | DERIVED; Project Home links session notes | View writer (09) |
| Journal / lock | `docs/learning/state/.sitl-journal.json`, `.sitl-write-lock/` | Transient; never an authority | `sitl_store.py` |

## Skill files

| File | Responsibility |
|---|---|
| `SKILL.md` | Router: `work` arguments, `UserPromptSubmit` hook in frontmatter, load map |
| `references/amml/WORK_MODE.md` | States, activation, runtime limits, authority, session log, writer contract, closeout, recovery |
| `references/amml/TEACHING_ENGINE.md` | Domains, depth, modes, checkpoints, Core Teaching Loop, questions, assessment, repair, debt |
| `references/amml/ADAPTIVE_LEARNING_UPDATE.md` | Approval, sources, synthesis, provenance labels, presentation policy, write |
| `templates/WORK_SESSION_LOG_TEMPLATE.md` | Event types, evidence kinds (parsed by the writer) |
| `templates/ADAPTIVE_LEARNING_TEMPLATE.md` | Source labels, presentation strategies (parsed by the writer) |
| `scripts/sitl_learning.py` | CLI: one command = one validated transaction; JSON out; exit 2 = BLOCKED |
| `scripts/sitl_contract.py` | I-1 contract from the templates: P-29, P-30, P-31, P-12; derived status; line-preserving table edits |
| `scripts/sitl_session.py` | Session log events; transcript reading; learner-evidence checks |
| `scripts/sitl_notes.py` | Note candidate validation and composition |
| `scripts/sitl_store.py` | Lock, journal, atomic replace, roll-forward recovery, fault points for tests |
| `scripts/work_mode_hook.py` | Read-only hook: reminder only for the Claude session bound to an ACTIVE work session; always exit 0 |

The writer reads its rules (columns, outcomes, status mapping, self-report words, event types, evidence kinds, source labels, strategies) from the templates, so tests and mutations of those files reach the production code.

## Changed contracts

| File | Change |
|---|---|
| 01 | Write rules for Work Mode and the update; Work Mode as the only exception to "not during project work" |
| 03 §14.1, queue template | Debt and event ids may use a work session id (X-6) |
| 04 | Interactive quiz ban limited to ULA artifacts (X-2) |
| 07 E-07, L-03 | Debt origin may be a work session `LEARNING_EVENT` (X-6) |
| 09 §1, §3.1 | `sessions_max`, `Learning Sessions` line on Project Home |
| UNDERSTANDING_LOG template | English self-report phrases |

## Tests

| Suite | Scope |
|---|---|
| `tests/workmode` | Writer and hook run as subprocesses on temporary projects with fixture transcripts: lifecycle, isolation, hook, evidence acceptance and rejection, binding, idempotency, legacy bytes, differential check against the I-1 reference model, fault injection and recovery, Adaptive Learning update |
| `tests/static` | Python only in `scripts/`, stdlib only, no bytecode, hook exits 0, AMML section references |
| `tests/view` Test AB | `Learning Sessions` line |
| `tests/mutation.py` WM-M1..M19 | One broken rule per mutation; the suite must fail |
