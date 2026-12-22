---
name: plan
description: Use when a task is T2/T3 — before building a feature that spans multiple files or carries risk. Produces a short plan — a goal, hard limits, a numbered pass list and the order of work — and leaves the implementation route to the builder.
---

# Plan

Part of the **Plan** phase — see the `workflow` skill for tiers and sequencing.

Say what the result must do and how it will be judged. Leave how to get there
to the builder. Code written in a plan is paid for twice and is often wrong by
the time it is used; a clear pass list catches a bad result whichever route
was taken.

## Tier scaling

- **T1:** skip this skill — no plan, just do the task.
- **T2:** short plan as bullets in chat — files to touch, order of work,
  verification step. Include the scope summary for the workflow's single
  combined brief/plan review. No document or separate second approval.
- **T3:** the user approves the spec from `brief`, including its pass list.
  That is the one approval before building. Then add a short "Build order"
  section to the same file and start. Come back to the user only if planning
  shows that the scope, a pass-list item, or the risk must change.

## Step 0 — challenge the premise

Before planning the how, spend a paragraph on the whether. Is this the right
problem at all, or a proxy for a simpler outcome — and what actually breaks if
we do nothing? Does existing code already solve part of it? For T3, do this
before the user approves the spec, and name a clearly better or smaller version
of the ask if there is one.

## Scope check

If the spec covers multiple independent subsystems, it should have been
decomposed during `brief`. If it wasn't, stop and suggest one spec per
subsystem — each producing working, testable software on its own.

## Build order (T3)

Add this to the spec file. A page is usually enough.

```markdown
## Build order

**Approach:** [2–3 sentences, and the main alternative rejected]
**Hard limits:** [what must stay the same — exact values, names, versions]

1. [Slice] — area: `path/or/folder`; satisfies pass-list items 1, 3
   Interfaces others rely on: [signatures or schema, only where shared]
2. ...
```

- **Each slice is vertical** — a thin, complete path through the layers it
  touches, verifiable on its own; never a horizontal pass over one layer.
- **Every pass-list item belongs to a slice.** An item with no slice is a gap.
- Name exact files and signatures only where a wrong guess would be costly:
  shared interfaces, schemas, and code other work depends on.
- Follow the codebase's existing patterns.

**Write out detailed steps with code only when** the user asks, or a much
weaker model will do the building without this context.

## Migrations and money

These need more than a pass list, because a mistake can't simply be redeployed.
Put them in the spec before approval:

- **Worked examples:** real input numbers and the exact expected results,
  including rounding and a zero, partial, or refunded case.
- **Undo:** how to get back, tested on non-production data before release. If
  something cannot be undone, say so plainly.
- **Dry run:** how many rows will change, and how totals are compared before
  and after.

## Spikes

When a design question blocks the plan ("does this state model hold up?"),
answer it with a throwaway prototype, not debate. A spike answers exactly one
question, with one command to run and no polish. Record the answer in the spec,
then delete the prototype.

## Self-review

Read the plan once against the spec: every pass-list item has a slice, nothing
says "TBD" or "handle edge cases", and shared names match. Fix inline.

*Adapted from superpowers (MIT, © 2025 Jesse Vincent), gstack (MIT, © Garry Tan), and mattpocock-skills (MIT, © 2026 Matt Pocock); see ATTRIBUTION.md.*
