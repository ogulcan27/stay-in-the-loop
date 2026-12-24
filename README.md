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
  <a href="#what-it-is">What it is</a> ·
  <a href="#why-it-exists">Why</a> ·
  <a href="#key-principles">Principles</a> ·
  <a href="#how-stay-in-the-loop-works">How it works</a> ·
  <a href="#main-components">Components</a> ·
  <a href="#get-started">Get started</a> ·
  <a href="#basic-usage">Usage</a> ·
  <a href="#commands">Commands</a> ·
  <a href="#status-and-limitations">Status</a> ·
  <a href="#documentation">Docs</a>
</p>

## What it is

Stay in the Loop is one Claude Code skill, `/stay-in-the-loop`, for projects where an AI agent does much of the work. You start it yourself, and it:

- **explains** what changed in the project and why,
- **teaches** only the concepts you need, at the depth you need,
- **asks** one question at a time and assesses your answer, written in your own words,
- **keeps** what you have shown you understand, and what is still open, as plain Markdown in your project.

It is for developers and data scientists who maintain AI-assisted code, and for learners who use a real project as their curriculum.

## Why it exists

An AI coding agent can finish a feature faster than you can follow it. The tests pass and the project moves on, but your own picture of the system falls behind. Finishing a project and understanding it are different outcomes, and most tools only help with the first.

The gap shows up later: in a review of a change you cannot explain, in a bug in code you never reasoned about, or in a design decision built on a concept you skipped. Chat history does not close it, and a generic tutorial does not know your project. Stay in the Loop works on the second outcome, using your project's own history as the material.

## Key principles

- **You start it.** Nothing runs in the background, and no learning data is collected passively.
- **Teach only the gaps.** Known concepts and routine changes are skipped. Lessons go deeper only where you need it.
- **Your own words are the evidence.** A lesson you were shown, "got it", finished work or a passing test does not count as understanding. Only an answer you wrote, assessed against the question it answers, does.
- **Record only what was delivered.** A planned lesson is not a taught lesson. A lesson is recorded only after it actually reached you.
- **One authority, many views.** One log holds what you have shown you understand. Every status table elsewhere is rebuilt from it and is never evidence.
- **Prerequisites first, the rest can wait.** A concept required by the next technical step is taught before that step. Concepts the current step does not depend on can be deferred as learning debt without blocking unrelated work, unless an acceptance criterion or your explicit instruction requires otherwise.
- **Plain Markdown in your repository.** Readable, diffable and yours. Committing it is your choice.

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

1. **Understand.** It finds project work you have not caught up on, from persistent evidence such as git commits, plan documents and issue keys, and explains it.
2. **Learn if needed.** Only changes you must understand, and do not yet, become learning material. Routine changes are skipped.
3. **Connect.** Concepts are linked into a per-project knowledge map.
4. **Retain.** Each general concept has one Concept Home. When the Personal Technical Library is configured, the Home lives there; otherwise, you can choose a project-local temporary Home or defer persistence. Project experience stays in its project; Experience Maps index reusable patterns across projects.

A third way in, Work Mode, teaches during a real task instead of after it.

| Mode | Purpose | Human Sync | ULA | Learning Coverage |
|---|---|---:|---:|---:|
| `/stay-in-the-loop sync` | Understand project work | Yes | No | Unchanged |
| `/stay-in-the-loop` | Understand and learn | Yes / reused | When needed | Normal workflow |
| `/stay-in-the-loop work <task>` | Learn during real work | No | No | Unchanged |

### From a lesson to evidence

```mermaid
flowchart LR
    P["Claude plans a lesson and one question"] --> S["Lesson and question end the turn"]
    S --> R["You reply"]
    R --> K{"Claude classifies the reply"}
    K -->|"an answer"| A["Assessed: DEMONSTRATED or NOT_DEMONSTRATED"]
    K -->|"I don't know"| T["Taught again from the basics"]
    K -->|"not now"| D["Question stays open; concept becomes learning debt"]
    K -->|"a question about the lesson"| C["Explained; the question is asked again"]
    A --> U["Understanding Log: the record"]
    D --> Q["Learning Queue: open debt"]
    U --> V["Knowledge file and notes: derived views"]
    Q --> V
```

