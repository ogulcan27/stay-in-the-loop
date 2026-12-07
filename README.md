<h1 align="center">Stay in the Loop</h1>

<p align="center">
  <strong>Build with AI. Understand what you build.</strong>
</p>

<p align="center">
  A Claude Code skill that keeps you in the loop on AI-assisted projects.<br>
  It explains what changed, teaches what matters, checks your understanding, and remembers it.
</p>

<p align="center">
  <img src="docs/assets/learning-loop.svg" width="760" alt="The learning loop: Build, then Learn, then Apply, then Retain, and back to Build. Build: you and the AI agent change the project. Learn: Human Sync explains what changed and Claude teaches what you need. Apply: you answer one question in your own words. Retain: assessed answers, learning debt and notes stay in your project.">
</p>

<p align="center">
  <a href="#what-it-is">What it is</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#first-steps">First steps</a> ·
  <a href="#see-it-in-action">See it in action</a> ·
  <a href="#how-stay-in-the-loop-works">How it works</a> ·
  <a href="#validation-status">Validation status</a> ·
  <a href="#technical-details">Technical details</a>
</p>

## What it is

An AI coding agent can finish a feature faster than you can follow it. The tests pass and the project moves on, but your own picture of the system falls behind. Finishing a project and understanding it are different outcomes.

Stay in the Loop works on the second one. It is one skill, `/stay-in-the-loop`, that you start yourself. It can work in two ways:

- **After the work.** It finds project work you have not caught up on, explains what changed and why (Human Sync), and teaches only the concepts you need, at the depth you need (ULA).
- **During the work (Work Mode).** While Claude does a real task, it stops at meaningful points, teaches one idea briefly, and asks you one question. Your answer, in your own words, is the only thing that can count as understanding.

What you learn stays in your project as plain Markdown: one knowledge file, a log of what you have shown you understand, and a list of learning debt for later.

| | Ordinary AI coding help | Static documentation | Stay in the Loop |
|---|---|---|---|
| Explains the change you just made | Sometimes, in chat | No, written for everyone | Yes, from your project's own history |
| Adapts to what you already know | No | No | Yes: skips known concepts, goes deeper on gaps |
| Checks your understanding | No | No | One question at a time; your own words are the evidence |
| Remembers across sessions | No | Fixed text | Understanding log, learning debt, knowledge file |
| When it runs | Whenever you ask | Whenever you read it | Only when you type `/stay-in-the-loop`; no background tracking |

## Quick start

### Get the current version (`main`)

Run in PowerShell from your project directory:

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/ogulcan27/stay-in-the-loop/main/scripts/install.ps1))) -Ref main
```

This installs the latest development version from `main`: everything this README describes, including Work Mode. It is not a tagged release and not a validated learning product (see [Validation status](#validation-status)). `-Ref main` is required, because the installer's default is the previous tagged version.

The installer asks where to install:

```text
[1] Project
    Current project only

[2] Personal
    All local Claude Code projects
```

The command downloads the installer script from this repository and runs it. To read the script before it runs:

```powershell
irm https://raw.githubusercontent.com/ogulcan27/stay-in-the-loop/main/scripts/install.ps1 -OutFile install.ps1
notepad install.ps1
& ([scriptblock]::Create((Get-Content .\install.ps1 -Raw))) -Ref main
```

Neither form changes your execution policy or security settings. Every file is checked against a SHA-256 manifest before anything is written. More options: [Installation details](#installation-details).

### Update an existing install to `main`

An existing install is never replaced silently. Add `-Update`:

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/ogulcan27/stay-in-the-loop/main/scripts/install.ps1))) -Ref main -Update
```

Choose the same scope as the existing install. Restart any open Claude Code session afterwards.

### ⚡ Quick Install: previous tagged version (v1.0.0)

