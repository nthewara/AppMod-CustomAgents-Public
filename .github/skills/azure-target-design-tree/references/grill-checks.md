---
description: "Challenge heuristics the target architecture grill runs after every round: vague-answer probes, cross-node consistency checks and completeness gates."
---

# Grill checks

Run these checks after every answered round, whenever a fact returns, and before
declaring the frontier empty. They decide what to push back on. They never decide
for the user.

## 1. How to challenge

1. **Facts first.** If a trigger depends on a fact that is pending or unknown, look
   the fact up (`needsFacts`) before challenging. Never ask the user for something
   evidence can answer.
2. **One challenge per issue.** Open `CH-###` in `challenges` with `nodeIds` and an
   `issue` that states:
   * the evidence (`FACT-###`, `INT-###`, `path:line`, settled decision or baseline);
   * the consequence if nothing changes;
   * every affected node, including transitive dependants from `dependants`.
3. **Ask it next round** as a numbered question with a recommended resolution,
   worded so "yes" accepts it. Cite the check ID (for example `GC-012`) so the user
   can see why it was raised.
4. **The user decides.** Mark the challenge `resolved` when the answer changes or
   the evidence is corrected. Revise nodes through history and reopen affected
   dependants. Mark it `overridden` when the user keeps the answer: record their
   words and the accepted risk in `resolution`, and carry it into
   `target-architecture.md` §12.
5. **Push back once.** Do not raise the same issue again unless new evidence
   arrives; new evidence opens a new `CH-###` that references the old one. Never
   nag, moralise or challenge taste within a baseline when there is no evidence of
   harm.
6. **Severity.** Contradictions with evidence, mandated baselines, hard constraints
   or statutory obligations must be resolved or overridden before confirmation.
   Advisory points (cost, simplicity) are raised once and can be overridden in the
   same round.
7. **No invented thresholds.** Challenges compare the user's own numbers and
   decisions. Where no number exists, ask who supplies it.

## 2. Vague-answer probes

A vague answer does not settle a node. Keep the node open and ask for a concrete,
testable choice next round. Offer the probe and a recommended concrete reading the
user can accept with "yes".

| Vague phrase | Ask for | Typical nodes |
|---|---|---|
| "modern", "modernise it" | The disposition per component, the concrete stack with pinned versions, and the problem that must disappear | `disposition`, `backend-stack`, `drivers` |
| "cloud-native" | Which property matters (managed PaaS, containers, autoscale, IaC, scale to zero) and which compute product | `compute`, `architecture-style` |
| "scalable" | Peak concurrent users and transactions, growth over the horizon, burst pattern, and an owner if unknown | `nfr-targets` |
| "highly available", "always up" | Availability SLO, permitted maintenance windows, zone or region scope | `nfr-targets`, `resilience-dr` |
| "resilient", "DR like today" | RPO and RTO per component, criticality tier, how often DR is tested | `nfr-targets`, `resilience-dr` |
| "secure", "compliant" | Data classification, the named policy or standard and its version, controls in scope | `security-classification`, `constraints` |
| "onshore", "sovereign", "Australian data" | What must stay in-country (data at rest, processing, backups, support access, identity data, logs) and which global services are acceptable | `constraints`, `network-connectivity`, `external-identity` |
| "cheap", "cost-effective" | Which cost matters (run, build or operations effort), the budget owner, and the trade-off accepted (for example, no zone redundancy) | `cost-posture`, `constraints` |
| "fast", "performant" | Response-time percentile at a stated load, and the current baseline if known | `nfr-targets`, `success-criteria` |
| "real-time" | End-to-end latency bound, and push or poll | `api-integration-style`, `integration-messaging` |
| "zero downtime" | Acceptable cutover window, any read-only period, rollback approach | `transition-cutover`, `cicd` |
| "microservices" | Which services deploy independently, which team owns each, and why a modular monolith is insufficient | `architecture-style`, `team-skills` |
| "serverless" | Which components, tolerance to cold start and execution limits, and whether scale to zero is required | `compute`, `batch-jobs` |
| "latest version", "19+", "LTS" | The pinned major and minor version, its support end date, and compatible toolchain pins | `backend-stack`, `frontend-stack` |
| "same as today" | Which observed behaviour (with evidence) must stay, and whether known defects or end-of-life parts are included | `scope`, `disposition`, `reporting` |
| "whatever the standard is", "the usual" | Which standard document, its version and owner. Look it up if accessible; otherwise ask it as a business fact | `platform-baselines`, `iac`, `cicd` |
| "best practice" | Which reference (a Well-Architected pillar, CAF, an organisation pattern) and which recommendation in it | any |
| "users log in with their accounts" | Which directory (workforce, external tenant or partner B2B) for each user group | `workforce-identity`, `external-identity` |
| "integrate with X" | Direction, protocol, contract owner, volume, schedule, and whether X is on-premises or SaaS | `integration-messaging`, `network-connectivity` |
| "keep it simple" | Which option or component they would remove | `architecture-style`, `alternatives` |
| "later", "phase 2" | Defer with a reason and owner, and confirm which dependants are blocked | any |
| "the business will decide" | The named role and the date, then record the node as `deferred` or `assumed` with that owner | any |

