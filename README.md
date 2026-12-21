<h1 align="center">Stay in the Loop</h1>

<p align="center">
  <strong>Build with AI. Understand what you build.</strong>
</p>

<p align="center">
  A Claude Code skill that keeps you in the loop on AI-assisted projects.<br>
  It explains what changed, teaches what matters, checks your understanding in your own words, and keeps the record in your repository.
</p>

<p align="center">
  <img src="docs/assets/learning-loop.svg" width="760" alt="The learning loop: Build, then Learn, then Apply, then Retain, and back to Build. Build: you and the AI agent change the project. Learn: Human Sync explains what changed and Claude teaches what you need. Apply: you answer one question in your own words. Retain: assessed answers, learning debt and notes stay in your project.">
</p>

<p align="center">
  <a href="#why-it-exists">Why</a> ·
  <a href="#how-stay-in-the-loop-works">How it works</a> ·
  <a href="#get-started">Get started</a> ·
  <a href="#walkthrough-one-teaching-moment">Walkthrough</a> ·
  <a href="#design-decisions">Design decisions</a> ·
  <a href="#status-and-limitations">Status</a> ·
  <a href="#documentation">Docs</a>
</p>

## Why it exists

An AI coding agent can finish a feature faster than you can follow it. The tests pass and the project moves on, but your own picture of the system falls behind. Finishing a project and understanding it are different outcomes, and most tools only help with the first.

The gap shows up later: in a review of a change you cannot explain, in a bug in code you never reasoned about, or in a design decision built on a concept you skipped. Chat history does not close it, and a generic tutorial does not know your project.

Stay in the Loop works on the second outcome. It is one skill, `/stay-in-the-loop`, that you start yourself. It is for people who build with Claude Code and still want to own what they ship: developers and data scientists who maintain AI-assisted code, and learners who use a real project as their curriculum.

## What makes it different

| | Ordinary AI coding help | Static documentation | Stay in the Loop |
|---|---|---|---|
| Explains the change you just made | Sometimes, in chat | No, written for everyone | Yes, from your project's own history |
| Adapts to what you already know | No | No | Yes: skips known concepts, goes deeper on gaps |
| Checks your understanding | No | No | One question at a time; your own words are the evidence |
| Remembers across sessions | No | Fixed text | Understanding log, learning debt, knowledge file |
| When it runs | Whenever you ask | Whenever you read it | Only when you type `/stay-in-the-loop`; no background tracking |

A lesson that was shown is not counted as learned. Only an answer you wrote, assessed against the question it answers, can change what the record says you understand.

**What you get**

- **Human Sync:** a short, human-first explanation of what changed in the project and why.
- **Adaptive lessons (ULA):** teaching only for the concepts you need, at depth L0 (map) to L4 (math).
- **Work Mode:** teaching during a real task, one idea and one question at a time, without blocking the work.
- **A learning record you can inspect:** what you have shown you understand, and what is still open, as plain Markdown in your project.
- **A knowledge file and map:** one readable file per project with a Project Home, concept pages and a Mermaid knowledge map.

## How Stay in the Loop Works

Two ways in, one shared learning record.

```mermaid
flowchart TD
    A["Project Work"] --> B["Human Sync"]
    B --> C{"What do you need?"}
    C -->|"Understand only"| D["/stay-in-the-loop sync"]
    D --> E["Persist Human Sync"]
    E --> F["STOP"]
    C -->|"Understand + learn"| G["/stay-in-the-loop"]
    G --> H["Learning Events"]
    H --> I["Light / Full ULA"]
    I --> J["Learning Completion"]
    J --> K["Semantic Graph + Persistence"]
```

- **Understand.** It finds project work you have not caught up on, from persistent evidence such as git commits, plan documents and issue keys, and explains it.
- **Learn if needed.** Only changes you must understand, and do not yet, become learning material. Routine changes are skipped.
- **Connect.** Concepts are linked into a per-project knowledge map.
- **Retain.** Reusable concepts and project experience are stored so they carry across projects.