The tagged **v1.0.0** release is older. It has Human Sync, ULA, the knowledge file and the knowledge map, but not Work Mode, the Project Home or the later readability features. To install it:

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/ogulcan27/stay-in-the-loop/v1.0.0/scripts/install.ps1)))
```

To read the v1.0.0 installer before it runs, inspect first:

```powershell
irm https://raw.githubusercontent.com/ogulcan27/stay-in-the-loop/v1.0.0/scripts/install.ps1 -OutFile install.ps1
notepad install.ps1
& ([scriptblock]::Create((Get-Content .\install.ps1 -Raw)))
```

## First steps

Open Claude Code in your project and type:

```text
/stay-in-the-loop
```

On the first run it asks before it creates `docs/learning/` in your project. Then it catches you up on the project work and teaches what you need.

| You want to | Type |
|---|---|
| Catch up and learn, after the work | `/stay-in-the-loop` |
| Only understand what changed, no lessons | `/stay-in-the-loop sync` |
| Learn while Claude works on a task | `/stay-in-the-loop work <task>` |
| Keep working in Work Mode | Type your next requests as usual |
| Answer a teaching question | Reply in your own words |
| Skip a question for now | "Not now". The concept becomes learning debt; work continues |
| Turn the session into learning notes | "Update the learning notes" |
| See your Work Mode sessions | `/stay-in-the-loop work status` |
| Close Work Mode | `/stay-in-the-loop work stop` |
| Continue a session in a new Claude Code session | `/stay-in-the-loop work resume <WS-id>` |

Work Mode stays on for the rest of this Claude Code session, until you stop it. It never starts by itself and never carries into a new session; resuming is always explicit. Work Mode also needs `uv` and Python 3 on your PATH.

A learning reply never approves commits, merges or other decisions. Ask for those directly.

The full argument list (`latest`, `pending`, `catch-up`, `map`, `concept`, `debt`, `integrity` and more) is in [Commands](#commands).

## See it in action

> **Scripted example, not a learning result.** The excerpts below come from a runtime check of the skill in Claude Code 2.1.335 on a disposable project. The learner's lines were scripted test input, not a person. The skill writes learning content in Turkish with English technical terms; the dialogue is translated here. Full sanitized files: [docs/examples/WORK_MODE_LRU_CACHE.md](docs/examples/WORK_MODE_LRU_CACHE.md).

**1. The request.**

```text
/stay-in-the-loop work Add a tiny Python function lru_get(cache, key) to cache.py: if key is in the
OrderedDict cache, move it to the end and return its value, else return None. After the change is
verified, teach me the one concept that matters and ask me one question.
```

**2. The work comes first.** Claude starts work session `WS-20261203-01`, writes `lru_get`, and checks a hit and a miss (`PASS`).

**3. A teaching moment.** The change hides one idea that matters for any cache: in an LRU cache, a *read* changes the order. Claude teaches it in three short steps.

```text
Simple:           The order inside the OrderedDict records who was used last. So a read is also a
                  write that updates the order.
Analogy:          A stack of books. You put the book you read back on top. Untouched books sink.
Project context:  cache.move_to_end(key) moves the key to the "most recently used" end.
```

The same idea as a causal chain:

```mermaid
flowchart LR
    R["Read a key"] --> M["move_to_end(key)"]
    M --> U["Key becomes most recently used"]
    U --> F["Front key is least recently used"]
    F -->|"cache full"| E["Evict the front key"]
