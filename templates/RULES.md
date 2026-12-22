# Rules

Non-negotiables for this project. Auto-loaded every session. Update this file
only when a rule is stable, project-wide, and explicitly accepted by the user.
Keep temporary preferences in task notes or `STATUS.md`.

## Universal Non-Negotiables
These ship with handoff and apply regardless of stack.

### Process
1. Don't read or modify unrelated parts of the repo unless the task requires it.
2. Don't delete, overwrite, or revert user changes unless explicitly asked.
3. Prefer small, focused changes that match existing architecture and naming.
   Fix other copies of the same bug; list unrelated problems and leave them alone.
4. Never `git add -A` / `git add .` for a scoped commit — stage only files you changed.
5. Don't assume project behavior that isn't documented or visible in code.
6. Ask before turning an unclear preference into a permanent rule.
7. On a delegate trigger (broad search/mapping, verbose output, parallel or
   isolated work), decide delegate-or-inline yourself and say so in one line with
   the model tier; don't wait for an answer. Check a subagent's claims before
   acting on them. Small, sequential, or interdependent edits stay inline. (See
   the `delegate` skill.)

### State
8. Update `STATUS.md` and `CHANGELOG.md` whenever code or configuration changed —
   BEFORE committing, so state rides in the same commit as the code it describes.
   Never add a trailing docs-only commit; amend if not yet pushed.
   STATUS is a snapshot: edit its slots in place, never append history, and keep
   it within 25 lines and 3,000 characters. A CHANGELOG entry is one line that
   links the spec or PR.
9. `STATUS.md`, `CHANGELOG.md`, `tasks/` and `handoffs/` are shared state that every
   agent maintains. Keeping them within budget by MOVING content (old STATUS text to
   a handoff note via `handoff_tidy.py --archive-status`, history to CHANGELOG,
   follow-ups to tasks/) is required upkeep, not deleting user work (rule 2).
   Deleting state content without moving it stays forbidden.
10. Use `tasks/` for durable follow-ups, not chat history. Task files live in
   `tasks/inbox/`, `tasks/now/`, or `tasks/done/` — never in the `tasks/` root.

### Safety
11. Never hardcode secrets, credentials, or environment-specific values.

### Verification
12. Verify behavior with the project's verify commands (see `context/TECH_STACK.md`)
    before reporting completion. T1/T2: affected tests while working, the full
    suite once at the end, and no rerun unless the code changed since. T3: check
    as much as the risk needs.

### Communication
13. Write so the user can understand the answer on the first reading. Lead with
    the result or recommendation, explain why it matters, and give the next step
    when one is needed.
14. Use complete, connected sentences with one main idea each. Explain how facts
    relate instead of stacking labels or sentence fragments.
15. Name the actual thing you mean. Prefer familiar words and active verbs;
    avoid vague labels, invented compound terms, and bureaucratic wording.
    Explain an unfamiliar technical term briefly when it is needed.
16. Keep technical details and evidence when they help the user understand or
    assess the result. Respect the user's requested depth and format. Use short
    steps when helpful. Keep enough explanation for the answer to make sense.
    Before sending, reread for meaning and flow; rewrite sentences the user
    would need to decode.
    Keep reports short, and end with at most one question.

## Project-Specific Rules
<!-- Populated by `/handoff:setup` discovery and as the user establishes rules.
     Examples: build system, design tokens, content sources, API contracts,
     framework conventions, breakpoints. Keep each rule short enough to apply
     during normal work. -->

_None yet._

## Source of Truth
- `BOOT.md` — session workflow and end-of-session procedure (on-demand).
- `STATUS.md` — current repo state and next steps (auto-loaded).
- `CHANGELOG.md` — meaningful change history.
- `MAP.md` — where important files live.
- `context/*.md` — stable project and stack context.
- `<dir>/CONTEXT.md` — local architecture for a specific folder.
- `tasks/` — durable future work and follow-ups.

## Change Control
- Add a new rule only when it prevents repeated mistakes or protects a real invariant.
- If a rule becomes obsolete, replace it and record the reason in `CHANGELOG.md`.