| Mode | Purpose | Human Sync | ULA | Learning Coverage |
|---|---|---:|---:|---:|
| `/stay-in-the-loop sync` | Understand project work | Yes | No | Unchanged |
| `/stay-in-the-loop` | Understand and learn | Yes / reused | When needed | Normal workflow |
| `/stay-in-the-loop work <task>` | Learn during real work | No | No | Unchanged |

### The parts, one at a time

- **Human Sync** explains what was done, the key terms, a mental model and why it matters. It explains; it does not teach or quiz. Decisions and evidence sit in a collapsed technical trace.
- **ULA** (Universal Learning Architecture) turns a real knowledge gap into a lesson. Light ULA writes a short note; Full ULA plans, builds and audits a lesson, and asks for your approval first because it costs more.
- **The Semantic Graph** links concepts by relations such as *requires*, *uses* and *depends on*, and is drawn as the knowledge map. **Persistence** gives each concept one home (a Concept Home), optionally in a Personal Technical Library shared by your projects.
- **Work Mode** brings teaching into a real task. **AMML**, the internal teaching module, decides when to teach (for example before a step that needs a concept you lack, after a milestone, or to repair a misunderstanding), in which domain (Theory, Engineering, System Design), and how to assess your answer. Learning you defer does not block the work, unless an acceptance criterion or your explicit instruction requires it. System Design is the primary learning axis; data structures and algorithms appear only when they are computationally relevant.
- **The learning record** is the authority: `UNDERSTANDING_LOG.md` holds questions and assessed answers, and `LEARNING_QUEUE.md` holds learning debt, the concepts you chose to defer.

```mermaid
flowchart LR
    W["Project work"] --> HS["Human Sync: what changed and why"]
    HS --> ULA["ULA: lessons at depth L0 to L4"]
    W --> WM["Work Mode: teach, ask one question"]
    WM --> LOG["Work Session Log: evidence"]
    WM --> AUTH["Understanding Log + learning debt: authority"]
    ULA --> AUTH
    ULA --> SG["Semantic Graph + persistence"]
    AUTH --> KF["STAY_IN_THE_LOOP.md: derived view"]
    SG --> KF
    LOG -->|"after your approval"| AL["ADAPTIVE_LEARNING.md: derived notes"]
    AUTH --> AL
```

### How a teaching moment becomes evidence

```mermaid
flowchart LR
    P["Claude plans a lesson and one question"] --> S["Lesson and question end the turn"]
    S --> R["You reply"]
    R --> K{"Claude classifies the reply"}
    K -->|"an answer"| A["Assessed: DEMONSTRATED or NOT_DEMONSTRATED"]
    K -->|"I don't know"| T["Taught again from the basics"]
    K -->|"not now"| D["Question stays open; concept becomes learning debt"]
    K -->|"a question about the lesson"| C["Explained; the question is asked again"]
```

- A lesson is recorded only after it was actually sent: in a turn-ending response with no tool call, holding the exact question and a verbatim excerpt of the lesson, followed by your message.
- Each of your messages is classified once. Only a message classified as an answer is assessed, and only against a question delivered before it. An interrupt or a system line is never treated as your message.
- Claude decides the reply kind and the outcome. The writer enforces order, provenance and one assessment per question; it does not judge meaning.

### Material, evidence, authority, view

The skill keeps four kinds of learning content apart, so a good explanation is never mistaken for learning.

| Kind | Example | Counts as understanding? |
|---|---|---|
| Learning material | A lesson, a Concept Home, Claude's explanation | No |
| Learner evidence | Your own answer, quoted exactly from the session | Only after assessment |
| Authoritative understanding | A `DEMONSTRATED` row in `UNDERSTANDING_LOG.md` | Yes, this is the record |
| Derived view | Status tables in `STAY_IN_THE_LOOP.md` or `ADAPTIVE_LEARNING.md` | No, they copy the record |

"Understood", "ok" or "got it" is not evidence. Finished work, a finished lesson or a passing test is not evidence either.

### Incremental Human Sync