- A lesson is recorded only after it was actually sent: as the last message of Claude's turn, with no tool call after it, holding the exact question and a verbatim excerpt of the planned lesson, followed by your reply.
- Each of your messages is classified once. Only a message classified as an answer is assessed, and only against a question delivered before it. An interrupt or a system line is never treated as your message.
- Claude decides the reply kind and the outcome. The skill's writer enforces order, provenance and one assessment per question; it does not judge meaning.

### The Work Mode lifecycle

```mermaid
flowchart TD
    S["/stay-in-the-loop work task"] --> A["Work session ACTIVE"]
    A --> W["Claude works on your requests"]
    W --> M{"Teaching moment?"}
    M -->|"no"| W
    M -->|"yes"| L["One short lesson and one question"]
    L --> R["Your reply is classified and recorded"]
    R --> W
    W -->|"update the learning notes"| N["ADAPTIVE_LEARNING.md, after your approval"]
    W -->|"work stop"| C["CLOSED: project report and learning report"]
    W -->|"Claude Code session ends"| I["INTERRUPTED_OR_OTHER_SESSION"]
    I -->|"work resume WS-id"| A
```

A teaching moment comes before a step that needs a concept you lack, after a milestone, or when an answer shows a misunderstanding. A step that depends on a new concept waits for your reply to its lesson. Work Mode stays on for the rest of the Claude Code session, until you stop it. It never starts by itself and never carries into a new session; resuming is always explicit. A learning reply never approves commits, merges or other decisions. Ask for those directly.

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

## Main components

```mermaid
flowchart LR
    W["Project work"] --> HS["Human Sync: what changed and why"]
    HS --> ULA["ULA: lessons at depth L0 to L4"]
    W --> WM["Work Mode: teach, then one question"]
    WM --> LOG["Work Session Log: evidence"]
    WM --> AUTH["Understanding Log + learning debt: authority"]
    ULA --> AUTH
    ULA --> SG["Semantic Graph + persistence"]
    AUTH --> KF["STAY_IN_THE_LOOP.md: derived view"]
    SG --> KF
    LOG -->|"after your approval"| AL["ADAPTIVE_LEARNING.md: derived notes"]
    AUTH --> AL
```

**Human Sync** is a short, human-first explanation of what was done: the key terms, a mental model and why it matters. It explains; it does not teach or quiz. Decisions and evidence sit in a collapsed technical trace.

**ULA** (Universal Learning Architecture) turns a real knowledge gap into a lesson, at depth L0 (map) to L4 (math). Light ULA writes a short note. Full ULA plans, builds and audits a lesson, and asks for your approval first because it costs more.

**The Semantic Graph** links concepts by relations such as *requires*, *uses* and *depends on*, and is drawn as a Mermaid knowledge map. General knowledge lives in one Concept Home per concept, in your Personal Technical Library when configured. Project experience, such as decisions and lessons from a real task, stays in its project as Experience Notes; System Design and DSA Experience Maps in the library index those patterns across projects without copying theory into them.

**Work Mode and AMML.** Work Mode brings teaching into a real task. AMML, the internal teaching module, decides when to teach, in which domain (Theory, Engineering, System Design) and how to assess your answer. System Design is the primary learning axis; data structures and algorithms appear only when they are computationally relevant.

**The learning record** is the authority. `UNDERSTANDING_LOG.md` holds questions and assessed answers; `LEARNING_QUEUE.md` holds learning debt, the concepts you chose to defer. A lesson or a Concept Home is learning material. Your answer becomes evidence only after it is assessed. Status tables in the knowledge file and the notes copy the record; they never count as evidence.

### Your learning files

- `docs/learning/STAY_IN_THE_LOOP.md`: the one human-facing knowledge file. It renders in GitHub preview, with the essentials open and details collapsed: a Project Home, Project in 60 Seconds, a Project Journey, one Human Sync section per work unit, concept pages with short Recall capsules, the knowledge map and open learning debt.
- `docs/learning/state/UNDERSTANDING_LOG.md`: questions and assessed answers, the authority.
- `docs/learning/state/LEARNING_QUEUE.md`: open learning debt, the authority.
- `docs/learning/sessions/<WS>/WORK_SESSION_LOG.md`: what happened in one Work Mode session, in order, with your exact words.
- `docs/learning/sessions/<WS>/ADAPTIVE_LEARNING.md`: your notes for one session, written only after you approve.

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