## 3. Cross-node consistency checks

Evaluate a check only when its nodes are resolved or recommended, or its
facts are found. Instance nodes (`<id>@<componentId>`) match the template id.

### Framing and strategy

| Check id | Nodes | Condition that triggers | Why it matters | Suggested challenge question |
|---|---|---|---|---|
| GC-001 | `compute`, `platform-baselines`, `landing-zone`, `shared-platform-reuse` | A chosen service, region, tier or tool differs from one the baseline mandates or bans | Organisation baselines override team proposals. A deviation needs an architecture review board variance and can stall delivery | "The baseline mandates X; Y needs a review board variance. Keep X, or will <owner> seek the variance?" |
| GC-002 | `architecture-style`, `compute`, `team-skills`, `disposition` | Microservices or AKS is chosen for a single workload, a small team, or without independent scaling or release drivers | It adds distributed-systems and platform burden without a stated need. Reviewers reject microservices that exist only "to modernise" | "Evidence shows one team and one workload. Choose a modular monolith on <compute> and revisit services only with a separate decision?" |
| GC-003 | `disposition`, `drivers`, `backend-stack`, `security-classification` | Rehost or Retain is chosen for a component on an end-of-life runtime, or with open security findings, and has no remediation decision while the drivers cite security or supportability | Rehosting does not remove code vulnerabilities or end-of-life risk | "Rehosting keeps <runtime> past <end date> and <n> findings. Add a remediation scope, or record the accepted risk and its owner?" |
| GC-004 | `disposition`, `integration-messaging`, `records-management` | Retire is chosen without confirming that no consumers remain, or without settling data retention and archival obligations | Retiring can break downstream consumers or destroy records | "<INT-###> still consumes this component. Confirm the replacement or archival before Retire?" |
| GC-005 | `low-code-option`, `disposition`, `users-channels` | Power Platform replaces the core stack without a separately approved disposition, or serves a public or high-volume channel without licensing and capacity facts | Neither low-code nor pro-code is proven cheaper, faster or compliant without evidence | "Keep a pro-code core with governed Power Platform adjuncts unless a separate disposition approves a Power Platform-led replacement?" |
| GC-006 | `shared-platform-reuse`, `api-integration-style`, `integration-messaging`, `reporting` | The plan builds a new APIM, Service Bus namespace, data platform or file-transfer service while an enterprise one exists, or reuses one without confirmed onboarding and ownership | Duplicate platforms and unowned dependencies | "An enterprise <service> exists. Reuse it, with onboarding confirmed by <owner>?" |
| GC-007 | `constraints`, `network-connectivity`, `external-identity`, `observability`, `specialised-workloads` | A residency or sovereignty constraint exists while the plan uses global or SaaS services (Front Door, the External ID tenant location, global CDN, SaaS maps, vendor SaaS) | A residency gap blocks approval. Ask how the constraint applies; don't assert compliance | "Your constraint says <X>. Is <global service> acceptable, or do you need a regional alternative?" |

### Application