```mermaid
flowchart LR
    A["New / Changed Work"] --> D["Minimum Required Context"]
    B["Human Sync State"] --> D
    C["Rolling Project Context"] --> D
    E["Relevant Previous Sync"] --> D
    D --> F["Human Sync"]
    F --> G["Updated Sync State"]
    F --> H["Updated Project Context"]
```

Previously synchronized work is reused. Only new, stale, or dependency-affected work is processed by default.

### Your learning files

| File | Responsibility | Written by |
|---|---|---|
| `docs/learning/STAY_IN_THE_LOOP.md` | The one human-facing knowledge file for the project | The skill, section by section |
| `docs/learning/sessions/<WS>/WORK_SESSION_LOG.md` | What happened in one Work Mode session, in order, with your exact words | The Work Mode writer only |
| `docs/learning/sessions/<WS>/ADAPTIVE_LEARNING.md` | Your notes for one session, written only after you approve | The Work Mode writer only |
| `docs/learning/state/UNDERSTANDING_LOG.md` | Questions and assessed answers: the authority | Learning pass or Work Mode writer |
| `docs/learning/state/LEARNING_QUEUE.md` | Open learning debt: the authority | Learning pass or Work Mode writer |

The knowledge file renders in GitHub preview, with the essentials open and details collapsed: a Project Home, Project in 60 Seconds, a Project Journey, one Human Sync section per work unit, concept pages with short Recall capsules, the knowledge map and open learning debt.

Internal state files under `docs/learning/` also exist for incremental sync, checkpoints, integrity, coverage and resume. You normally do not need to read them; the knowledge file is rebuilt from that state when needed.

## Get started

You need Claude Code with skills support. The installer runs in Windows PowerShell 5.1 or later. Work Mode also needs `uv` and Python 3 on your PATH.

### Install the current version (`main`)

Run in PowerShell from your project directory:

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/ogulcan27/stay-in-the-loop/main/scripts/install.ps1))) -Ref main
```

This installs the latest development version from `main`, including Work Mode. It is not a tagged release. `-Ref main` is required, because the installer's default is the previous tagged version. The installer asks for a scope:

```text
[1] Project
    Current project only

[2] Personal
    All local Claude Code projects
```

To read the script before it runs:

```powershell
irm https://raw.githubusercontent.com/ogulcan27/stay-in-the-loop/main/scripts/install.ps1 -OutFile install.ps1
notepad install.ps1
& ([scriptblock]::Create((Get-Content .\install.ps1 -Raw))) -Ref main
```

Neither form changes your execution policy or security settings. Every file is checked against a SHA-256 manifest before anything is written.

### Update an existing install to `main`

An existing install is never replaced silently. Add `-Update`, choose the same scope, and restart any open Claude Code session afterwards:

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/ogulcan27/stay-in-the-loop/main/scripts/install.ps1))) -Ref main -Update
```

### ⚡ Quick Install: previous tagged version (v1.0.0)

