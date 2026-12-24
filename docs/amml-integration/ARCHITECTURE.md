# Architecture B: one skill, internal AMML module (CLS-24, CLS-25, CLS-27)

One user-invocable skill: `/stay-in-the-loop`. AMML is an internal teaching module inside it. There is one learning authority.

## Authority

| Record | Path (project) | Role | Writer |
|---|---|---|---|
| Understanding log | `docs/learning/state/UNDERSTANDING_LOG.md` | AUTHORITATIVE: attempts and outcomes; status is derived from it | Learning pass (06 §20) or `sitl_learning.py respond/assess` |
| Learning queue §B | `docs/learning/state/LEARNING_QUEUE.md` | AUTHORITATIVE: knowledge debt | Learning pass or `sitl_learning.py debt/assess` |
| Work session log | `docs/learning/sessions/<WS>/WORK_SESSION_LOG.md` | EVIDENCE + RECOVERY, append-only, no status | `sitl_learning.py` only |
| Adaptive Learning note | `docs/learning/sessions/<WS>/ADAPTIVE_LEARNING.md` | DERIVED, user-approved revisions | `sitl_learning.py note` only |
| Knowledge view | `docs/learning/STAY_IN_THE_LOOP.md` | DERIVED; Project Home links session notes | View writer (09) |
| Journal / lock | `docs/learning/state/.sitl-journal.json`, `.sitl-write-lock/` | Transient; never an authority | `sitl_store.py` |

## Teaching delivery (CLS-27)

A lesson and its question are recorded only after they were delivered to the learner.

1. `teach` records a plan (`LESSON_PLANNED`): concept, domain, depth, a lesson summary, a verbatim lesson excerpt (`--evidence`, at least 40 characters) and the question. A plan is not a teaching record and changes no state file. A new `teach` replaces an undelivered plan.
2. Claude sends the lesson and the question as the turn-ending response, with no tool call after it.
3. Each learner message is recorded once with `respond --kind ANSWER`, `DEFER`, `CLARIFY`, `UNRELATED` or `SELF_REPORT`. The first `respond` after a plan checks rule T in the transcript: the planned response ended the turn, holds the exact question with the evidence excerpt before it, and the next record is a learner message sent after it. Only then are `TEACHING`, `QUESTION` and the `PENDING` understanding-log row written, in one transaction. The `REPLY` follows.
4. Only an `ANSWER` can be assessed. `assess` measures the answer against the question's `delivered_at`; the `DEMONSTRATED` outcome that makes the concept `UNDERSTOOD` resolves its `OPEN` debt in the same transaction, also when the concept was deferred after the question was asked. A `NOT_DEMONSTRATED` answer opens a gap that only its own follow-up chain closes (`teach --follow-up`); while a gap is open the concept stays `NEEDS_REVIEW` and the debt stays `OPEN`. A `DEFER` leaves the question `PENDING`; a skipped concept becomes debt (`learn-event` + `debt`).
5. Interrupt, notification and system lines are not learner messages; they are recognised from the transcript structure (`promptSource`). The reply kind is Claude's judgment: the writer enforces the transitions, not the meaning.

The earlier `ask` command, which recorded a question directly, was removed. Records written before CLS-27 are unchanged; an older `PENDING` question without delivery fields is measured against its own record time.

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
| `scripts/sitl_session.py` | Session log events; transcript reading; delivery check (rule T); learner-message and learner-evidence checks |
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
| `tests/workmode` | Writer and hook run as subprocesses on temporary projects with fixture transcripts: lifecycle, isolation, hook, evidence acceptance and rejection, binding, idempotency, legacy bytes, differential check against the I-1 reference model, fault injection and recovery, Adaptive Learning update, plain-text teaching delivery (rule T) and reply classification |
| `tests/static` | Python only in `scripts/`, stdlib only, no bytecode, hook exits 0, AMML section references |
| `tests/view` Test AB | `Learning Sessions` line |
| `tests/mutation.py` `WM-M*` | One broken rule per mutation; the suite must fail |
