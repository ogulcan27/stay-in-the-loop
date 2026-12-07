# Runtime evidence (Claude Code 2.1.335, Windows)

Disposable scratch projects with the skill copied in as a project skill. Nothing was installed globally; no real project was used. Learner lines were scripted test input. Sanitized extracts are in the review package (`runtime/`).

## Mechanism probe (before implementation)

| Question | Result |
|---|---|
| Does a SKILL.md frontmatter `UserPromptSubmit` hook run before the skill is invoked? | No |
| After invocation? | Yes, on every later prompt |
| After `/compact`? | Yes |
| After `--resume`? | No (hook removed) |
| Skill invoked twice? | Hook runs twice per prompt |
| Frontmatter `SessionStart` (compact)? | Did not fire; not used |
| `${CLAUDE_SKILL_DIR}` in the hook command? | Empty → path broken, exit 2 blocked the prompt. The command now resolves `CLAUDE_PLUGIN_ROOT`, the project skill dir, then the personal skill dir, and always exits 0 |

## Integration runs with the final skill

| Run | Scenario | Observed |
|---|---|---|
| rt1 | Project with only queue + config | Claude followed SKILL.md §9 and did not start Work Mode (correct). Found: the writer accepted this half-initialized state. **Fixed**: the writer requires the four §9 start files |
| rt2 | All prompts sent at once (bulk stream) | Prompts were delivered mid-turn as queued messages. An answer sent before any question was not credited (correct). Found: the writer never credited messages the user sent while Claude was working (transcript `attachment/queued_command`). **Fixed**: those count, with their send time |
| rt3 | Turn by turn: ordinary prompt → activation → answer → `/compact` → question → closeout | No reminder before activation. `work start` with the substituted session id. Work done and checked, then TEACH_AFTER (Basit / Benzetme / Proje bağlamı), one question, turn ended. Scripted answer missed the asked point → `NOT_DEMONSTRATED`, no new question. Reminder on every later prompt, including after compaction; session still known after compaction. Closeout: approval credited, note revision 1, debt kept OPEN, `verify` PASS, session CLOSED, two-part report |
| rt4a | New Claude session, new work session | Reminder from the second prompt on |
| rt4b | `--resume` of rt4a (same session id) | First prompt: no reminder; Claude said Work Mode is not active and named `work resume`. After `/stay-in-the-loop work resume`: recovery view, reminder returns on the next prompt |

## Not verified

- `/clear` and interactive `/resume` (same rule applies: no reminder → not active).
- macOS / Linux hook shell.
- A real learner; learning gain.
- Long sessions with many questions; multiple compactions.