The tagged **v1.0.0** release is older. It has Human Sync, ULA, the knowledge file and the knowledge map, but not Work Mode, the Project Home or the later readability features.

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/ogulcan27/stay-in-the-loop/v1.0.0/scripts/install.ps1)))
```

To read the v1.0.0 installer before it runs, inspect first:

```powershell
irm https://raw.githubusercontent.com/ogulcan27/stay-in-the-loop/v1.0.0/scripts/install.ps1 -OutFile install.ps1
notepad install.ps1
& ([scriptblock]::Create((Get-Content .\install.ps1 -Raw)))
```

### First run

Open Claude Code in your project and type `/stay-in-the-loop`. On the first run it asks before it creates `docs/learning/`. Then it catches you up on the project work and teaches what you need.

| You want to | Do this |
|---|---|
| Catch up and learn, after the work | `/stay-in-the-loop` |
| Only understand what changed, no lessons | `/stay-in-the-loop sync` |
| Learn while Claude works on a task | `/stay-in-the-loop work <task>`, then keep giving your requests as usual |
| Answer a teaching question | Reply in your own words |
| Say you do not know | Say so; Claude teaches it again from the basics, and the question stays open |
| Skip a question for now | "Not now" or "devam"; the concept becomes learning debt and the work continues |
| Turn the session into learning notes | "Update the learning notes" |
| See, continue or close Work Mode | `/stay-in-the-loop work status`, `work resume <WS-id>`, `work stop` |

Work Mode stays on for the rest of this Claude Code session, until you stop it. It never starts by itself and never carries into a new session; resuming is always explicit. A learning reply never approves commits, merges or other decisions. Ask for those directly. All commands are listed under [Commands](#commands).

## Walkthrough: one teaching moment

> **Scripted example, not a learning result.** The excerpts come from a runtime check in Claude Code 2.1.335 on a disposable project; the learner's lines were scripted test input, not a person. The skill writes learning content in Turkish with English technical terms; the dialogue is translated. Full sanitized files: [docs/examples/WORK_MODE_LRU_CACHE.md](docs/examples/WORK_MODE_LRU_CACHE.md).

1. **The request.** `/stay-in-the-loop work Add a tiny Python function lru_get(cache, key) to cache.py ...`
2. **The work.** Claude starts work session `WS-20261203-01`, writes `lru_get`, and checks a hit and a miss (`PASS`).
3. **A teaching moment.** The change hides one idea that matters for any cache: in an LRU cache, a *read* changes the order. Claude teaches it in three short steps: a simple statement, an analogy (a stack of books, where the book you read goes back on top), and the project context (`cache.move_to_end(key)`).
4. **One question, then Claude waits.** *"If we remove the move_to_end line, when is the wrong key removed?"*
5. **The answer and an honest assessment.** The scripted answer is correct about the code *with* the line, but the question asked about the code *without* it. Claude keeps the correct part, names the gap and records `NOT_DEMONSTRATED`. The concept becomes `NEEDS_REVIEW`, not `UNDERSTOOD`.
6. **Closing for the day.** The user approves the notes and closes. The open point becomes learning debt `KD-WS-20261203-01-01`. The session log, the understanding log, the learning queue and the approved notes stay in the project.

## Design decisions

Each decision trades something away. The specifications behind them are written in Turkish, with English technical terms.

| Decision | Why | Trade-off |
|---|---|---|
| **You start it; nothing runs in the background** ([SKILL.md](.claude/skills/stay-in-the-loop/SKILL.md)) | You keep control of your sessions, and no learning data is collected passively | You must remember to run it; Work Mode must be resumed explicitly in a new session |
| **Only your own words count as evidence** ([TEACHING_ENGINE](.claude/skills/stay-in-the-loop/references/amml/TEACHING_ENGINE.md)) | Self-reports, finished lessons and passing tests do not show understanding | Slower than a checkbox; whether an answer is sufficient is Claude's judgment |
| **One authority, many views** ([Architecture](docs/amml-integration/ARCHITECTURE.md)) | Two copies of a status drift apart; views are rebuilt from the authority and are never evidence | Views must be rebuilt after a change |
| **One writer that refuses instead of guessing** ([WORK_MODE](.claude/skills/stay-in-the-loop/references/amml/WORK_MODE.md)) | Every Work Mode record goes through one validated, atomic transaction; an invalid write is `BLOCKED` | A refusal must be resolved before the session continues |
| **Record only what was delivered** ([TEACHING_ENGINE](.claude/skills/stay-in-the-loop/references/amml/TEACHING_ENGINE.md)) | A planned lesson is not a taught lesson; no record claims teaching that did not reach you | A lesson sent just before Claude Code closes is not recorded and is taught again after resume |
| **Teach only the gaps** ([Master specification](.claude/skills/stay-in-the-loop/references/00_MASTER_SYSTEM_SPEC.md)) | Known concepts and routine changes cost your time; Full ULA costs many tokens | The choice of what you need relies on Claude's judgment and the record |
| **Deferred learning does not block the work** ([WORK_MODE](.claude/skills/stay-in-the-loop/references/amml/WORK_MODE.md)) | A skipped question becomes learning debt, not a gate, unless an acceptance criterion or your explicit instruction requires the learning | Debt can accumulate if you keep deferring |
| **Plain Markdown in your repository** ([Knowledge persistence](.claude/skills/stay-in-the-loop/references/06_KNOWLEDGE_PERSISTENCE.md)) | Readable, diffable and yours; committing it is your choice | No database queries; the map is per project |

## Status and limitations

| What | Status |
|---|---|
| Technical implementation (Work Mode, adaptive teaching, learning records) | Accepted after independent review. The development test suites and mutation checks pass. |
| Claude Code runtime | Work Mode checked with Claude Code 2.1.335 on Windows, on disposable projects, with a scripted learner ([runtime evidence](docs/amml-integration/RUNTIME_EVIDENCE.md)). The verified teaching delivery was checked in interactive runs with Claude Code 2.1.352 and 2.1.353 on Windows (Opus 5.5 and Sonnet 5.5), with answers written by the test operator; that evidence is not yet published in this repository. `/clear`, interactive `/resume` and macOS / Linux were not checked. |
| Learning effectiveness | **Not demonstrated.** No study with real learners has been done. The G2 pilot gate is not approved ([readiness record](docs/amml-integration/G2_READINESS.md)). |
| Teaching judgment | When to teach, question quality, the kind of each reply and the assessment are Claude's judgment, guided by the skill's instructions. The scripts enforce the record rules, not the judgment. |

**Known limitations**

- **No guarantee of learning.** The skill records evidence of understanding; it cannot make you learn, and a delivered lesson does not show that you read it.
- **Language.** Generated learning content is in Turkish, with technical terms in English. A configurable output language is not available.
- **Platform.** Claude Code only. The installer is tested only on Windows PowerShell 5.1; on macOS or Linux, copy the skill folder manually (untested).
- **Restarts.** After Claude Code restarts, run `/stay-in-the-loop work resume <WS-id>` to continue Work Mode.
- **Scope.** The knowledge map is per project. The Personal Technical Library is single-machine.
- **Approval wording.** Work Mode recognises a small set of explicit update approvals and asks once when a message is unclear.
- **Version number.** `main` and the v1.0.0 tag both report version 1.0.0; `main` has later changes that are not yet released. No GitHub Release has been published.

## Technical details

Everything below is optional reading.

### Installation details

| Scope | Installs to | Available in |
|---|---|---|
| Project | `<project>/.claude/skills/stay-in-the-loop/` | That repository only |
| Personal | `~/.claude/skills/stay-in-the-loop/` | All local Claude Code projects |

<details>
<summary><strong>Other ways to install, update, verify and uninstall</strong></summary>

**Clone and install** (the most inspectable path; installs your checkout):

```powershell
git clone https://github.com/ogulcan27/stay-in-the-loop.git
cd stay-in-the-loop
powershell -ExecutionPolicy Bypass -File scripts\install.ps1 -Scope Project -ProjectPath C:\path\to\your-project
powershell -ExecutionPolicy Bypass -File scripts\install.ps1 -Scope Personal
```

**Non-interactive.** Pass `-Scope Project` or `-Scope Personal` to skip the menu. `-Repository <owner/repo>` and `-Ref <tag-branch-or-commit>` override the defaults (`ogulcan27/stay-in-the-loop`, `v1.0.0`):

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/ogulcan27/stay-in-the-loop/main/scripts/install.ps1))) -Scope Personal -Ref main
```

