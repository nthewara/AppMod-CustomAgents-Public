# Modernisation sizing rubric

## Meaning and limits

The catalogue is a sound starting point for discovering effort, not a formula
that predicts delivery from counts. Size is specific to one agreed scope and
current-to-target gap. It is not an inherent property of an application.

| Dimension | Meaning | Not a substitute for |
|---|---|---|
| 6-R strategy | Current-to-target disposition, including Mixed by component | Change depth or an automatic effort multiplier |
| Archetype | Where the known work is concentrated | Disposition, technology or team structure |
| S / M / L / XL | Relative delivery-work band for an agreed option | Tokens, person-days, price or schedule |
| Shallow / Moderate / Deep | Greatest evidenced change depth in the option | Amount of work |
| Confidence | Support for the classification from assessment/execution evidence | A size multiplier or statistical probability |

Use separate AI-token-work and human-work indices. Delivery size is the larger
of their bands, not their sum or average. This conservative policy prevents an
AI-friendly rewrite from hiding extensive human assurance. There is no exchange
rate between the indices. Their meaning is provisional until calibrated.

## Dispositions and change depth

[Microsoft's published six Rs](https://learn.microsoft.com/en-us/azure/app-modernization-guidance/plan/the-6-rs-of-application-modernization)
are Rehost, Replatform, Refactor, Rebuild, Retire and Retain (checked 2026-10-27).
`Re-architect` is this programme's explicit extension, not a seventh category
claimed to be in that Microsoft article. Normalise `Rearchitect` and
`re-architect` to `Re-architect`. Describe replacement/sourcing separately;
do not manufacture an eighth disposition.

Assess disposition per component from the gap. Do not apply a numerical
6-R multiplier or a universal ordering. A small rebuilt utility can require less
work than rehosting a large operational estate.

Report strategy explicitly alongside the other four dimensions. When all
components share a disposition, use that disposition. Otherwise report Mixed
and list the distinct dispositions without imposing a priority order.
Keep `Re-architect` visibly marked as the programme extension. A recorded
classification with `targetConfirmed: false` is provisional, not approved scope.
If the target cannot be established at all, do not manufacture a disposition:
request it and stop before creating a scored manifest.

| Depth | Evidence anchor | Often associated with |
|---|---|---|
| Shallow | Compatibility/configuration adjustments; behaviour and boundaries retained | Rehost, some Replatform |
| Moderate | Substantive code, provider, contract or data adaptation; core structure retained | Refactor, some Replatform |
| Deep | Reimplementation, changed boundaries/ownership, transaction or domain redesign | Rebuild, Re-architect |

These are associations, not forced mappings. Record depth per change row and
explain the highest depth in the summary, even when it affects only a small
component. Retire is assessed by actual decommissioning work; Retain with no work
has no delivery size. A changed component that needs no scored work still needs
a scope explanation. There is no default target stack.

## Six catalogue dimensions

| Dimension | Baseline scope and complexity | Database increment | Integration increment |
|---|---|---|---|
| Business rules/features | Distinct retained behaviours, exceptions, interactions, multi-step flows and regression coverage | Translate stored rules, triggers and platform-specific semantics; revalidate affected features | Adapt affected workflows, failures and outcome validation |
| Data objects/contracts | Distinct transformation patterns, nested shapes, formats, compatibility and versioning, not every generated class | Verify changed types, precision, dates, collation, null semantics and mappings | Payload/schema/validation changes; adapters and version coexistence |
| Domain entities | Affected persistence mappings, relationships, invariants, history and data quality | Schema/provider conversion, extraction/load, volume, reconciliation, downtime, rehearsal and rollback | Only required identifiers, reference data, synchronisation and ownership changes |
| Integrations | Affected boundaries, coupling, semantics, testability and owners | Direct SQL reporting, ETL and other consumers; API-only consumers may remain unchanged | Protocol/endpoints/authentication, retries, idempotency, ordering, contract tests and coordinated cutover |
| Technical dependencies | Upgraded/replaced dependency groups and embedded breaking changes, not total package count | Drivers/providers/ORM dialects, database-specific access and reporting | SDKs, connectors, client libraries and protocol support |
| Security controls/findings | Distinct remediation and verification actions; severity indicates urgency, not effort | Re-establish identity, permissions, encryption and auditing even without findings | Reassess trust boundaries, auth, credentials, data exposure and assurance |

Include platform, observability, performance, accessibility and operational work
where in scope. Catalogue categories are evidence lenses, not additive buckets:
one implementation can satisfy many rules, entities and findings.

For example, one provider migration row may reference entities, contracts and
dependencies together. Put translation of stored business rules in another row
only when its implementation and acceptance boundary are distinct. A database
consumer that is also an integration gets one row, tagged with both impacts.
The scorer catches repeated IDs/deliverable keys, not semantic overlap.

Database impacts must also pass the mandatory registry reconciliation. For each
component, inventory the actual item IDs in all six source registries and assign
every ID an evidenced work/unchanged/not-applicable/unknown decision. Work
decisions link to scored database-impact rows carrying that ID, its source
evidence and the same component. One area may satisfy several decisions and
is still counted once. Missing reviews, newly added unreviewed IDs, work without
links and unknown impacts withhold the full classification regardless of
completeness booleans. See the skill's procedure and input contract.

Determine execution location from evidence, not the business-rule category or a
field called `trigger`. Stored procedures/functions/triggers and computed
columns can embed behaviour; application calculations and historical SQL
backfills can also require equivalence checks. Database-only reference objects,
SQL-defined constraints/indexes and direct database consumers belong in scope
even when the ORM does not expose them. No SQL object was supplied is not the
same as no SQL object exists. If evidence is insufficient, use unknown.

The scorer checks structural coverage and links, not the correctness of a
no-change claim or the contents of a procedure. Source review must determine
what actually changes. Do not add a flat database multiplier: translate and
verify the affected behaviour, widen its existing work area or add distinct work.
Extra effort can remain inside the same t-shirt band.

An unchanged integration may need regression validation but not an adapter.
Batch genuinely identical validation; retain distinct ownership or semantic
differences. More integrations increase work only when they add non-overlapping
adaptation, validation or coordination.

## Legacy and uncertainty

Age is not an effort multiplier. It can prompt investigation of observable
drivers: unsupported protocols, missing documentation, tight coupling, unavailable
sandboxes, absent owners, limited tests or platform-specific semantics.
Record each supported driver and its evidence. Otherwise mark it unknown.

Separate active coordination effort from waiting time. External approval and
test-window delays belong in dependency/critical-path notes, not invented
person-days or token counts. Nonfunctional requirements can dominate a small
codebase and must appear in the ledger.

## LOC

Use physical LOC with measurement method, revision, component/language coverage,
and generated/vendor/test exclusions. Distinguish total maintained code from
affected code. Record database code separately when measured; absent database
source is not zero database behaviour. Do not multiply LOC by tokens or human
hours. A large untouched codebase can have a narrow migration scope.

Source LOC evidence generally lives under `Assessments`; verify another source
location with the user rather than requiring relocation. Evidence must resolve
inside the workspace for the scorer; external evidence needs an authorised
provenance-preserving export. Generated input manifests and manual LOC records
live under the `Assessments\sizing` run. Preserve original provenance.
If measurement is impractical, ask the user for a manual count or range and its
scope/exclusions. Persist and label the response as user-provided, distinguishing
measured from approximate. Manual input is valid context; it is not independent
verification. Unknown count, exclusions or revision remain explicit limitations.
If LOC remains unavailable after asking, publish the known work subtotal and
withhold a full classification; never guess LOC from a report size.

## Relative work anchors

Score each non-overlapping delivery area independently for AI work and human
work. Use `[low, high]` from these anchors, or null for unknown work. Zero is
permitted only as `[0, 0]` with an explanation (for example no AI use for an
external approval). A lower bound of zero with a positive upper bound represents
bounded optional work. At least one indicator must represent actual work.

| Anchor | AI-token-work interpretation | Human-work interpretation |
|---|---|---|
| 1 | Isolated understood edit and focused verification | Isolated review/check with an established procedure |
| 2 | Several local edits with established patterns | Small local implementation/review and acceptance |
| 3 | Related edits and repeatable tests across a small boundary | Related implementation/validation with one understood owner |
| 5 | Cross-component adaptation with multiple verification surfaces | Cross-component decisions, coordination or assurance |
| 8 | Substantial coupled transformation and iterative verification | Significant data transition, coupled acceptance or operational rehearsal |
| 13 | Broad but understood transformation with extensive verification | Broad multi-owner transition and assurance; split further when boundaries permit |

Assess AI work for a stated model/tool/context and test workflow. Include
investigation, context reloading, failed attempts, tests and rework in the
judgement. Do not equate generated tokens with all usage or inference cost.
Assess human work assuming the declared AI workflow; do not score a fully manual
implementation and add AI assistance on top.

Provisional aggregate bands are S = 1-8, M = 9-21, L = 22-55,
XL = 56-144. These are local policy anchors, not Microsoft standards or empirical
delivery ratios. Zero means no delivery work; above 144 is exceeds-rubric.
The same bounds apply separately to both indices. Summation is an operational
heuristic over consistently decomposed work, not a mathematically validated
ratio scale. Keep decomposition granularity consistent between applications.

For each index sum lows and highs, then map both to bands. The overall interval
takes the larger low and larger high across the two indices. If bounds occupy
different bands, publish a range (for example M-L), not a confident single size.
Unknown work or unmet evidence gates withholds the full size while exposing
known subtotals. Out-of-rubric work remains explicit.

## Archetype and confidence

Group known row effort by category using the larger of each row's AI/human
upper bounds. Categories map to Behaviour-led, Contract-led, Data-led,
Integration-led, Dependency-led, Assurance-led and Platform-led.
An archetype requires strictly more than 50% of known effort in one category;
otherwise use Mixed. This is a descriptive heuristic, not another multiplier.
Unknown work can change the archetype; label its basis as known work only.

Low confidence applies if inputs/decisions/alignment/coverage/overlap review are
missing, bounds are unknown or material questions remain. Medium applies to a
complete reviewed assessment with no material open questions. High additionally
requires relevant execution evidence such as a representative migration spike,
reconciliation rehearsal or verified contract test. Evidence about an unrelated
test does not qualify. Review assertions manually; the scorer cannot prove them.
Sizing confidence does not establish calibration: High can still be uncalibrated.

## Calibration and soundness

Before predicting numbers, collect completed comparable work with frozen scope,
area breakdown, before/after revisions, model/tool settings, billed input/output
and cache tokens, retries, test work, human active effort, rework and elapsed
waiting time. Do not count human time twice across concurrent contributors.

Calibrate AI and human indicators separately against outcomes. Use held-out
projects, check underestimation and interval coverage, and revisit decomposition
and band boundaries. Record model/team/cohort and rubric version. Do not fit and
validate on the same small sample. Forecast cost only with explicit model pricing
and labour-rate assumptions; neither is supplied here.

Automated tests establish deterministic behaviour, invariants and error handling,
not predictive accuracy. This framework is methodologically defensible for
provisional relative comparison, but empirical accuracy remains unvalidated.