## Basic usage

1. **Work as usual.** You and Claude Code change the project.
2. **Catch up afterwards.** Run `/stay-in-the-loop`, or `/stay-in-the-loop sync` if you only want explanations.
3. **Or learn while you work.** Start with `/stay-in-the-loop work <task>` and keep giving your requests as usual. At meaningful points Claude teaches one idea and asks one question, then waits.
4. **Reply in your own words.** You can also say you do not know, ask about the lesson, or say "not now".
5. **Keep notes.** Say "Update the learning notes" to turn the session into learning notes.
6. **Close.** `/stay-in-the-loop work stop` reports on the project and on your learning, then closes the session.

<details>
<summary><strong>Walkthrough: one teaching moment (scripted example)</strong></summary>

> **Scripted example, not a learning result.** The excerpts come from a runtime check in Claude Code 2.1.335 on a disposable project; the learner's lines were scripted test input, not a person. The skill writes learning content in Turkish with English technical terms; the dialogue is translated. Full sanitized files: [docs/examples/WORK_MODE_LRU_CACHE.md](docs/examples/WORK_MODE_LRU_CACHE.md).

1. **The request.** `/stay-in-the-loop work Add a tiny Python function lru_get(cache, key) to cache.py ...`
2. **The work.** Claude starts work session `WS-20261203-01`, writes `lru_get`, and checks a hit and a miss (`PASS`).
3. **A teaching moment.** The change hides one idea that matters for any cache: in an LRU cache, a *read* changes the order. Claude teaches it in three short steps: a simple statement, an analogy (a stack of books, where the book you read goes back on top), and the project context (`cache.move_to_end(key)`).
4. **One question, then Claude waits.** *"If we remove the move_to_end line, when is the wrong key removed?"*
5. **The answer and an honest assessment.** The scripted answer is correct about the code *with* the line, but the question asked about the code *without* it. Claude keeps the correct part, names the gap and records `NOT_DEMONSTRATED`. The concept becomes `NEEDS_REVIEW`, not `UNDERSTOOD`.
6. **Closing for the day.** The user approves the notes and closes. The open point becomes learning debt `KD-WS-20261203-01-01`. The session log, the understanding log, the learning queue and the approved notes stay in the project.

</details>

## Commands

Every command starts with `/stay-in-the-loop`. Typed alone, it runs the full workflow. Below, the prefix is left out: `map` means `/stay-in-the-loop map`.

**Catch up and learn**

- *(no argument)*: explain new work and teach what you need. Asks for scope when several work units are open.
- `sync`: explain new work only, with no lessons and no learning coverage. Add `latest`, `pending` or `catch-up` to narrow it.
- `latest`: only the most recent work unit.
- `pending`: return to deferred or partially covered work.
- `catch-up`: work through all open gaps.
- `resume`: continue an unfinished learning pass. `new` and `abandon <pass-id>` handle a pass you do not want to continue.

**See what you know**

- `map`: the project knowledge map. `map <node-id>` zooms into one concept; add `L1` to `L4` for a depth view.
- `concept <concept-id>`: a concept's home page.
- `debt`: open learning debt.
- `library`: the Personal Technical Library.
- `experiences`: project experience notes.

**Learn while you work (Work Mode)**

- `work <task>`: start Work Mode, or continue this Claude Code session's active work session.
- `work status`: list work sessions as active, interrupted or closed.
- `work resume <WS-id>`: continue a work session in a new Claude Code session.
- `work stop`: report on the project and on your learning, then close.

**Replies during Work Mode** (plain messages, no command)

- An answer in your own words: assessed.
- "I don't know": taught again from the basics; the question stays open.
- "Not now" or "devam": this concept becomes learning debt, and the work continues. Teaching stays on: each new prerequisite is judged on its own and taught before the step that needs it.
- A question about the lesson: explained, then the question is asked again.
- "Update the learning notes": approves a notes update. Add "closing for today" to close afterwards. "Yes" approves only as the reply to Claude's open suggestion.

