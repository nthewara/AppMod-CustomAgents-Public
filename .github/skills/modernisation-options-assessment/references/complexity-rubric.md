---
description: "Relative complexity anchors and rules for assessment-level estimates."
---

# Complexity rubric

Use the confirmed team's anchors/examples when supplied. Otherwise obtain explicit
approval of these provisional Fibonacci anchors before the Architect starts.

| Points | Anchor |
|--------|--------|
| 1 | Narrow understood change area with isolated validation |
| 2 | Small local scope, limited coupling and established checks |
| 3 | Related changes with understood integration/validation |
| 5 | Cross-component scope or data compatibility with multiple validation surfaces |
| 8 | Substantial coupling, data transition or operational/verification complexity |
| 13 | Broad understood area spanning multiple coupled concerns |

Points describe scope, coupling, data change and verification difficulty, not time
or guaranteed delivery effort. AI code-generation speed does not remove integration,
approvals or external dependencies.

## Effort bands (provisional)

The agency-facing report indicates effort as a T-shirt band. Each band is derived
from the **upper bound** of an option's total points, under the confirmed rubric. The
band table is provisional until it is confirmed alongside the rubric. Record its
basis in the report.

| Band | Option total points (upper bound) | Reading |
|---|---|---|
| S | ≤ 13 | Contained change in a few understood areas |
| M | 14–40 | Several coupled areas or a data transition |
| L | 41–100 | Broad, multi-component change with substantial verification |
| XL | > 100 | Programme-scale change; consider splitting by component |
| withheld | points null | Estimates withheld; state what unlocks them |

Bands never become hours, durations, dates, FTE or currency, and they never sum
alternative options.

## Skill profiles and roles

Derive skill profiles from the observed technology inventory and the preferred
option's dispositions. Record for each profile:
* the name and why it is needed;
* the components it covers;
* availability (`common`, `specialist` or `scarce`) and its provenance.

Availability is an inference unless the agency confirms it. Scarce profiles also
appear as a `skills` inaction risk with an agency confirmation. Roles describe a
focus (e.g. solution architect: target boundaries and decisions), not headcount
or allocation.

## Estimation rules

* Use anchored low/high values on the same confirmed rubric.
* Use `not-estimable`, `withheld` or `exceeds-rubric` with null bounds where
  appropriate; unknown is never zero. Explain what further assessment is needed
  without generating a delivery task backlog.
* Give each distinct change area one ID. Reuse that ID across alternatives when
  genuinely identical; document scope-specific differences as distinct areas.
* Within an option, included IDs are non-overlapping. Do not duplicate shared
  work or sum alternative options. Shared scope requires a documented judgement;
  arithmetic validation alone cannot prove non-overlap.
* A summary's `estimateKind` is `complete`, `subtotal` or `not-estimable`.
  Complete totals include all its change areas. Subtotals explicitly list excluded
  areas and limitations. Unestimated scope must never masquerade as a full total.
* Confidence needs reasons. Missing source/revision alignment withholds affected
  estimates, even if a scanner provided an effort figure.