**Release archive.** `scripts\build-release.ps1` builds `dist\stay-in-the-loop-v<VERSION>.zip` and `dist\SHA256SUMS.txt`. Install it with `scripts\install.ps1 -Scope Project -Archive <zip>`.

**Updating** replaces only the skill engine, atomically and with rollback:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\update.ps1 -Scope Project -ProjectPath C:\path\to\your-project -Ref main
powershell -ExecutionPolicy Bypass -File scripts\update.ps1 -Scope Personal -Ref <tag-or-branch>
```

**Verify** an install with `scripts\verify-install.ps1` and the same parameters; it reports `PASS` or `FAIL`.

**Uninstalling** removes only the skill directory:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\uninstall.ps1 -Scope Project -ProjectPath C:\path\to\your-project
powershell -ExecutionPolicy Bypass -File scripts\uninstall.ps1 -Scope Personal
```

**What the installer guarantees:**

- Every file is checked against the SHA-256 manifest before anything is written.
- An identical install is reported as `ALREADY INSTALLED`. A different install is never overwritten silently; use `update.ps1`, `-Update` or `-Force`.
- Installation is staged and swapped in atomically. On failure, the previous install is restored.
- It only touches `.claude/skills/stay-in-the-loop/`. Your learning state, Personal Technical Library, `CLAUDE.md`, source code, git history and other skills are left alone.