**Keep it healthy**

- `integrity`: check stored knowledge and suggest safe repairs of derived files.

More arguments (`show skipped`, `map debt`, `map sync`, `<work-unit-id>`) are listed in [`SKILL.md`](.claude/skills/stay-in-the-loop/SKILL.md). Work Mode details are in [Work Mode usage](docs/amml-integration/USAGE.md).

## Status and limitations

- **Implementation.** Accepted after independent review. The development test suites and mutation checks pass.
- **Runtime.** Work Mode was checked with Claude Code 2.1.335 on Windows, on disposable projects, with a scripted learner ([runtime evidence](docs/amml-integration/RUNTIME_EVIDENCE.md)). The verified teaching delivery was checked in interactive runs with Claude Code 2.1.352 and 2.1.353 on Windows; that evidence is not yet published in this repository. `/clear`, interactive `/resume`, macOS and Linux were not checked.
- **Learning effectiveness is not demonstrated.** No study with real learners has been done, and the G2 pilot gate is not approved ([readiness record](docs/amml-integration/G2_READINESS.md)). The skill records evidence of understanding; it cannot make you learn, and a delivered lesson does not show that you read it.
- **Judgment.** When to teach, question quality, the kind of each reply and the assessment are Claude's judgment, guided by the skill's instructions. The scripts enforce the record rules, not the judgment.
- **Language.** Generated learning content is in Turkish, with technical terms in English. A configurable output language is not available.
- **Platform.** Claude Code only. The installer is tested only on Windows PowerShell 5.1; on macOS or Linux, copy the skill folder manually (untested).
- **Scope.** The knowledge map is per project. The Personal Technical Library is single-machine.
- **Approval wording.** Work Mode recognises a small set of explicit update approvals and asks once when a message is unclear.
- **Version.** `main` and the v1.0.0 tag both report version 1.0.0; `main` has later changes that are not yet released. No GitHub Release has been published.

## Documentation

- [Work Mode usage](docs/amml-integration/USAGE.md): a typical session, commands, outputs and limits.
- [Architecture](docs/amml-integration/ARCHITECTURE.md): the authority of each record, the teaching delivery lifecycle, skill files.
- [`SKILL.md`](.claude/skills/stay-in-the-loop/SKILL.md) and [`references/`](.claude/skills/stay-in-the-loop/references/): the router and the authoritative contracts (Turkish).
- [Integrity checks](.claude/skills/stay-in-the-loop/references/07_INTEGRITY_CHECKS.md): every rule a write must satisfy.
- [Example session](docs/examples/WORK_MODE_LRU_CACHE.md): a sanitized Work Mode session, file by file.
- [`CHANGELOG.md`](CHANGELOG.md) and [v1.0.0 release notes](docs/RELEASE_NOTES_v1.0.0.md): versions, following Semantic Versioning.
- [Architecture manifest](docs/audit/V1_ARCHITECTURE_MANIFEST.md) and `docs/audit/`: historical development records.

### Installation details

- **Project scope** installs to `<project>/.claude/skills/stay-in-the-loop/` and is available in that repository only.
- **Personal scope** installs to `~/.claude/skills/stay-in-the-loop/` and is available in all local Claude Code projects.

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

<details>
<summary><strong>Project state and the Personal Technical Library</strong></summary>

- The skill engine lives in `.claude/skills/stay-in-the-loop/` and is written only by the installer. Project learning state lives in `docs/learning/` and is written by `/stay-in-the-loop`. The Personal Technical Library is configured separately (`personal_library_path`) and written only when configured.
- Updating or uninstalling the skill does not delete project learning state or the Personal Technical Library.
- The active project is always the directory Claude Code was started in (its git top level). Additional working directories, other repositories and the Personal Technical Library never select or replace the active project.
- The Personal Technical Library follows *One Concept, One Home*: each concept has one canonical page that all your projects link to. It holds general knowledge (Concept Homes, the Concept Registry, the Library Index) and the Experience Maps; Experience Notes stay in their projects. Its location is set in `docs/learning/state/LEARNING_CONFIG.md`. If it is not configured, the skill asks whether to set it up, keep knowledge local to the project, or decide later.