| Check id | Nodes | Condition that triggers | Why it matters | Suggested challenge question |
|---|---|---|---|---|
| GC-008 | `backend-stack`, `frontend-stack` | A version is open-ended ("19+", "latest", "LTS") or the pins are mutually incompatible (framework and TypeScript, Node and the build toolchain) | Unpinned versions drift and break builds; reviewers reject open-ended policies | "Pin <framework> <major.minor> with TypeScript <x.y> and Node <n>?" |
| GC-009 | `backend-stack`, `team-skills`, `platform-baselines` | The target language or platform differs from team skills or the enterprise standard, with no training or hiring decision | A plan in a different language is a different target, with different risk and effort | "The team is <skill>. Keep <language>, or record the reskilling plan and owner?" |
| GC-010 | `backend-stack`, `disposition` | The chosen runtime's support ends within the programme horizon (.NET 8 and 9 end on 10 Nov 2026; STS chosen for a long-lived target), or an already-modern component stays on such a runtime | The product would reach end of support during or soon after delivery | "Target .NET 10 LTS (support to 14 Nov 2028) instead of <version>?" |
| GC-011 | `frontend-hosting`, `frontend-stack`, `authorisation`, `external-identity` | The SPA is served from a separate origin and no decision exists on CORS, token handling (MSAL in the SPA or a BFF cookie) or CSRF | Authentication and security behaviour change with the origin model | "Serve the SPA from the API origin with a BFF cookie, or settle CORS and the token pattern now?" |
| GC-012 | `frontend-stack`, `users-channels`, `nfr-targets` | A public or citizen channel has no accessibility commitment, or a commitment below WCAG 2.2 AA | Accessibility obligations for public channels, and the cost of retrofitting | "Commit to [WCAG 2.2](https://www.w3.org/TR/WCAG22/) AA for the public channel, verified by <method>?" |
| GC-013 | `frontend-stack`, `users-channels`, `disposition` | A desktop app is rebuilt for the browser without checking offline, device, peripheral or local-file needs | Users can lose capabilities the desktop provided | "Evidence shows <device/offline use>. Is browser-only acceptable, or keep a desktop client?" |

### Data

| Check id | Nodes | Condition that triggers | Why it matters | Suggested challenge question |
|---|---|---|---|---|
| GC-014 | `database-target`, `batch-jobs`, `data-access` | Azure SQL Database is chosen while evidence shows SQL Agent jobs, cross-database queries, CLR, linked servers, Service Broker or Database Mail | These features are unavailable or work differently in Azure SQL Database, so work is missing from scope | "Evidence shows <features>. Choose SQL Managed Instance, or add redesign scope for each feature?" |
| GC-015 | `database-target`, `data-migration` | An Oracle move to Azure SQL or PostgreSQL is treated as compatible without a per-object mapping of packages, triggers, sequences, Oracle Text, DB links and schedulers | A plausible end state is not demonstrated compatibility; Oracle Text is not SQL full-text search | "Record the target as provisional until each package and trigger is mapped and search behaviour is proven by tests?" |
| GC-016 | `database-target` | Cosmos DB is chosen for a relational schema without a data-model reason or a baseline mandate | It forces redesign of joins and transactions with no benefit shown | "Keep a relational target unless <access pattern> justifies a document model?" |
| GC-017 | `data-migration`, `transition-cutover` | Coexistence is planned without a single write owner per entity, or with two-way sync and no conflict rules | Divergent data and failed rollback | "During coexistence, which system owns writes for <entity>?" |
| GC-018 | `records-management`, `file-storage` | Blob Storage, with or without immutability, is treated as the records-management system | Blob Storage is not an approved records system; disposal authority and classification are missing | "Integrate with <approved EDRMS> or Purview, and keep Blob as storage only?" |
| GC-019 | `reporting`, `users-channels` | A report is replaced without accepted golden-output samples, or SSRS shared data sources, subscriptions or exports are unmapped | Output fidelity is a gate of its own; letters and statutory reports can fail silently | "Gate each report family on sample sign-off by <owner>?" |
| GC-020 | `batch-jobs`, `compute`, `cicd` | Scheduled jobs run on multi-instance compute, deployment slots or revisions without a singleton or lease, idempotency and an outbox | Jobs run twice, side effects duplicate and drains corrupt | "Make <job> a singleton with a lease and idempotent handlers, and disable it in non-production slots?" |
| GC-021 | `batch-jobs`, `compute`, `nfr-targets` | Scale to zero or consumption hosting is chosen for always-on, long-running, websocket, single-reader-drain or in-memory-state workloads | Cold starts, time-outs and lost state | "Set a minimum of one replica (or a dedicated plan) for <workload>?" |
| GC-022 | `batch-jobs`, `specialised-workloads`, `compute` | A preview service or feature (for example Fabric Invoke SSIS) is chosen for production without the user accepting preview risk | Previews can change or lack support commitments | "Use <GA option> for production, or record acceptance of the preview risk and its owner?" |
| GC-023 | `file-storage`, `security-classification` | External or public users can upload files with no malware-scanning or quarantine decision | Malicious content spreads to staff and downstream systems | "Enable Defender for Storage on-upload scanning with quarantine before release?" |

