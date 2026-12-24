# Work Mode and Adaptive Learning: usage

Prerequisite: the project has `docs/learning/state/LEARNING_QUEUE.md` (run `/stay-in-the-loop` once) and `uv` on PATH.

## Typical session

```text
/stay-in-the-loop work Add an LRU cache to the API client
```

1. Claude starts a work session (`WS-YYYYMMDD-NN`) and says so in one line.
2. Claude does the authorized work. At meaningful points it teaches briefly (Theory, Engineering or System Design) and may ask **one** question. The lesson and the question are Claude's last message; the turn then ends. The lesson is recorded only after it was delivered this way and you replied.
3. Claude classifies each of your messages once: an answer, a bare self-report, a deferral, a question about the lesson, or something unrelated. Only an answer is assessed. A correct explanation resolves the matching learning debt once the concept has no open gap. "Understood" or "ok" is not evidence.
4. "I don't know" → Claude teaches it again from the basics; the question stays open. A question about the lesson → Claude explains, then asks the same question again.
5. "Not now" → the concept becomes learning debt. Work continues.
6. A learning reply never authorizes commits, Jira moves or decisions. Say those explicitly.

Every later prompt in the same Claude Code session carries a short Work Mode reminder (hook). No reminder means Work Mode is not active in this turn.

## Commands

| Command | Effect |
|---|---|
| `/stay-in-the-loop work <task>` | Start (or continue the active session of this Claude session) |
| `/stay-in-the-loop work status` | List sessions: ACTIVE / INTERRUPTED_OR_OTHER_SESSION / CLOSED |
| `/stay-in-the-loop work resume <WS-id>` | Continue in a new Claude session (explicit; never automatic) |
| `/stay-in-the-loop work stop` | Two-part report (project, learning), then close |
| "Adaptive Learning'i güncelle" / "Öğrenme notlarını güncelle" / "Update the learning notes" | Approve a notes update |
| "Evet" / "Yes" | Approves only as the reply to Claude's open suggestion |
| "Adaptive Learning'i güncelle, bugünlük kapatıyoruz" | Update notes, then close |

## Outputs

| File | Content |
|---|---|
| `docs/learning/sessions/<WS>/WORK_SESSION_LOG.md` | What happened, in order, with learner quotes |
| `docs/learning/sessions/<WS>/ADAPTIVE_LEARNING.md` | Approved learning notes; each section labelled SESSION / SUPPLEMENTARY / UNRESOLVED |
| `docs/learning/state/UNDERSTANDING_LOG.md` | Questions and assessed answers (authority) |
| `docs/learning/STAY_IN_THE_LOOP.md` | Project Home links the latest session notes |

## Limits

- Activation does not carry into `--resume` or a new session (verified). `/clear` and interactive `/resume` were not tested; treat them the same. Use `work resume`.
- The prompt that starts or resumes Work Mode carries no reminder yet; the following prompts do.
- Answers are credited only if they appear as your message in this session's transcript, after the lesson and question were delivered. An interrupt or system line is never your answer.
- A lesson sent just before Claude Code closes is not recorded; after `work resume` Claude teaches it again briefly. An open question can still be answered in the new session.
- When and how to teach, and whether an answer shows understanding, are Claude's judgment; the writer enforces the record rules only.
- Update approval is deliberately narrow (`references/amml/ADAPTIVE_LEARNING_UPDATE.md` §2). A refusal, deferral, unrelated answer or unclear message never approves; Claude then asks once for an explicit confirmation. Each approval counts once, also when the update turns out to be a no-op. A refusal or deferral sent after the approval cancels it before the note is written.
- Two ACTIVE concepts with the same name, or a name that is another concept's alias, block learning records for that name until you resolve the identity.
- After an abrupt stop, the next writer command reports BLOCKED with a pending transaction. If no other Claude session is writing, allow `recover --break-lock`.
