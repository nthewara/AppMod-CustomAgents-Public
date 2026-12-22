---
description: "Grill me round by round to settle an application's target stack and Azure services, then publish the decisions and a confirmed-target brief."
agent: Target Architecture Grill
argument-hint: "application scope or source roots, optional evidence.json / draft assessment-brief.json, optional prior grill-state.json to resume"
---

# Grill the target architecture

## Requirements

* Ground current-state facts from source, the reconciled evidence package and the
  assessment registry before round 1. Never ask me what evidence can answer. Do
  not modify application source or run scanners.
* Follow the agent's required grilling, design-tree and contracts skills.
  Resolve fallback skill reads from the workspace root under `.github/skills/`,
  using full workspace paths; never resolve them into a parent repository.
  Report inaccessible prerequisites explicitly instead of silently waiting.
* Ask the whole frontier each round as plain numbered text, with a recommended
  answer per question. Grill until the frontier is empty, no challenge is open and
  no fact is pending, or until I say "wrap up".
* Persist `grill-state.json` and regenerate the decision log after every round.
* Present the shared understanding and wait for my explicit confirmation before
  publishing a confirmed run or brief. Never infer consent or guess a digest.
* Do not scaffold code, author infrastructure code, provision, deploy or estimate
  cost or effort.

## Separate next invocation

After explicit confirmation and digest recording, select Modernization-Architect-v2
with the reconciled evidence package and the confirmed brief. Without an evidence
package, run the Assessment Reconciler first, then resume the grill to emit the
brief. Settled decisions are re-asked only if the new evidence changes them, but
the brief needs its own fresh confirmation. The `code-modernization` track fits
only a confirmed .NET 10 + React target. Pass confirmed landing decisions to a
separately agreed infrastructure delivery owner.

No scanner, implementation plan, infrastructure code or deployment is invoked by
this prompt.