**Project and Personal together.** When the same skill exists in several scopes, Claude Code uses **enterprise > personal > project**, so a Personal install wins over a Project install. Use one scope unless you intentionally manage that precedence.

</details>

### Project state and personal knowledge

| Layer | Location | Written by |
|---|---|---|
| Skill engine | `.claude/skills/stay-in-the-loop/` | The installer only |
| Project learning state | `docs/learning/` in your project | `/stay-in-the-loop` |
| Personal Technical Library | Configured separately (`personal_library_path`) | `/stay-in-the-loop`, only when configured |

<details>
<summary><strong>More on project state</strong></summary>

- Updating or uninstalling the skill does not delete project learning state or the Personal Technical Library.
- The active project is always the directory Claude Code was started in (its git top level). Additional working directories, other repositories and the Personal Technical Library never select or replace the active project.
- The Personal Technical Library follows *One Concept, One Home*: each concept has one canonical page that all your projects link to. Its location is set in `docs/learning/state/LEARNING_CONFIG.md`. If it is not configured, the skill asks whether to set it up, keep knowledge local to the project, or decide later.

</details>

### Learning authority, evidence and debt

<details>
<summary><strong>Rules the records follow</strong></summary>

- `UNDERSTANDING_LOG.md` is the only record of demonstrated understanding. Rows are appended, never changed. A concept's status (`NOT_STARTED`, `IN_PROGRESS`, `NEEDS_REVIEW`, `UNDERSTOOD`) is derived from its latest assessed row.
- `LEARNING_QUEUE.md` section B is the only record of learning debt. Debt closes only when a `DEMONSTRATED` answer refers to it.
- An answer is credited only if it is your message in this session's Claude Code transcript, sent after the lesson and question were delivered, and classified as an answer.
- Work Mode records go through one writer, `scripts/sitl_learning.py`: one command is one validated transaction. It refuses (`BLOCKED`) instead of guessing.
- Adaptive Learning sections are labelled `SESSION` (discussed, with event references), `SUPPLEMENTARY` (added afterwards, with a required source, never counted as learned) or `UNRESOLVED`.

</details>

### Recovery

<details>
<summary><strong>What happens after an interruption</strong></summary>

- Learning passes can be resumed with `/stay-in-the-loop resume`; `new` and `abandon <pass-id>` handle a pass you do not want to continue.
- Work Mode writes use a lock and a journal and are replaced atomically. After an abrupt stop, the next writer command reports `BLOCKED` with a pending transaction. If no other Claude Code session is writing, allow `recover --break-lock`.
- `/stay-in-the-loop work resume <WS-id>` shows open lessons, open questions, open debt and the last events of a session.
- `/stay-in-the-loop integrity` checks stored knowledge and suggests safe repairs of derived files.

</details>

### Commands

| Command | What it does |
|---|---|
| `/stay-in-the-loop` | Run the full learning workflow; asks for scope when several work units are open. |
| `/stay-in-the-loop sync` | Understand project work incrementally, without ULA or learning coverage. Add `latest`, `pending` or `catch-up` to narrow it. |
| `/stay-in-the-loop latest` | Catch up on the most recent work unit only. |
| `/stay-in-the-loop pending` | Return to deferred or partially covered work. |
| `/stay-in-the-loop catch-up` | Work through all open gaps. |
| `/stay-in-the-loop resume` | Continue an unfinished learning pass. |
| `/stay-in-the-loop map` | Show the project knowledge map. |
| `/stay-in-the-loop map <node-id>` | Zoom into one concept (add `L1`–`L4` for a depth view). |
| `/stay-in-the-loop concept <concept-id>` | Show a concept's home page. |
| `/stay-in-the-loop library` | Show the Personal Technical Library. |
| `/stay-in-the-loop experiences` | List project experience notes. |
| `/stay-in-the-loop debt` | List open learning debt. |
| `/stay-in-the-loop integrity` | Check stored knowledge and suggest safe repairs. |
| `/stay-in-the-loop work <task>` | Start Work Mode. Also `work status`, `work resume <WS-id>`, `work stop`. See [Work Mode usage](docs/amml-integration/USAGE.md). |