</details>

<details>
<summary><strong>Rules the learning records follow</strong></summary>

- `UNDERSTANDING_LOG.md` is the only record of demonstrated understanding. Rows are appended, never changed. A concept's status (`NOT_STARTED`, `IN_PROGRESS`, `NEEDS_REVIEW`, `UNDERSTOOD`) is derived from its rows: a `NOT_DEMONSTRATED` answer opens a gap, and the concept stays `NEEDS_REVIEW` until a `DEMONSTRATED` answer in that gap's own follow-up chain closes it.
- `LEARNING_QUEUE.md` section B is the only record of learning debt. Debt closes only when a `DEMONSTRATED` answer refers to it.
- An answer is credited only if it is your message in this session's Claude Code transcript, sent after the lesson and question were delivered, and classified as an answer.
- Work Mode records go through one writer, `scripts/sitl_learning.py`: one command is one validated transaction. It refuses (`BLOCKED`) instead of guessing.
- Adaptive Learning sections are labelled `SESSION` (discussed, with event references), `SUPPLEMENTARY` (added afterwards, with a required source, never counted as learned) or `UNRESOLVED`.

</details>

<details>
<summary><strong>Recovery after an interruption</strong></summary>

- Learning passes can be resumed with `/stay-in-the-loop resume`; `new` and `abandon <pass-id>` handle a pass you do not want to continue.
- Work Mode writes use a lock and a journal and are replaced atomically. After an abrupt stop, the next writer command reports `BLOCKED` with a pending transaction. If no other Claude Code session is writing, allow `recover --break-lock`.
- `/stay-in-the-loop work resume <WS-id>` shows open lessons, open questions, open debt and the last events of a session. A lesson sent just before Claude Code closed is not recorded and is taught again.
- `/stay-in-the-loop integrity` checks stored knowledge and suggests safe repairs of derived files.

</details>

<details>
<summary><strong>Requirements and security</strong></summary>

- **Runtime:** Claude Code with skills support. Tested with 2.1.311; Work Mode with 2.1.335; the verified teaching delivery with 2.1.352 and 2.1.353.
- **Installer:** Windows PowerShell 5.1 or later (tested on 5.1).
- **Work Mode:** `uv` and Python 3 on PATH; standard library only.
- **Git:** optional; used as project evidence when present.

The learning workflow is Markdown instructions. Work Mode runs the skill's own local Python scripts: a read-only prompt hook, active only after you invoke the skill, and the learning-state writer. They make no network requests and change no settings. No binaries, no third-party dependencies.

Quick Install runs a remote PowerShell script. Running a remote script executes code from the referenced repository; inspect it first if you prefer, and pin a tag or commit. SHA-256 verification protects package integrity: it detects corrupted, incomplete or modified files. It is not publisher authentication, because the manifest comes from the same source.

</details>

<details>
<summary><strong>Repository layout</strong></summary>

- `.claude/skills/stay-in-the-loop/`: the skill. `SKILL.md` router, `references/` contracts (including `references/amml/`), `ula/`, `templates/`, `scripts/`.
- `scripts/`: install, update, verify, uninstall and release scripts.
- `distribution/manifest.json`: SHA-256 manifest of the skill package.
- `tests/`: development test suites and mutation checks.
- `docs/amml-integration/`: Work Mode and adaptive learning: architecture, usage, runtime evidence, readiness record.
- `docs/audit/`: historical development audit records.
- `docs/examples/`: example outputs.

</details>

### Contributing

Questions and bug reports are welcome as [GitHub issues](https://github.com/ogulcan27/stay-in-the-loop/issues). Before proposing a change, run the development suites; they use only the Python standard library:

```text
uv run --no-project python tests/run_all.py
```

The suites cover the protocol models, end-to-end integration, a static audit, the installer (Windows PowerShell), Work Mode and mutation checks. The full run with mutations takes several hours; `--no-mutations` runs the suites only.

## License

Stay in the Loop is released under the [MIT License](LICENSE).
