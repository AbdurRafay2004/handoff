# Skill Workflow — what to reach for, when

Personal map for the post-v1.2.0 setup: handoff owns state AND process;
everything else is a domain tool it calls. superpowers + mattpocock are
**disabled** — their value was forked into handoff's skills (see
ATTRIBUTION.md). Don't re-enable them; that reintroduces competing sequencers.

This map applies in Claude Code and local Codex. Named slash commands are
host-specific examples: use an available review/browser/automation capability,
or direct review and project commands when a named built-in is absent. In Codex,
use its goal and automation tools only when requested. See [CODEX.md](CODEX.md)
for hook setup and limitations.

## Three layers (updated)

- **State** — handoff memory (`.handoff/`: STATUS, RULES, CONTEXT.md,
  tasks, LEARNINGS). Automatic via hooks.
- **Process** — handoff `workflow` + its technique skills. Mine, owned,
  tier-driven. `workflow` alone decides sequencing and how much ceremony a
  task gets.
- **Domain / services** — frontend-design, cloudflare, supabase, dataviz,
  rampstack (client-service library: SEO, brand, content, growth). Execution
  of specific work; the pipeline calls them, they never run the pipeline.

## The one rule that replaces everything else

**Declare the tier, then let the tier decide the process.**

| Tier | What | Process |
|---|---|---|
| T1 | copy, styling, small edits | inline → typecheck+lint → done. No brief, no plan, no agents. |
| T2 | normal features | brief + bullet plan together → one approval → build → tests on affected path → review → evidence |
| T3 | money, auth, user data, migrations | written spec with a numbered pass list, I approve once → TDD → security → one fresh reviewer → full verify → runbook ship → retro |

If heavy process lands on a light task: say "this is T1". That ruling stands.

In repos with `.handoff/`, the SessionStart hook injects a short version of
this table every session, so the tier gets declared without typing `/workflow`.

For T2, review the scope, approach, and verification together. Approval already
given for the same scope and approach counts; don't ask again unless something
materially changes. T3 has one approval before building: the spec and its pass list.

Responses should explain the result and why it matters in complete, connected
sentences. Keep useful technical detail, name the actual things involved, and
respect the user's requested depth. The workflow and default RULES carry this
communication guidance.

## The pipeline, phase by phase

1. **Brief** — `handoff:brief`. Questions one at a time, code cited
   `path:line`. T2: summary for the combined review; T3: my one approval, on the spec and its pass list.
2. **Plan** — `handoff:plan` (T2/T3). Premise challenged first; spikes for
   unknowns; `handoff:design` when interfaces/seams are the question.
   T2: one combined brief/plan approval; T3: build order added to
   the approved spec, no second approval.
3. **Build** — inline by default. `handoff:tdd` (T3 mandatory).
   `handoff:delegate` ONLY for context-flooding work or true parallelism.
   `frontend-design` for UI. Bug → `handoff:debug`; 3+ failed fixes →
   `handoff:architecture`.
4. **Verify** — typecheck/lint/tests/build, then `/code-review` (T2+),
   built-in `verify`/`run` to drive the app, `simplify` once green,
   `handoff:browser-qa` for real-browser QA, `handoff:security` +
   `/security-review` (T3). Gate: `handoff:verify-done` — evidence I can
   judge, including the Spec check (is it what I asked?).
5. **Ship** — `handoff:ship`. Branch → PR → merge → deploy (knows wrangler /
   Vercel / Convex-before-frontend / Supabase migrations) → smoke check. T3:
   launch runbook with rollback criteria set BEFORE deploying.
6. **Learn** — `handoff:learn` (T3/incidents only). CHANGELOG + LEARNINGS.md;
   RULES.md only when I explicitly accept a new rule.

## When X happens, reach for Y

| Situation | Reach for |
|---|---|
| Something's broken / test fails | `handoff:debug` — no fixes before root cause |
| 3+ fixes failed | `handoff:architecture` |
| "Is it actually done?" | `handoff:verify-done` |
| Deploy / release / go live | `handoff:ship` |
| Codebase feels painful | `handoff:architecture` (proactive scan) |
| QA the site in a browser | `handoff:browser-qa` |
| Full security audit | `handoff:security` (diff-only: `/security-review`) |
| Search/build would flood context | `handoff:delegate` |
| New repo (mine or client) | `handoff:setup`, then `setup-pre-commit` + `git-guardrails-claude-code` (one-time hardening) |
| Watch a deploy / recurring check | `/loop` (self-paced) — or `schedule` if unattended |
| Grind the backlog / drive work to done | `/goal` with a measurable condition (tiers still gate T3) |
| Nightly client-site QA | `schedule` + `handoff:browser-qa` |
| Merge conflict mid-ship | `resolving-merge-conflicts` |

## Time operators — goal, loop, schedule (built-in)

Not phases — they run phases *across time*. Pick by the question:

- **`/goal <condition>`** — *keep working until WHAT?* Persistent objective,
  auto-checked each turn by a fast model, clears when met. Best:
  `/goal tasks/now/ is empty` (backlog grinder), `/goal all tests pass and
  lint is clean`. Add a bound: "…or stop after 20 turns".
- **`/loop`** — *re-run WHEN, while I'm at the machine?* Fixed interval
  (`/loop 5m check the deploy`) or self-paced (prompt only — usually cheaper,
  can Monitor instead of poll). Session-scoped; dies with a new conversation.
- **`schedule`** — *run WHEN, while I'm gone?* Cloud cron, machine off, 1h
  minimum. Best: nightly `browser-qa` against client production sites.

**Tier guardrail:** an autonomous goal/loop may drive T1/T2 to completion, but
a T3 approval gate ALWAYS outranks the goal — it stops and waits for me.
Never let "empty the backlog" self-approve money/auth/data work.

## Occasional / opt-in

- **Client marketing/SEO/brand/content work** → rampstack families, per
  engagement. They're services, not pipeline.
- **Post-launch marketing clip** → `social-showcase-video`.
- **Writing** → writing-fragments / writing-beats / writing-shape / edit-article.

## Rules of thumb (updated)

- **One sequencer.** `workflow` owns order and ceremony; every other skill
  contributes technique. If a skill starts running its own workflow, that's a
  bug in the skill — fix the skill, don't obey it.
- **Evidence over claims.** I judge demos, test output, and preview URLs —
  never "the code looks right".
- **One of each spine:** one task system (`.handoff/tasks/`), one meaning
  for `CONTEXT.md`, one learnings file (`.handoff/context/LEARNINGS.md`).
- **Versions ship via git push** — a GitHub marketplace reads GitHub, not the local
  clone. Bump both host manifests and the marketplace version, commit, PUSH,
  then refresh the marketplace with the current host's plugin management UI/CLI.
- **Keep STATUS.md ≤ 25 lines.** It's injected every session; drift here is
  the single biggest measured token leak (502 lines ≈ 12k tokens/session on
  one real install before pruning).