### Platform

| Check id | Nodes | Condition that triggers | Why it matters | Suggested challenge question |
|---|---|---|---|---|
| GC-024 | `external-identity`, `workforce-identity`, `users-channels` | `users-channels` lists public or partner users but only workforce identity is decided, or every public user becomes a B2B guest | It mixes citizens into the workforce directory; reviewers rejected this | "Use Entra External ID for public users and B2B only for partner organisations?" |
| GC-025 | `external-identity` | Azure AD B2C is proposed for a new tenant | B2C is closed to new customers (end of sale 1 May 2025) | "Use Entra External ID in an external tenant instead of B2C?" |
| GC-026 | `authorisation`, `workforce-identity`, `external-identity` | Authorisation equals sign-in, legacy role or membership tables are unmapped, or no resource-level rules exist | Signing in is not permission, so data can be exposed across records | "Map <legacy roles> to app roles and keep record-level rules in the app?" |
| GC-027 | `network-connectivity`, `landing-zone` | Private endpoints are chosen without a Private DNS or hybrid DNS resolution decision | Names fail to resolve and connections fail from on-premises | "Use the platform's Private DNS zones and resolver for these endpoints?" |
| GC-028 | `network-connectivity`, `integration-messaging`, `constraints` | An on-premises dependency (`FACT`/`INT`) exists with no hybrid connectivity decision, or the ExpressRoute lead time (weeks to months) exceeds the deadline | Integrations fail at go-live or the deadline slips | "Reuse the existing <VPN/ExpressRoute>, or start <option> now for <deadline>?" |
| GC-029 | `secrets-keys`, `security-classification` | Evidence shows hard-coded keys, configuration secrets or secret-scanning alerts, but no Key Vault, managed identity and rotation decision | Leaked secrets stay valid and stay in history | "Move every secret to Key Vault with managed identity and rotate the exposed ones before go-live?" |
| GC-030 | `integration-messaging`, `api-integration-style` | A partner-facing SOAP, HL7 or SFTP contract changes without a partner agreement or a retention decision | It breaks external parties and triggers partner change control | "Keep <contract> unchanged at cutover and change it later by agreement?" |
| GC-031 | `notifications`, `platform-baselines` | Azure Communication Services Email is chosen while the baseline mandates an SMTP relay, or sender-domain ownership and DMARC are unknown | Mail is rejected, or the baseline is breached | "Use the organisation's relay, or confirm the domain and DMARC owner for ACS?" |

### Operations