More arguments (`show skipped`, `new`, `abandon <pass-id>`, `map debt`, `map sync`, `<work-unit-id>`) are listed in [`SKILL.md`](.claude/skills/stay-in-the-loop/SKILL.md).

### Requirements and security

| | |
|---|---|
| Runtime | Claude Code with skills support. Tested with 2.1.311; Work Mode with 2.1.335; the verified teaching delivery with 2.1.352 and 2.1.353. |
| Installer | Windows PowerShell 5.1+ (tested on 5.1) |
| Work Mode | `uv` and Python 3 on PATH; standard library only |
| Git | Optional; used as project evidence when present |

- The learning workflow is Markdown instructions. Work Mode runs the skill's own local Python scripts: a read-only prompt hook, active only after you invoke the skill, and the learning-state writer. They make no network requests and change no settings. No binaries, no third-party dependencies.
- Quick Install runs a remote PowerShell script. Running a remote script executes code from the referenced repository; inspect it first if you prefer, and pin a tag or commit.
- SHA-256 verification protects package integrity: it detects corrupted, incomplete or modified files. It is not publisher authentication, because the manifest comes from the same source.

## Documentation

| Document | What it covers |
|---|---|
| [Work Mode usage](docs/amml-integration/USAGE.md) | A typical session, commands, outputs and limits |
| [Architecture](docs/amml-integration/ARCHITECTURE.md) | Authority of each record, skill files, changed contracts |
| [`SKILL.md`](.claude/skills/stay-in-the-loop/SKILL.md) and [`references/`](.claude/skills/stay-in-the-loop/references/) | The router and the authoritative contracts (Turkish) |
| [Integrity checks](.claude/skills/stay-in-the-loop/references/07_INTEGRITY_CHECKS.md) | Every rule a write must satisfy |
| [Example session](docs/examples/WORK_MODE_LRU_CACHE.md) | A sanitized Work Mode session, file by file |
| [`CHANGELOG.md`](CHANGELOG.md) and [v1.0.0 release notes](docs/RELEASE_NOTES_v1.0.0.md) | Versions; Semantic Versioning |

| Path | Contents |
|---|---|
| `.claude/skills/stay-in-the-loop/` | The skill: `SKILL.md` router, `references/` contracts (including `references/amml/`), `ula/`, `templates/`, `scripts/` |
| `scripts/` | Install, update, verify, uninstall and release scripts |
| `distribution/manifest.json` | SHA-256 manifest of the skill package |
| `tests/` | Development test suites and mutation checks |
| `docs/amml-integration/` | Work Mode and adaptive learning: architecture, usage, runtime evidence, readiness record |
| `docs/audit/` | Historical development audit records |
| `docs/examples/` | Example outputs |

### Contributing

Questions and bug reports are welcome as [GitHub issues](https://github.com/ogulcan27/stay-in-the-loop/issues). Before proposing a change, run the development suites; they use only the Python standard library:

```text
uv run --no-project python tests/run_all.py
```

The suites cover the protocol models, end-to-end integration, a static audit, the installer (Windows PowerShell), Work Mode and mutation checks. The full run with mutations takes several hours; `--no-mutations` runs the suites only. The architecture map is in [`docs/audit/V1_ARCHITECTURE_MANIFEST.md`](docs/audit/V1_ARCHITECTURE_MANIFEST.md).

## License

Stay in the Loop is released under the [MIT License](LICENSE).