```

**4. One question, then Claude waits.**

```text
Assume the front key is removed when the cache is full. If we remove the move_to_end line,
when is the wrong key removed? Which rule does the cache then follow?
```

**5. The learner answers** (scripted):

> Moving the key to the end marks it as the most recently used one. When the cache is full you pop from the front, and the front is then always the least recently used key, so the eviction choice stays correct in O(1).

**6. The assessment is honest.** The answer is correct, but it describes the code *with* the line. The question asked about the code *without* it. Claude keeps the correct part, names the gap, and records `NOT_DEMONSTRATED`. The concept's status becomes `NEEDS_REVIEW`, not `UNDERSTOOD`.

**7. The user closes for the day and approves the notes.** *"Adaptive Learning'i güncelle, bugünlük kapatıyoruz."* ("Update Adaptive Learning, we are closing for today.") The open point becomes learning debt `KD-WS-20261203-01-01`. Claude writes the notes, closes the session and reports project progress and learning progress separately.

**What stays in the project:**

| File | What it holds for this session |
|---|---|
| `docs/learning/sessions/WS-20261203-01/WORK_SESSION_LOG.md` | Every step in order: task, teaching, question, the learner's exact words, assessment, approval |
| `docs/learning/state/UNDERSTANDING_LOG.md` | The question (`PENDING`) and the assessed answer (`NOT_DEMONSTRATED`) |
| `docs/learning/state/LEARNING_QUEUE.md` | Open learning debt for the part not yet shown |
| `docs/learning/sessions/WS-20261203-01/ADAPTIVE_LEARNING.md` | The learning notes: the causal chain, a supplementary note with its source, and the open question without its answer, so it can be tried later |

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

- **Understand.** It finds project work you have not caught up on, using persistent evidence such as git commits, plan documents and issue keys, and summarizes it for you.
- **Learn if needed.** Only changes you must understand, and do not yet, become learning material. Routine changes are skipped.
- **Connect.** Concepts are linked into a per-project knowledge map.
- **Retain.** Reusable concepts and project experience are stored so they carry across projects.

| Mode | Purpose | Human Sync | ULA | Learning Coverage |
|---|---|---:|---:|---:|
| `/stay-in-the-loop sync` | Understand project work | Yes | No | Unchanged |
| `/stay-in-the-loop` | Understand and learn | Yes / reused | When needed | Normal workflow |
| `/stay-in-the-loop work <task>` | Learn during real work | No | No | Unchanged |

### The parts and how they cooperate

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

| Part | Job |
|---|---|
| **Human Sync** | A short, human-first explanation of what changed, why it matters and how the project now works. It explains; it does not teach or quiz. Decisions and evidence sit in a collapsed technical trace. |
| **ULA** (Universal Learning Architecture) | Lessons with depth levels L0 (map) to L4 (math). Light ULA writes a short note; Full ULA plans, builds and audits a lesson and asks for your approval first. |
| **Teaching module** (AMML, inside the skill) | Work Mode teaching: when to teach (before a decision, after a milestone, or to repair a misunderstanding), three domains (Theory, Engineering, System Design), one question at a time, assessment of your answer. |
| **Semantic Graph** | Concepts and their relations (requires, uses, depends on) for each project; drawn as the knowledge map. |
| **Persistence** | Concept Homes and experience notes, and an optional Personal Technical Library shared by your projects: one concept, one home. |
| **Work Session Log** | Append-only record of one Work Mode session, with your exact words. Evidence and recovery; it never gives a status. |
| **Understanding Log + learning debt** | The only authority for what you have shown you understand, and for what is left open. |
| **Derived views** | `STAY_IN_THE_LOOP.md` and `ADAPTIVE_LEARNING.md` are rebuilt from the records above. They are for reading, not evidence. |

### Material, evidence, authority, view

The skill keeps four kinds of learning content apart, so a nice explanation is never mistaken for learning.

| Kind | Example | Counts as understanding? |
|---|---|---|
| Learning material | A lesson, a Concept Home, Claude's explanation | No |
| Learner evidence | Your own answer, quoted exactly from the session | Only after assessment |
| Authoritative understanding | A `DEMONSTRATED` row in `UNDERSTANDING_LOG.md` | Yes, this is the record |
| Derived view | Status tables in `STAY_IN_THE_LOOP.md` or `ADAPTIVE_LEARNING.md` | No, they copy the record |

"Understood", "ok" or "got it" is not evidence. Finished work, a finished lesson or a passing test is not evidence either.

### A Work Mode session

```mermaid
flowchart LR
    S["/stay-in-the-loop work task"] --> A["ACTIVE: work, teach, one question at a time"]
    A -->|"Update the learning notes"| N["Notes revision written, work continues"]
    A -->|"work stop"| C["CLOSED: two-part report"]
    A -->|"new Claude Code session"| I["Not active there"]
    I -->|"work resume WS-id"| R["ACTIVE again"]
    C -->|"work resume WS-id"| R