| Check id | Nodes | Condition that triggers | Why it matters | Suggested challenge question |
|---|---|---|---|---|
| GC-032 | `iac`, `cicd`, `platform-baselines`, `team-skills` | The IaC or CI/CD tool contradicts the baseline or team skills | Operability, ownership and the module ecosystem | "The baseline uses <tool>. Align with it, or record the variance?" |
| GC-033 | `observability`, `records-management`, `security-classification` | Statutory or evidential audit relies on diagnostic telemetry | Telemetry is sampled and has limited retention, so it is not a business record | "Keep the audit trail in <append-only store/enterprise audit>, separate from Application Insights?" |
| GC-034 | `resilience-dr`, `nfr-targets` | The stated RPO or RTO is stricter than the DR pattern can meet (near-zero RPO with backup and restore only; an RTO of hours that relies on a manual rebuild) | The objective cannot be met as designed | "Your RPO <x> needs <replication pattern>. Upgrade the pattern, or relax the RPO?" |
| GC-035 | `resilience-dr`, `constraints` | The primary or DR region lacks availability zones (Australia Southeast, Australia Central) while zone redundancy is assumed there, or an unpaired region (New Zealand North) assumes a pair | DR runs at lower resilience than assumed | "DR in <region> is single-zone. Accept that, or choose another DR pattern?" |
| GC-036 | `resilience-dr`, `compute`, `database-target` | Zone redundancy is requested but the chosen SKU, tier or region doesn't support it | The availability claim is false | "Move <service> to a zone-capable tier, or record the gap?" |
| GC-037 | `cost-posture`, `resilience-dr`, `compute`, `database-target` | The cost posture is "minimal" while the choices include zone-redundant multi-region DR, ASE, MI or premium tiers | The posture and the design contradict each other | "Keep <premium choices> and change the posture, or reduce them to match it?" |
| GC-038 | `transition-cutover`, `data-migration` | Big-bang cutover with rollback defined only as routing traffic back | Data written after cutover is lost or diverges; routing traffic back is not rollback | "Define rollback as data reconciliation of writes after cutover, owned by <owner>?" |
| GC-039 | `environments`, `security-classification`, `data-migration` | Production data is copied into non-production environments without a classification decision | Privacy and classification breach | "Use masked or synthetic data in non-production unless <owner> approves?" |

### Programme

| Check id | Nodes | Condition that triggers | Why it matters | Suggested challenge question |
|---|---|---|---|---|
| GC-040 | `success-criteria`, `nfr-targets` | A numeric threshold or baseline did not come from the user or from evidence | Invented numbers become false commitments | "Who supplies the target for <criterion>? I'll leave the baseline null until then." |
| GC-041 | `alternatives`, `disposition` | The alternatives omit do-minimum, like-for-like or pragmatic options, give no `componentIds`, or the ideal option is the only one | The options assessment cannot compare targets | "Add <missing option> so the Architect can compare against the ideal?" |
| GC-042 | `rubric`, `alternatives` | Rubric points are converted to time or cost, or a team rubric is assumed without approval | The rubric measures relative complexity, not effort or delivery dates | "Keep the provisional Fibonacci anchors as relative complexity only, pending your approval?" |

## 4. Completeness checks before declaring the frontier empty

Do not set `awaiting-confirmation` until every item holds, or until the gap is
recorded as an `assumed` or `deferred` node with a reason and owner.

1. **Dispositions.** Every in-scope component has a resolved
   `disposition@<componentId>`, and every component in the evidence is either in
   scope or explicitly excluded.
2. **Integrations.** Every legacy integration (`INT-###` when a registry exists,
   otherwise `FACT-###`) maps to a resolved node decision or an explicit retirement
   with confirmation from its consumers.
3. **Bill of materials.** Every Azure service in `services` traces to a settled or
   assumed node's `azureServices`. Neither the Markdown nor the brief names a
   service that is absent from state, and the reverse holds too. When narrative and
   state disagree, state wins: regenerate the Markdown.
4. **Owners.** Every `assumed` or `deferred` node has a reason and an owner and
   appears in unknowns. Every `not-applicable` node has an evidence-based reason.
5. **Numbers.** Every business-fact number has user provenance or is an assumed
   unknown with an owner. No number comes from the agent.
6. **Versions.** Every runtime and framework is pinned and has a support end date
   from the [runtime facts](./azure-service-catalogue.md#runtime-and-version-facts).
7. **Evidence quality.** The facts relied on come from tools whose coverage was
   checked: no empty or wrong roots and no missing end-of-life facts. Pending facts
   are none; facts that were `not-found` are in unknowns.
8. **Challenges.** None is open. Overridden challenges carry the user's words and
   the accepted risk.
9. **Brief fields.** These are derivable:
   * at least one `targetAlternatives` entry whose `componentIds` cover the in-scope
     components;
   * an `idealTargetId`;
   * at least one priority;
   * constraints;
   * a rubric: the team's own, or the provisional default with its approval state.
10. **Hygiene.** Outputs contain no secrets, personal data or sensitive share
    paths.

> Brought to you by LegacyAppMod/Shared