```

- In the same Claude Code session, every later prompt carries a short Work Mode reminder, also after `/compact`. No reminder means Work Mode is not active in that turn.
- Update approval is deliberately narrow. A refusal, a deferral, an unrelated answer or an unclear message never approves. Each approval is used once, and a refusal sent after an approval cancels it before anything is written.
- The closing report has two parts: project progress and learning progress.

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
| `docs/learning/sessions/<WS>/WORK_SESSION_LOG.md` | What happened in one Work Mode session, in order | The Work Mode writer only |
| `docs/learning/sessions/<WS>/ADAPTIVE_LEARNING.md` | Your personal notes for one session, only after you approve | The Work Mode writer only |
| `docs/learning/state/UNDERSTANDING_LOG.md` | Questions and assessed answers: the authority | Learning pass or Work Mode writer |
| `docs/learning/state/LEARNING_QUEUE.md` | Open learning debt: the authority | Learning pass or Work Mode writer |

`docs/learning/STAY_IN_THE_LOOP.md` is built for progressive disclosure. It renders in GitHub preview, and the essentials are open while details are collapsed:

- **Project Home:** links to every part, with stable anchors, and the latest learning sessions.
- **Project in 60 Seconds** and a **Project Journey:** each synced unit as problem → action → result, with the current position marked.
- **Human Sync sections:** one per work unit: what was done, key terms, a mental model, why it matters; decisions in a collapsed technical trace.
- **Concept pages:** the meaning, semantic relations, a short **Recall** of each earlier concept it builds on, and the learning path with L0–L2 open and L3, L4 collapsed.
- **Knowledge map:** a Mermaid map of concepts and relations, with local zoom maps.
- **Learning debt:** what is still open.

Internal state files under `docs/learning/` still exist for incremental sync, checkpoints, integrity, coverage and resume. You normally do not need to read them. The knowledge file is rebuilt from that state when needed and is updated section by section.

System Design is the primary learning axis. Data structures and algorithms appear only when they are computationally relevant.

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

## Validation status

| What | Status |
|---|---|
| Technical implementation (Work Mode, adaptive teaching, learning records) | Accepted after independent review. The development test suites and mutation checks pass. |
| Claude Code runtime | Checked with Claude Code 2.1.335 on Windows, on disposable projects, with a scripted learner. `/clear`, interactive `/resume` and macOS / Linux were not checked. |
| Learning effectiveness | **Not demonstrated.** No study with real learners has been done. The G2 pilot gate is not approved. |
| Teaching judgment | When to teach, question quality and answer assessment are Claude's judgment, guided by the skill's instructions. The scripts enforce the record rules, not the judgment. |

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

**Non-interactive.** Pass `-Scope Project` or `-Scope Personal` to skip the menu. `-Repository <owner/repo>` and `-Ref <tag-branch-or-commit>` override the defaults (`ogulcan27/stay-in-the-loop`, `v1.0.0`). Parameters go after the quick-install command:

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/ogulcan27/stay-in-the-loop/main/scripts/install.ps1))) -Scope Personal -Ref main
```

**Release archive.** `scripts\build-release.ps1` builds `dist\stay-in-the-loop-v<VERSION>.zip` and `dist\SHA256SUMS.txt`. Install it with `scripts\install.ps1 -Scope Project -Archive <zip>`. No GitHub Release has been published yet.

**Updating** replaces only the skill engine, atomically and with rollback. An existing install is never overwritten silently.

```powershell
powershell -ExecutionPolicy Bypass -File scripts\update.ps1 -Scope Project -ProjectPath C:\path\to\your-project -Ref main
powershell -ExecutionPolicy Bypass -File scripts\update.ps1 -Scope Personal -Ref <tag-or-branch>
```

Without the clone, add `-Update` to the quick-install command, for example `... -Scope Personal -Ref main -Update`. Restart any open Claude Code session afterwards.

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

On macOS or Linux, copy `.claude/skills/stay-in-the-loop/` from a checkout manually. This path is untested.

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
- Committing `docs/learning/` to your repository is your choice.
- The active project is always the directory Claude Code was started in (its git top level). Additional working directories, other repositories and the Personal Technical Library never select or replace the active project.
- The Personal Technical Library follows *One Concept, One Home*: each concept has one canonical page that all your projects link to. Its location is set in `docs/learning/state/LEARNING_CONFIG.md`. If it is not configured, the skill asks whether to set it up, keep knowledge local to the project, or decide later.

</details>

### Learning authority, evidence and debt

<details>
<summary><strong>Rules the records follow</strong></summary>

- `UNDERSTANDING_LOG.md` is the only record of demonstrated understanding. Rows are appended, never changed. A concept's status (`NOT_STARTED`, `IN_PROGRESS`, `NEEDS_REVIEW`, `UNDERSTOOD`) is derived from its latest assessed row.
- `LEARNING_QUEUE.md` section B is the only record of learning debt. Debt closes only when a `DEMONSTRATED` answer refers to it.
- An answer is credited only if it appears as your message in this session's Claude Code transcript, after the question.
- Work Mode records go through one writer, `scripts/sitl_learning.py`: one command is one validated transaction. It refuses (`BLOCKED`) instead of guessing.
- Adaptive Learning sections are labelled `SESSION` (discussed, with event references), `SUPPLEMENTARY` (added afterwards, with a required source, never counted as learned) or `UNRESOLVED`.

Details: [Architecture](docs/amml-integration/ARCHITECTURE.md), [Work Mode usage](docs/amml-integration/USAGE.md).

</details>

### Recovery

<details>
<summary><strong>What happens after an interruption</strong></summary>

- Learning passes can be resumed with `/stay-in-the-loop resume`; `new` and `abandon <pass-id>` handle a pass you do not want to continue.
- Work Mode writes use a lock and a journal and are replaced atomically. After an abrupt stop, the next writer command reports `BLOCKED` with a pending transaction. If no other Claude Code session is writing, allow `recover --break-lock`.
- `/stay-in-the-loop work resume <WS-id>` shows open questions, open debt and the last events of a session.
- `/stay-in-the-loop integrity` checks stored knowledge and suggests safe repairs of derived files.

</details>

### Requirements and compatibility

| | |
|---|---|
| Runtime | Claude Code with skills support. Tested with 2.1.311; Work Mode tested with 2.1.335. |
| Installer | Windows PowerShell 5.1+ (tested on 5.1) |
| Work Mode | `uv` and Python 3 on PATH; standard library only |
| Git | Optional; used as project evidence when present |
| Development tests | Python 3, standard library only |

No binaries, no third-party dependencies, no network calls from the skill.

### Known limitations

- **Language.** Generated learning content is in Turkish, with technical terms in English. A configurable output language is not available.
- **Platform.** Claude Code only. The installer is tested only on Windows PowerShell 5.1.
- **Scope.** The knowledge map is per project. The Personal Technical Library is single-machine.
- **Judgment.** Some decisions, such as whether two concepts are the same, rely on Claude's judgment. When unsure, the skill asks you.
- **Approval wording.** Work Mode recognises a small set of explicit update approvals and asks once when a message is unclear.
- **Cost.** Full ULA uses many tokens, so it runs only for concepts that need it.
- **Version number.** `main` and the v1.0.0 tag both report version 1.0.0; `main` has later changes that are not yet released.

### Security

- The learning workflow is Markdown instructions. Work Mode runs the skill's own local Python scripts: a read-only prompt hook, active only after you invoke the skill, and the learning-state writer. They make no network requests and change no settings.
- Quick Install runs a remote PowerShell script. Running a remote script executes code from the referenced repository; inspect it first if you prefer, and pin a tag or commit.
- SHA-256 verification protects package integrity: it detects corrupted, incomplete or modified files. It is not publisher authentication, because the manifest comes from the same source.

### Repository layout

| Path | Contents |
|---|---|
| `.claude/skills/stay-in-the-loop/` | The skill: `SKILL.md` router, `references/` contracts (including `references/amml/`), `ula/`, `templates/`, `scripts/` |
| `scripts/` | Install, update, verify, uninstall and release scripts |
| `distribution/manifest.json` | SHA-256 manifest of the skill package |
| `tests/` | Development test suites and mutation checks |
| `docs/amml-integration/` | Work Mode and adaptive learning: architecture, usage, runtime evidence, readiness record |
| `docs/audit/` | Historical development audit records |
| `docs/examples/` | Example outputs |

### Development

```text
uv run --no-project python tests/run_all.py
```

The suites use only the Python standard library. They cover the protocol models, end-to-end integration, a static audit, the installer (Windows PowerShell), Work Mode, and mutation checks. Build the release package with `scripts\build-release.ps1`. The architecture map is in [`docs/audit/V1_ARCHITECTURE_MANIFEST.md`](docs/audit/V1_ARCHITECTURE_MANIFEST.md).

Versioning follows [Semantic Versioning](https://semver.org/). See [`CHANGELOG.md`](CHANGELOG.md) and the [v1.0.0 release notes](docs/RELEASE_NOTES_v1.0.0.md).

## License

Stay in the Loop is released under the [MIT License](LICENSE).
