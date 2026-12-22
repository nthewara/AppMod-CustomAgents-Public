# Azure target design tree: node reference

Per-node guidance for the canonical tree in
[`../assets/design-tree.json`](../assets/design-tree.json). The JSON is
authoritative for ids, layers, dependencies, applicability, kind and brief field;
this file adds what the tree cannot hold: evidence triggers, facts to look up,
question templates, options with trade-offs, recommendation heuristics, grill
probes and what each node unlocks. The
[`target-architecture-grilling`](../../target-architecture-grilling/SKILL.md)
process skill walks the tree; this file supplies the content of every question.

Use it with the [Azure service catalogue](./azure-service-catalogue.md) (precise
service names and official decision guides), the [grill checks](./grill-checks.md)
(contradictions, anti-patterns, vague answers) and the
[target architecture template](../assets/target-architecture.template.md).

## Layer order

Questions are asked in this layer order, then tree order. A node is ready when
every `dependsOn` node is settled, assumed or not-applicable.

| Layer | Settles | Nodes |
|---|---|---|
| framing | What is in scope and what binds every later answer | `scope`, `platform-baselines`, `drivers`, `constraints`, `users-channels`, `team-skills` |
| strategy | What happens to each component and where it lands | `disposition`, `low-code-option`, `shared-platform-reuse`, `landing-zone`, `nfr-targets`, `security-classification` |
| application | How changed code is shaped | `architecture-style`, `backend-stack`, `frontend-stack`, `api-integration-style`, `data-access` |
| data | Where data, files, records, reports and jobs go | `database-target`, `data-migration`, `file-storage`, `records-management`, `reporting`, `batch-jobs` |
| platform | Azure hosting, identity, integration and network | `compute`, `frontend-hosting`, `workforce-identity`, `external-identity`, `authorisation`, `integration-messaging`, `network-connectivity`, `secrets-keys`, `notifications`, `specialised-workloads` |
| operations | How it is built, run, recovered and moved | `environments`, `iac`, `cicd`, `observability`, `resilience-dr`, `cost-posture`, `transition-cutover` |
| programme | What the options assessment compares | `alternatives`, `success-criteria`, `rubric` |

## Dependency overview

Simplified: the diagram shows the main decision spine only. Every edge drawn
exists in the JSON, but not every JSON edge is drawn; each node section below
lists its full **Unlocks**. In particular, `alternatives` also depends on every
leaf node of the earlier layers (the closing fan-in), and those edges are not drawn.

```mermaid
flowchart TB
  subgraph framing
    scope["scope"]
    platform_baselines["platform-baselines"]
    drivers["drivers"]
    constraints["constraints"]
    users_channels["users-channels"]
    team_skills["team-skills"]
  end
  subgraph strategy
    disposition["disposition (per component)"]
    low_code_option["low-code-option"]
    shared_platform_reuse["shared-platform-reuse"]
    landing_zone["landing-zone"]
    nfr_targets["nfr-targets"]
    security_classification["security-classification"]
  end
  subgraph application
    architecture_style["architecture-style"]
    backend_stack["backend-stack"]
    frontend_stack["frontend-stack"]
    api_integration_style["api-integration-style"]
    data_access["data-access"]
  end
  subgraph data
    database_target["database-target"]
    data_migration["data-migration"]
    file_storage["file-storage"]
    records_management["records-management"]
    reporting["reporting"]
    batch_jobs["batch-jobs"]
  end
  subgraph platform
    compute["compute"]
    frontend_hosting["frontend-hosting"]
    workforce_identity["workforce-identity"]
    external_identity["external-identity"]
    authorisation["authorisation"]
    integration_messaging["integration-messaging"]
    network_connectivity["network-connectivity"]
    secrets_keys["secrets-keys"]
    notifications["notifications"]
    specialised_workloads["specialised-workloads"]
  end
  subgraph operations
    environments["environments"]
    iac["iac"]
    cicd["cicd"]
    observability["observability"]
    resilience_dr["resilience-dr"]
    cost_posture["cost-posture"]
    transition_cutover["transition-cutover"]
  end
  subgraph programme
    alternatives["alternatives"]
    success_criteria["success-criteria"]
    rubric["rubric"]
  end
  scope --> disposition
  platform_baselines --> disposition
  drivers --> disposition
  constraints --> disposition
  platform_baselines --> landing_zone
  users_channels --> nfr_targets
  users_channels --> security_classification
  disposition --> architecture_style
  nfr_targets --> architecture_style
  architecture_style --> backend_stack
  architecture_style --> frontend_stack
  architecture_style --> api_integration_style
  disposition --> database_target
  backend_stack --> data_access
  database_target --> data_access
  database_target --> data_migration
  database_target --> reporting
  database_target --> batch_jobs
  security_classification --> file_storage
  file_storage --> records_management
  backend_stack --> compute
  landing_zone --> compute
  compute --> frontend_hosting
  users_channels --> workforce_identity
  workforce_identity --> authorisation
  external_identity --> authorisation
  api_integration_style --> integration_messaging
  integration_messaging --> network_connectivity
  compute --> network_connectivity
  iac --> cicd
  compute --> resilience_dr
  resilience_dr --> cost_posture
  data_migration --> transition_cutover
  compute --> alternatives
  database_target --> alternatives
  alternatives --> success_criteria
  alternatives --> rubric
```

## Pruning and per-component expansion

* **Applicability.** Evaluate each node's `appliesWhen` against facts, not
  impressions. Search for the evidence triggers listed under **Ask when / prune
  when** across every in-scope source root. Prune to `not-applicable` only with an
  evidence-based reason naming what was searched, for example "no `*.rdl`,
  `*.rdlc`, `*.jrxml` or report-library references in any manifest". If evidence
  coverage is incomplete (missing repositories, report servers, database jobs not
  exported), keep the node open and ask. List pruned nodes in round 1 so the user
  can veto them. Re-evaluate `appliesWhen` whenever a decision changes it (for
  example `architecture-style` once every disposition is settled).
* **Not-applicable never blocks.** A pruned prerequisite counts as resolved, so a
  pruned branch never stalls its dependants.
* **Per-component expansion.** `disposition` is the only per-component template.
  It becomes `disposition@<componentId>` for every in-scope component, using the
  reconciled evidence package's component IDs verbatim so brief `componentIds`
  stay valid. Shared nodes that depend on `disposition` depend on every instance.
* **Per-component answers on shared nodes.** `compute`, `database-target`,
  `batch-jobs`, `integration-messaging` and `specialised-workloads` are single
  nodes whose answer may be a table per component or per item (database, job,
  integration). Write "not applicable to `<component>` (Retire)" rather than
  forcing one answer on every component.
* **Business facts.** `kind: business-fact` nodes hold knowledge only the user's
  organisation has. Recommend an **assumption to validate**, labelled as such, plus
  who should supply the fact. Never recommend a number (RPO, RTO, SLO, user counts,
  budgets, thresholds). "Don't know" becomes `assumed` with an owner and an unknown.

## Recommendation precedence

Apply in order; a higher rule overrides a lower one, and a recommendation that
departs from a higher rule needs an explicit challenge:

1. **Organisation platform baselines** (`platform-baselines`): mandated or banned
   services, hosting standards, review board decisions. Deviation requires the
   organisation's variance process, never a silent default.
2. **Settled upstream decisions** in this run.
3. **Evidence** from source and the reconciled evidence package (`FACT-###`).
4. **Defaults** in this file: Azure-first, PaaS-first, smallest sufficient
   service; modular monolith; .NET 10 LTS where the team is .NET; pinned versions.

## Mapping settled nodes to the brief

Only settled and assumed nodes feed the brief. `sources`, `inputPackage` and
`applicationId` come from the reconciled evidence package only, never from the
grill; without a package, no brief is emitted. Brief `id` is new, `status` is
`draft` and `confirmation` is `null` until the user explicitly confirms.

| `briefField` | Nodes | How to write it |
|---|---|---|
| `constraints` | `platform-baselines`, `constraints`, `users-channels`, `team-skills`, `shared-platform-reuse`, `landing-zone`, `nfr-targets`, `security-classification`, `records-management`, `resilience-dr`, `cost-posture`, `success-criteria` | One self-contained string per binding statement: `<node-id>: <decision or fact> (source: <user, round N or FACT-###>)`. Thresholds only as the user stated them. Success criteria as `success-criteria: <metric>; baseline <value or null>; target <user-supplied or unset>; verification <method>` (proposed outcomes, never results). Omit not-applicable nodes. |
| `priorities` | `drivers` | The user's ranked drivers, in the user's order (at least one). No invented weights. |
| `targetAlternatives` | `disposition@*`, `alternatives`, and every node with `briefField: null` | One object per alternative settled in `alternatives`: `{id, name, description, componentIds}`. The brief is the only persistent contract the options assessment consumes, so the **ideal** alternative's `description` carries every settled or assumed target decision as compact `<node-id>: <decision>` clauses: each component's disposition, architecture style, pinned stacks, data access, data target and migration, files, records, reporting, jobs, hosting, identity and authorisation, integration, networking, secrets, notifications, environments, IaC, CI/CD, observability, resilience and cutover. It also lists the Azure services from `services`. Other alternatives state each component's disposition and where they differ from the ideal. Mark assumed and deferred items as such. `componentIds` are evidence-package component IDs (at least one). Dispositions never become a separate brief field. |
| `idealTargetId` | `alternatives` | The `id` of the alternative the user named as ideal; must exist in `targetAlternatives`. |
| `rubric` | `rubric` | Default: the contracts [brief template](../../assessment-artifact-contracts/assets/assessment-brief.template.json) rubric verbatim (`id: provisional-fibonacci`, `basis: provisional`, anchors 1, 2, 3, 5, 8, 13, limitations). A team-calibrated rubric uses `basis: team` with unique anchors. Either needs explicit approval. |
| `unknowns` | derived | Every `assumed` node (`<node-id> assumed: <assumption>; owner <owner>`), every `deferred` node (`<node-id> deferred: <reason>; owner <owner>`) and every `not-found` fact (`FACT-###: <statement>`). |
| `null` | all other nodes | No field of their own. Their decisions are written into the ideal alternative's `targetAlternatives[].description` (see above), the target architecture document and the Azure bill of materials. |

## Node sections

Each section uses the same headings. Question templates use `<…>` placeholders and
are worded so "yes" accepts the recommendation. Grill probes extend the
cross-node [grill checks](./grill-checks.md).

### `scope` — Modernisation scope and components

**Ask when / prune when:** Always; never pruned. Ask in round 1.

**Facts to find first:** Source roots and repositories; build and project files
(`*.sln`, `*.csproj`, `*.vbproj`, `*.vbp`, `pom.xml`, `build.gradle`,
`package.json`, `*.cfm` trees); deployable units (web apps, services, jobs,
databases, desktop clients, SharePoint `*.wsp` packages, report projects);
evidence-package component IDs; databases, shares or queues used by other
applications; generated and vendor trees to exclude; assets outside source control
(report servers, SQL Agent jobs, scheduled tasks, installers).

**Question:** "Is the scope `<components by evidence ID>`, excluding `<exclusions>`, correct?"

**Options:**
- Whole application, every deployable component: complete picture; more decisions.
- Subset (for example web and database now, desktop client later): faster; every
  excluded component needs an owner and a later disposition.
- Application plus shared assets (shared database, shared services): required when
  other systems write the same data; widens stakeholders.

**Recommendation heuristic:** Recommend every deployable unit found in evidence,
named by evidence-package component IDs. Mark shared databases or services as in
scope for decisions but owned elsewhere. If evidence coverage is partial (scanners
covered empty roots, repositories missing), recommend the user's stated scope and
record the coverage gap as an unknown.

**Grill probes:**
- Does any other system read or write this database, share or queue? Who owns those writes?
- What runs outside source control: report server items, database jobs, scheduled tasks?
- Is each excluded component retired, retained or owned by another team? Name the owner.

**Unlocks:** `disposition` (one instance per component), `low-code-option`.

### `platform-baselines` — Organisation platform baselines

**Ask when / prune when:** Always; ask in round 1, before proposing any Azure
service. Never pruned: "no baseline" is itself an answer.

**Facts to find first:** Existing IaC and pipeline references to landing-zone
modules, hub networks, App Service Environment, API Management, ESB or Service Bus
namespaces (`*.bicep`, `*.tf`, `azure.yaml`, `*.parameters.json`,
`azure-pipelines.yml`); enterprise architecture documents supplied as inputs; the
draft brief's target hypothesis. Never search the web for an organisation's
internal policy.

**Question:** "Is it right that `<recommended assumption: hosting standard, mandated
and banned services, existing shared platforms>` bind this target, and that any
deviation needs `<review board>` variance?"

**Options (record every one that applies):**
- Mandated hosting, for example App Service only inside an internal App Service
  Environment v3, or Azure Container Apps only: removes compute choices.
- Banned or unapproved services, regions or patterns (for example AKS, public endpoints).
- Existing shared platforms: platform landing zone, API Management, ESB or
  integration platform, data platform, managed file transfer, SIEM, mail relay.
- Enterprise architecture standards and a review board with a variance process.
- No baseline (new tenant or subscription): Cloud Adoption Framework defaults apply.

**Recommendation heuristic:** Business fact; never guess policy. Recommend, as an
assumption to validate, only what evidence shows (for example "ASE and APIM
references in existing IaC suggest an App Service Environment and shared APIM are
standard"); otherwise "assumption to validate: a platform landing zone and review
board exist; no hosting mandate is known". Each baseline becomes a `constraints`
string with its source. In practice, baselines have overridden team proposals in
both directions (App Service in ASE only; Container Apps only).

**Grill probes:**
- Is this a written standard or a team preference? Who grants variances, and how long does it take?
- Does the mandate cover jobs, containers and desktop workloads, or only web apps?
- Which version of the approved-services list is current, and who owns it?

**Unlocks:** `disposition`, `low-code-option`, `shared-platform-reuse`,
`landing-zone`, `backend-stack`, `database-target`, `workforce-identity`,
`notifications`, `environments`, `iac`, `cicd`.

### `drivers` — Modernisation drivers and priorities

**Ask when / prune when:** Always; never pruned.

**Facts to find first:** End-of-support status of every runtime and product in
evidence (.NET Framework, .NET, Java, application servers, SQL Server, Oracle,
Windows Server, SharePoint, VB6 runtime, ColdFusion, AngularJS); security finding
counts by severity from the evidence package; hosting-contract or datacentre-exit
hints; the draft brief's priorities.

**Question:** "Are the drivers, ranked `<1. …, 2. …, 3. …>`, right for this modernisation?"

**Options:** Remove end-of-support and security risk; meet a datacentre exit or
hosting contract date; reduce run cost; improve delivery speed and maintainability;
improve user experience, accessibility or digital channels; meet a compliance
obligation; consolidate onto enterprise platforms; reduce dependence on scarce
legacy skills.

**Recommendation heuristic:** Recommend a ranking derived from evidence (for example
an end-of-support runtime with many high-severity findings ranks risk removal
first). The user's ranking becomes brief `priorities` verbatim; never weight it.

**Grill probes:**
- "All of them" is not a ranking: which driver wins when cost and speed conflict?
- Is the date real (contract end, end of support) or aspirational?
- Which driver, if dropped, would make Retain or Retire acceptable?

**Unlocks:** `disposition`, `nfr-targets`, `success-criteria`.

### `constraints` — Delivery and policy constraints

**Ask when / prune when:** Always; never pruned.

**Facts to find first:** Region names in configuration or IaC; vendor licence
dependencies (Oracle, Esri, capture or reporting products); end-of-support dates
that force a deadline; the draft brief's constraints.

**Question:** "Are these constraints right: deadline `<…>`, budget posture `<…>`,
residency `<…>`, policies `<named documents>`?"

**Options:**
- Deadline: fixed (contract, end of support) or flexible.
- Budget posture: project funding versus a run-cost ceiling (the user states any figure).
- Data residency or sovereignty: in-country regions only, sovereign landing zone,
  restrictions on support access.
- Licensing: bring-your-own licence, Azure Hybrid Benefit eligibility, vendor
  certification of the target platform.
- Procurement, change freezes and named organisation policies.

**Recommendation heuristic:** Business fact. Recommend assumptions only from
evidence (for example "assumption to validate: data stays in `<country>` regions"
when every endpoint and region is in-country). Never infer government policy; ask
for the document name and version. Never propose a budget or date.

**Grill probes:**
- Does residency cover backups, logs, telemetry, DR copies and support access?
- What happens if the deadline is missed? Who owns the deadline?
- Which policies are written down, and who interprets them?

**Unlocks:** `disposition`, `landing-zone`, `security-classification`,
`resilience-dr`, `cost-posture`.

### `users-channels` — Users, channels and access patterns

**Ask when / prune when:** Always; never pruned.

**Facts to find first:** `Web.config` `<authentication mode>`, `[Authorize]`
attributes, login and self-registration pages, public URLs and IIS bindings,
desktop or mobile clients, browser shims (IE mode, ActiveX), internal-only
hostnames, accessibility statements, usage reports supplied as inputs.

**Question:** "Are the user groups `<workforce, public, partner organisations>`,
channels `<browser, desktop, mobile, API>` and access networks `<internal,
internet>` right, with `<owner>` supplying user counts and peak concurrency?"

**Options:** Workforce on the internal network; workforce remote or on the internet;
public or citizen self-service; partner-organisation staff; machine clients
(APIs, file exchanges); desktop client users; mobile users.

**Recommendation heuristic:** Business fact. Recommend groups and channels from
evidence. For volumes recommend only "assumption to validate: `<owner>` supplies
user counts and peak concurrency", never a number.

**Grill probes:**
- Do public users need accounts, or is read access anonymous?
- Do partner organisations sign in with their own organisational identity?
- Are any users on networks that cannot reach Azure public endpoints?

**Unlocks:** `low-code-option`, `nfr-targets`, `security-classification`,
`frontend-stack`, `reporting`, `workforce-identity`, `external-identity`.

### `team-skills` — Team skills and operating ownership

**Ask when / prune when:** Always; never pruned.

**Facts to find first:** Languages and frameworks in source; existing pipelines and
IaC (`azure-pipelines.yml`, `.github/workflows/*.yml`, `*.bicep`, `*.tf`);
runbooks or support documents supplied as inputs.

**Question:** "Is it right that the delivery team works in `<languages, frameworks,
Azure tooling>` and `<owner>` operates the system after go-live?"

**Options:** .NET and C#; Java and Spring; TypeScript with React or Angular;
Power Platform makers; a platform team able to run Kubernetes or not; vendor or
partner delivery with handover; in-house operations or a managed service.

**Recommendation heuristic:** Business fact. Recommend an assumption from the
source languages and existing pipelines, clearly labelled. A language change is a
reskilling decision, not "the same target with another language substituted".

**Grill probes:**
- Who is on call after go-live, and do they know the chosen stack?
- Is there a platform team that already runs Kubernetes? If not, AKS is out of scope.
- If a vendor builds it, who maintains it after handover?

**Unlocks:** `low-code-option`, `architecture-style`, `backend-stack`,
`frontend-stack`, `iac`.

### `disposition` — Component disposition

**Ask when / prune when:** Always; instantiated once per component as
`disposition@<componentId>`. Settle every disposition before any stack question.

**Facts to find first:** Per component: runtime, framework and support status
(`*.csproj` `TargetFramework`/`TargetFrameworkVersion`, `packages.config`,
`pom.xml`, `web.xml`, WebLogic `config.xml`, `*.vbp`, SharePoint `*.wsp` and
`Feature.xml`, `*.cfm`, `angular.json`); coupling to other components; security
findings; vendor product status; whether it is already modern (for example a
supported .NET version already on App Service).

**Question:** "Is `<recommended disposition>` right for `<component>`, because `<evidence>`?"

**Options** (Microsoft's
[6 Rs](https://learn.microsoft.com/azure/app-modernization-guidance/plan/the-6-rs-of-application-modernization)
plus the programme's seventh category, Re-architect):
- **Rehost:** hosting change without code change (Azure Virtual Machines, Azure
  Virtual Desktop). Fastest; keeps end-of-support runtimes and code vulnerabilities.
- **Replatform:** minimal code or platform change (for example .NET Framework 4.8 on
  App Service for Windows, SQL Server to Azure SQL Managed Instance). Keeps code debt.
- **Refactor:** change existing code without major external-behaviour change (for
  example .NET Framework to .NET 10).
- **Re-architect:** fundamentally change component boundaries, interactions or
  patterns while evolving the existing application.
- **Rebuild:** reimplement (for example Web Forms, CFML or VB6 to a new web app).
  Highest parity risk; needs a feature inventory to prove nothing is lost.
- **Retire:** decommission; needs business evidence the capability is unused or replaced.
- **Retain:** deliberately keep as is for now (on-premises or current host), with an
  owner and review point.

**Recommendation heuristic:** Baselines first (a ban on VMs turns Rehost into a
variance). Defaults: a framework with no supported in-place path (Web Forms, WCF
server, VB6, CFML, JSF on an end-of-support application server, SharePoint
full-trust farm solutions) → Rebuild or Re-architect; supported but dated .NET or
Java → Refactor; already modern and supported → Retain or Refactor; vendor product
→ Rehost or Replatform, or replacement recorded as a sourcing decision (not an
eighth category). Mixed dispositions across components are normal.

**Grill probes:**
- Retire: what evidence shows nobody uses it?
- Rehost: is it accepted that the runtime stays unsupported and findings remain?
- Rebuild: is there a parity baseline of features, rules and integrations?
- Is a product replacement being described as Rebuild?

**Unlocks:** `architecture-style`, `database-target`, `file-storage`,
`specialised-workloads`, `transition-cutover`, `alternatives`.

### `low-code-option` — Low-code option

**Ask when / prune when:** Ask when evidence shows forms- or workflow-heavy
screens, approvals, simple line-of-business CRUD, InfoPath, SharePoint lists or
Access databases. Prune when the UI is complex, algorithmic or high-volume public,
citing the evidence.

**Facts to find first:** Screen and workflow counts and complexity; data volumes and
relational complexity; any existing Power Platform environments or Centre of
Excellence (from `platform-baselines`); public versus workforce users.

**Question:** "Should the target keep a pro-code core with governed Power Platform
adjuncts for `<back-office forms or approvals>`, without a Power Platform-led
replacement unless that is separately approved?"

**Options:**
- Pro-code core only: one stack, full control.
- Pro-code core with governed adjuncts (Power Apps for back-office screens, Power
  Automate approvals, Power BI): quick wins; needs Managed Environments and data
  loss prevention policies.
- Power Platform-led replacement (Power Apps, Dataverse, Power Automate, Power Pages
  for external users): can be fast for simple workforce apps; licensing, Dataverse
  limits, ALM maturity and lock-in need evidence. Requires its own disposition and
  alternative.

**Recommendation heuristic:** Default pro-code core with optional governed adjuncts.
Power Platform must not replace the core stack without a separately approved
disposition, and neither option is proven cheaper, faster, more secure or compliant
without evidence. Recommend assessing a Power Platform-led alternative when the app
is mostly forms and approvals, low volume, workforce-only and the organisation runs
an established Power Platform governance function.

**Grill probes:**
- Who governs environments, connectors and data loss prevention policies?
- Do external users need access, and has that licensing been checked by the owner?
- Does the data volume and relational complexity fit Dataverse?

**Unlocks:** `alternatives` (closing fan-in). A Power Platform-led choice becomes an entry in
`alternatives`.

### `shared-platform-reuse` — Shared platform reuse

**Ask when / prune when:** Ask when `platform-baselines` names enterprise platform
services (API Management, ESB, data platform, file platform, shared services).
Prune when it records none.

**Facts to find first:** References to enterprise endpoints in configuration (API
gateway hosts, ESB or audit services, shared file platforms, enterprise logging,
data platform connections, notification services); the capabilities each
component needs (integration, files, audit, reporting, identity).

**Question:** "Is this Reuse/Extend/Build mapping right: `<capability → Reuse
platform X | Extend platform Y | Build in workload>`?"

**Options:**
- **Reuse:** consume the platform service as is. Fastest; depends on its roadmap,
  SLA and support model.
- **Extend:** add a feature or configuration to the platform. Needs committed
  platform-team capacity.
- **Build:** workload-owned service. Full control; duplicates the platform and
  usually needs a variance.

**Recommendation heuristic:** Reuse wherever the baseline mandates it or the
platform meets the need; Build only with a stated gap. Each row becomes a
`constraints` string.

**Grill probes:**
- Does the platform's availability and recovery commitment meet this application's needs?
- Who funds and supports the Extend work, and is it scheduled?
- Is Build justified by a gap, or by unfamiliarity with the platform?

**Unlocks:** `api-integration-style`, `integration-messaging`.

### `landing-zone` — Azure landing zone and region

**Ask when / prune when:** Always; never pruned.

**Facts to find first:** Subscriptions, management groups, hub networks and region
names in existing IaC or configuration; availability-zone support and pairing for
candidate regions from the official
[regions list](https://learn.microsoft.com/azure/reliability/regions-list) and
[region pairs](https://learn.microsoft.com/azure/reliability/regions-paired).

**Question:** "Should the workload land in `<an application landing zone under the
organisation's platform landing zone>`, primary region `<region with availability
zones inside the residency boundary>`?"

**Options:**
- Application landing zone (spoke subscription) under the existing
  [platform landing zone](https://learn.microsoft.com/azure/cloud-adoption-framework/ready/landing-zone/):
  inherits policy, networking and identity.
- Existing shared subscription: faster; weaker isolation and cost attribution.
- Standalone subscription without a platform landing zone: pilots only; remediation needed.
- Sovereign landing zone variant: where sovereignty requirements demand it.
- Regions (as at 2026-10-27, verify): `australiaeast` has 3 availability zones and
  pairs with `australiasoutheast`, which has none; `australiacentral` has none and
  pairs with Australia Central 2 (restricted access).

**Recommendation heuristic:** Default an application landing zone in the
organisation's platform landing zone, primary region with availability zones inside
the residency boundary. Record a candidate secondary region, but let
`resilience-dr` decide whether it is used; flag that a paired region may lack
availability zones.

**Grill probes:**
- Who provisions subscriptions, and what is the lead time?
- Are all required services and tiers available in the chosen region?
- Does residency also bind the secondary region, backups and logs?

**Unlocks:** `compute`, `network-connectivity`, `secrets-keys`, `environments`, `iac`.

### `nfr-targets` — Non-functional targets

**Ask when / prune when:** Always; never pruned.

**Facts to find first:** Business impact assessments or SLAs supplied as inputs
(flag their date; historical figures are often stale); current redundancy (single
server, clustered); load evidence from supplied logs; accessibility statements;
timeouts in configuration.

**Question:** "Will `<owner>` supply availability, RPO, RTO, peak load and growth
targets, and is WCAG 2.2 AA the accessibility target?"

**Options:** For each target: a user-supplied value; `assumed` with an owner (stays
an unknown); `deferred` to a business impact assessment. Accessibility: WCAG 2.2 AA
or the organisation's own standard.

**Recommendation heuristic:** Business fact. Never recommend availability, RPO,
RTO, load or growth numbers. Recommend "assumption to validate: `<owner>` supplies
each value; until then they are unknowns". Recommend WCAG 2.2 AA as an assumption
to validate when a user interface changes; an organisation standard overrides it.

**Grill probes:**
- Is that figure measured, taken from an old assessment, or aspirational?
- Does the availability target match the support hours and on-call model?
- Does the RPO hold for every dependency (files, queues, partner systems), not only the database?

**Unlocks:** `architecture-style`, `database-target`, `data-migration`, `compute`,
`resilience-dr`, `success-criteria`.

### `security-classification` — Security classification and obligations

**Ask when / prune when:** Always; never pruned.

**Facts to find first:** Personal, health, payment or evidential data indicated by
schema and entity names (cite tables and fields; never copy values); encryption in
use; hard-coded secrets and security findings (locations only); audit tables;
legal-hold or chain-of-custody features.

**Question:** "Is `<highest classification indicated by evidence>` with obligations
`<named by user>` right, with `<owner>` confirming against the organisation's
classification policy?"

**Options:** The organisation's classification levels; obligations such as privacy
law, health-records law, PCI DSS for card data, evidential chain of custody,
records-retention law and named government security frameworks (the user names
them and their versions).

**Recommendation heuristic:** Business fact; never guess a policy or certify
compliance. Recommend the classification evidence suggests as an assumption to
validate, with an owner. If card data appears, recommend keeping it out of scope
through a provider-hosted payment page.

**Grill probes:**
- Which document defines the classification, and which version applies?
- Does the classification also apply to logs, backups and non-production copies?
- Is production data copied into test environments today?

**Unlocks:** `file-storage`, `records-management`, `external-identity`,
`network-connectivity`, `secrets-keys`, `observability`.

### `architecture-style` — Architecture style

**Ask when / prune when:** Ask when any component is Refactor, Re-architect,
Rebuild or Replatform. Prune once every disposition is Rehost, Retain or Retire.

**Facts to find first:** Current module boundaries (projects, namespaces,
packages); coupling through a shared database; number of deployable units;
evidence of differing scale, release cadence or ownership between parts;
enterprise reference architecture from `platform-baselines`.

**Question:** "Should the changed components form one modular monolith (vertical
slices, one deployable API) `<plus a backend-for-frontend where needed>`, with no
microservices unless a separate decision justifies them?"

**Options:**
- Modular monolith: simplest to build, test and run; module boundaries enforced in code.
- Modular monolith with a backend-for-frontend (BFF): keeps tokens server-side and
  tailors APIs to a channel; one more deployable.
- A few coarse services split by a named driver (independent scaling, separate
  team, different release cadence, regulatory isolation).
- Microservices: needs platform maturity and several teams; highest operating cost.

**Recommendation heuristic:** Default modular monolith. Do not introduce
microservices merely to modernise; require a stated driver recorded as evidence.
An organisation reference architecture (for example a BFF over shared domain
services) overrides the default.

**Grill probes:**
- Which named driver requires separate deployment, and what evidence supports it?
- How many teams will own the code?
- Does the split introduce distributed transactions the legacy app did in one database?

**Unlocks:** `backend-stack`, `frontend-stack`, `api-integration-style`,
`batch-jobs`, `compute`, `integration-messaging`.

### `backend-stack` — Backend runtime and framework

**Ask when / prune when:** Ask when any server-side code changes. Prune when no
component changes server-side code.

**Facts to find first:** Current language, framework and versions
(`TargetFrameworkVersion`, `<TargetFramework>`, `packages.config`,
`PackageReference`, `pom.xml`, `build.gradle`, Java version, Spring and Hibernate
versions); dependencies with no supported modern equivalent (`System.Web`, Web
Forms controls, WCF server, COM interop); lifecycle facts from official pages.

**Question:** "Should changed server-side code target `<C# on .NET 10 LTS with
ASP.NET Core, versions pinned>`?"

**Options:**
- .NET 10 LTS with ASP.NET Core: as at 2026-10-27, released 11 Nov 2025 and
  supported to 14 Nov 2028 (verify on the
  [.NET support policy](https://dotnet.microsoft.com/platform/support/policy/dotnet-core)).
- .NET 8 or .NET 9: not for new work; both reach end of support on 10 Nov 2026.
- .NET 11 (STS): shorter support; only with a stated reason.
- Java on a current LTS with a pinned Spring Boot release: when the team is Java;
  a different target, not the same target with Java substituted.
- Node.js on a pinned LTS: when the team is TypeScript-first.
- .NET Framework 4.8.x: Replatform only, on Windows hosting.

**Recommendation heuristic:** Baseline first, then team skills. Default .NET 10 LTS
where the team is .NET. Pin exact major and minor versions, never open-ended
ranges such as "10+". Check every dependency has a supported version on the chosen
runtime; replace server-side WCF with REST or CoreWCF only by decision.

**Grill probes:**
- Does runtime support end before the planned go-live plus the first support period?
- Which libraries have no supported equivalent, and what replaces each one?
- Can the team that runs it hire and support this language?

**Unlocks:** `data-access`, `compute`, `alternatives`.

### `frontend-stack` — Frontend stack

**Ask when / prune when:** Ask when a user interface changes. Prune when there is
no UI or it is unchanged (Rehost, Retain).

**Facts to find first:** Current UI technology (`*.aspx` Web Forms, `*.cshtml`
Razor, ExtJS, AngularJS or Angular `angular.json`, JSF `*.xhtml`, CFML, WinForms
or WPF `*.xaml`, VB6 forms); component libraries; browser dependencies (ActiveX,
IE mode); desktop dependencies (local files, registry, printers, scanners, offline use).

**Question:** "Should the changed UI be `<React 19.x with TypeScript, Vite and
Tailwind, exact versions pinned>`, delivered in the browser?"

**Options:**
- React with TypeScript: pin React (19.3 is current as at 2026-10-27, verify on
  [react.dev](https://react.dev/versions)), TypeScript and build tool versions.
- Angular: pin the major version; it constrains the supported TypeScript range.
- Server-rendered ASP.NET Core (Razor Pages, MVC or Blazor): fewer moving parts;
  suits forms-heavy internal apps.
- Desktop: WPF or WinForms on .NET 10 for genuine device or offline needs, or
  Rehost through Azure Virtual Desktop.
- Micro-frontends: only where an enterprise platform mandates them.

**Recommendation heuristic:** Organisation standard and team skills first. Prefer
the browser unless evidence shows device, offline or hardware needs. Pin versions;
never "19+". Pin a Node.js LTS for tooling (as at 2026-10-27: Node 24 is
maintenance LTS to 30 Apr 2028; Node 26 becomes LTS on 28 Oct 2026; verify on
[nodejs.org](https://nodejs.org/en/about/previous-releases)). Accessibility comes
from `nfr-targets`.

**Grill probes:**
- Is the team fluent in that framework today?
- Do local printers, scanners or file-system access block a browser UI?
- Is a design system mandated, and does it support the pinned framework version?

**Unlocks:** `frontend-hosting`, `alternatives`.

### `api-integration-style` — API and contract style

**Ask when / prune when:** Ask when APIs or services are exposed or consumed
(`*.asmx`, `*.svc`, `<system.serviceModel>`, page `[WebMethod]`s, Web API
controllers, JAX-WS or JAX-RS, WSDL references, REST clients). Prune with
evidence of none.

**Facts to find first:** Every exposed endpoint and who calls it; every consumed
service; protocols (SOAP 1.1/1.2, WS-Security, REST, HL7 v2, SFTP); authentication
on each; contract owners.

**Question:** "Should new APIs be REST/JSON with OpenAPI behind `<organisation API
gateway>`, while `<externally consumed SOAP or HL7 contracts>` stay unchanged?"

**Options:**
- REST/JSON with OpenAPI: default for new and internal APIs.
- Keep SOAP contracts for external consumers: CoreWCF in the app, or Azure API
  Management as a façade.
- gRPC: internal service-to-service only.
- Asynchronous events: decided in `integration-messaging`.
- Azure API Management (or the organisation's gateway) for external exposure,
  throttling and partner authentication.

**Recommendation heuristic:** Keep externally consumed contracts unchanged unless
every consumer agrees; changing a partner contract is the partner's project too.
Page `[WebMethod]`s are internal UI calls and fold into the new API. Reuse the
organisation's gateway when the baseline says so.

**Grill probes:**
- Who consumes each endpoint, and have they agreed to any change?
- What is the API versioning and deprecation policy?
- Are WS-Security or mutual TLS requirements preserved end to end?

**Unlocks:** `integration-messaging`.

### `data-access` — Data access approach

**Ask when / prune when:** Ask when server-side code changes and a database is
used. Prune otherwise.

**Facts to find first:** Data-access technology (LINQ to SQL `*.dbml`, Entity
Framework 6 `*.edmx`, ADO.NET `SqlCommand`, Dapper, Hibernate `*.hbm.xml`, JDBC,
ADO or DAO in VB6); stored-procedure count and how much business logic they hold;
dynamic SQL; transactions spanning databases.

**Question:** "Should the backend use `<EF Core matching the runtime>` for new data
access while calling the existing stored procedures until each has a parity test?"

**Options:**
- EF Core (pinned to the .NET version): productive; migrations; LINQ.
- Dapper or ADO.NET: procedure-heavy or performance-critical paths.
- Retain stored procedures as is: lowest behaviour risk; logic stays in the database.
- Move procedure logic into the application: testable; highest parity risk.
- JPA/Hibernate: when the backend is Java.

**Recommendation heuristic:** Default an ORM for new code and keep existing
procedures callable; move procedure logic only where a parity test proves
equivalence. A non-SQL Server `database-target` (for example PostgreSQL) means
every procedure must be converted, not retained.

**Grill probes:**
- Which procedures hold business rules, and are those rules inventoried?
- Are there cross-database transactions the target data service cannot run?
- Who owns the schema: the application team or a database team?

**Unlocks:** `alternatives` (closing fan-in); feeds the target architecture document.

### `database-target` — Database target

**Ask when / prune when:** Ask when a database exists (connection strings, `*.sql`,
`*.sqlproj`, `*.dacpac`, `tnsnames.ora`, JDBC URLs, ODBC DSNs, Access `*.mdb`).
Prune with evidence of none.

**Facts to find first:** Engine, version, edition and size; feature inventory from
production metadata, not a developer copy: stored procedures, functions and
triggers; SQL Agent jobs; CLR assemblies; linked servers; cross-database
three-part names; Service Broker; FILESTREAM; full-text indexes; Database Mail;
`xp_cmdshell`; collation. For Oracle: packages, triggers, sequences, Oracle Text,
`DBMS_SCHEDULER`/`DBMS_JOB`, database links. Other applications using the database.

**Question:** "Should `<database>` move to `<Azure SQL Managed Instance>`, because
`<SQL Agent jobs, cross-database queries, CLR>` are in use?"

**Options** (see the
[SQL IaaS versus PaaS overview](https://learn.microsoft.com/azure/azure-sql/azure-sql-iaas-vs-paas-what-is-overview)):
- Azure SQL Database: fully managed, least compatible. No SQL Agent (use
  [elastic jobs](https://learn.microsoft.com/azure/azure-sql/database/elastic-jobs-overview)),
  no cross-database queries, CLR or linked servers; full-text search is supported.
- Azure SQL Managed Instance: near-full instance compatibility including
  [SQL Agent](https://learn.microsoft.com/azure/azure-sql/managed-instance/job-automation-managed-instance),
  cross-database queries within the instance, CLR, linked servers and Database
  Mail; VNet-injected; longer provisioning.
- SQL Server on Azure Virtual Machines: full control and OS access; you patch;
  for unsupported features or vendor certification.
- Azure Database for PostgreSQL flexible server: open-source target; procedures,
  triggers and vendor features need conversion.
- Retain Oracle (Oracle Database@Azure or Oracle on Azure Virtual Machines):
  licence- or vendor-driven.
- Azure Cosmos DB: only for a document or key-value model or an enterprise
  default; never a drop-in relational replacement.

**Recommendation heuristic:** Not a product swap. For SQL Server, default Azure SQL
Database only when the inventory shows no Agent jobs, cross-database queries, CLR,
linked servers or Service Broker; otherwise Managed Instance; SQL Server on VMs
when OS access, unsupported features or vendor certification require it. Oracle to
Azure SQL is a conversion: map each package and trigger behaviour, and prove Oracle
Text against SQL full-text with tests. An organisation data-platform rule (for
example "no Managed Instance") overrides these defaults.

**Grill probes:**
- Was the feature inventory taken from production metadata?
- Which other applications use this database, and who owns their migration?
- Has each vendor-specific behaviour (full-text, sequences, triggers) a parity test?

**Unlocks:** `data-access`, `data-migration`, `reporting`, `batch-jobs`,
`resilience-dr`, `cost-posture`, `alternatives`.

### `data-migration` — Data migration and coexistence

**Ask when / prune when:** Ask when data moves or the schema changes. Prune when the
database is retained in place with no schema change.

**Facts to find first:** Data size and change rate; schema conversion needs; data
quality issues; every writer of each table; encryption (TDE certificates);
downtime tolerance only from `nfr-targets`.

**Question:** "Should data migrate by `<online replication with a short cutover>`,
with `<legacy or target>` owning writes for each entity during coexistence?"

**Options:**
- Offline backup and restore or BACPAC: simplest; downtime grows with size.
- Online: Azure Database Migration Service; Managed Instance link or Log Replay
  Service to Managed Instance; transactional replication to Azure SQL Database.
- Schema conversion: SQL Server Migration Assistant (SSMA) for Oracle and other sources.
- Bulk and transformation: Azure Data Factory pipelines.
- Phased coexistence with change data capture: needs one write owner per entity.

**Recommendation heuristic:** Smallest method that meets the user-supplied downtime.
Write ownership per entity during coexistence is mandatory; no dual writes without
a reconciliation design. Rehearse on a production-sized copy.

**Grill probes:**
- Which system owns each entity's writes during coexistence?
- Which reconciliation check (counts, checksums, business totals) proves the migration?
- How are writes made on the target returned to the legacy system on rollback?

**Unlocks:** `transition-cutover`.

### `file-storage` — File and attachment storage

**Ask when / prune when:** Ask when files, attachments, shares or file drops exist
(`System.IO.File`, `FileStream`, UNC paths, `Server.MapPath`, upload controls,
FTP or SFTP clients, `varbinary(max)` or BLOB columns, FILESTREAM). Prune with
evidence of none.

**Facts to find first:** Volumes, sizes and types; readers and writers; SMB
dependencies; file-drop polling and single-reader constraints; current malware
scanning; sensitive share paths (cite the configuration location, never copy paths
into questions).

**Question:** "Should files move to `<Azure Blob Storage with private endpoints and
Microsoft Defender for Storage malware scanning>`, with partner drops on
`<SFTP for Azure Blob Storage>`?"

**Options:**
- Azure Blob Storage: app-native object storage; lifecycle tiers; immutability policies.
- Azure Files: SMB or NFS shares for Rehost and Replatform; Azure File Sync for hybrid.
- Azure NetApp Files: high-performance enterprise file workloads.
- SFTP support for Azure Blob Storage: partner file exchange without servers.
- Keep in the database: small, transactional files only.
- An enterprise file platform (from `shared-platform-reuse`).

**Recommendation heuristic:** Blob for application-managed files; Azure Files when
code or users need SMB paths; malware scanning on upload; private endpoints when
classification requires. Blob is not records management (see next node).

**Grill probes:**
- What stops two instances processing the same dropped file?
- Are any of these files records with retention obligations?
- Do file sizes exceed upload limits of the chosen ingress?

**Unlocks:** `records-management`.

### `records-management` — Records management and retention

**Ask when / prune when:** Ask when documents or records carry retention or
statutory obligations (retention fields, disposal jobs, archive tables, legal
holds, records-system integrations, evidential documents). Prune with evidence of none.

**Facts to find first:** Record types; retention and disposal rules in code; existing
EDRMS or records-system integrations; legal-hold features; chain-of-custody needs.

**Question:** "Should records be declared in `<the organisation's approved records
system>` through its integration, with Blob Storage used only as working storage?"

**Options:**
- Integrate with the approved records system (keep the existing contract): compliant by design.
- Microsoft Purview records management: for content held in Microsoft 365 or
  SharePoint Online, where the organisation approves it.
- Blob immutability (WORM) policies and lifecycle management: retention and legal
  hold support, not a records-management system (no classification scheme, disposal
  approval or records audit).
- Retain the existing records system on-premises.

**Recommendation heuristic:** Blob is not an approved records-management system.
Default integration with the organisation's approved system; retention periods come
only from the user or named policy.

**Grill probes:**
- Which system is the system of record for each record type?
- Who approves disposal, and how is it evidenced?
- Must chain of custody survive the migration itself?

**Unlocks:** `alternatives` (closing fan-in); becomes a `constraints` string.

### `reporting` — Reporting and document generation

**Ask when / prune when:** Ask when reports, document generation or report
specifications exist (`*.rdl`, `*.rdlc`, ReportViewer, Crystal `*.rpt`, Jasper
`*.jrxml`, Oracle Reports `*.rdf`/`*.rex`, Word or Docmosis templates, PDF
libraries). Prune with evidence of none, including on report servers.

**Facts to find first:** Report inventory with parameters, formats (PDF, Excel,
Word), pixel-perfect or print needs, data sources, schedules and subscriptions,
shared data sources (`*.rds`, `*.rsd`), consumers and legal significance.

**Question:** "Should `<SSRS .rdl reports>` move to Power BI paginated reports, with a
fidelity gate comparing outputs for `<agreed sample>` before cutover?"

**Options:**
- Power BI paginated reports for `.rdl`
  ([migration guidance](https://learn.microsoft.com/power-bi/guidance/migrate-ssrs-reports-to-power-bi)):
  shared `.rds`/`.rsd` are not supported; on-premises data needs a gateway.
- Power BI reports over a data platform: interactive analytics, not pixel-perfect output.
- Power BI Report Server or SSRS on a VM: Retain only. No new SSRS releases after
  SQL Server 2025 (as at 2026-10-27, verify).
- Jasper or Oracle Reports: rebuild as paginated reports or run the engine in a container.
- In-application document generation (for example Open XML SDK) for letters and forms.

**Recommendation heuristic:** Reporting fidelity is its own gate: no report counts as
migrated until layout, totals, pagination and formats are compared and signed off.
Default `.rdl` to paginated reports, operational documents to in-app generation or a
retained engine, analytics to Power BI over the data platform. Licensing and capacity
are the user's to confirm.

**Grill probes:**
- Which outputs are legally significant and must match exactly?
- Who signs off fidelity, against which sample?
- Are emailed subscriptions or scheduled exports in use?

**Unlocks:** `alternatives` (closing fan-in).

### `batch-jobs` — Batch, scheduled and background jobs

**Ask when / prune when:** Ask when scheduled jobs, ETL, SSIS, Windows services,
timer jobs or file polling exist (SQL Agent jobs, `*.dtsx`, `ServiceBase`,
Topshelf, Task Scheduler XML, Quartz or Quartz.NET, Hangfire, WebLogic or EJB
`@Schedule` timers, SharePoint `SPJobDefinition`, WebJobs `settings.job`,
`FileSystemWatcher`, `DBMS_SCHEDULER`). Prune with evidence of none, including
database-side jobs.

**Facts to find first:** Per job: schedule and time zone, duration, overlap and
singleton needs, idempotency, inputs and outputs, ordering dependencies, failure
handling, daylight-saving behaviour.

**Question:** "Should `<jobs>` run as `<Azure Container Apps jobs on UTC cron>` with
singleton, idempotent handlers and an outbox, and `<SSIS packages>` move to `<the
Azure-SSIS integration runtime>`?"

**Options:**
- Azure Functions [timer trigger](https://learn.microsoft.com/azure/azure-functions/functions-bindings-timer):
  NCRONTAB; `isPastDue`; single instance across scale-out, but disable in staging slots.
- [Azure Container Apps jobs](https://learn.microsoft.com/azure/container-apps/jobs):
  manual, scheduled (cron, UTC) or event-triggered finite tasks.
- Azure Logic Apps Recurrence trigger: low-code orchestration.
- WebJobs on App Service: continuous WebJobs run on every instance unless singleton.
- Durable Functions: stateful, checkpointed orchestration.
- SSIS ([migration overview](https://learn.microsoft.com/azure/data-factory/scenario-ssis-migration-overview)):
  Azure Data Factory Azure-SSIS integration runtime; Fabric Data Factory "Invoke
  SSIS package" (preview as at 2026-10-27, verify); or rebuild as native pipelines.
- Keep database jobs in SQL Agent on Managed Instance, or elastic jobs on SQL Database.

**Recommendation heuristic:** The job inventory and its facts are gathered from
round 1, but the decision waits for `compute`. Choose the host only after each
job's requirements are known, and follow the settled compute (Container Apps jobs
with Container Apps; Functions or WebJobs with a mandated App Service). Always: UTC cron (convert local schedules
including daylight saving), idempotent handlers, an outbox for database-plus-message
consistency, guards against duplicate runs across instances and deployment slots,
and a single reader for ordered file or queue drains. See
[background jobs guidance](https://learn.microsoft.com/azure/architecture/best-practices/background-jobs).

**Grill probes:**
- What happens if a job runs twice or overlaps itself?
- Which time zone are schedules in today, and does daylight saving matter?
- Who is alerted when a job fails or is late?
- Does any job require a single reader to preserve order?

**Unlocks:** `alternatives` (closing fan-in).

### `compute` — Hosting compute

**Ask when / prune when:** Always; answer per component, including Azure Virtual
Machines for retained or rehosted components and "not applicable (Retire)".

**Facts to find first:** Per component: disposition; Windows-only dependencies (.NET
Framework, COM, GAC, registry, IIS modules) versus Linux-ready; in-process session
or local-disk state; container readiness; long-running processes; GPU or special
hardware; the hosting mandate from `platform-baselines`.

**Question:** "Should components be hosted as `<component → service and plan>`, for
example the API on `<Azure App Service (Linux) in the organisation's App Service
Environment v3>`?"

**Options** (see the
[compute decision tree](https://learn.microsoft.com/azure/architecture/guide/technology-choices/compute-decision-tree)
and [container service choice](https://learn.microsoft.com/azure/architecture/guide/choose-azure-container-service)):
- Azure App Service (Linux or Windows): managed web and API hosting, deployment
  slots, autoscale; Windows for .NET Framework Replatform.
- App Service Environment v3: single-tenant, internal (ILB) isolation; when mandated
  or isolation is required; higher base cost.
- Azure Container Apps: serverless containers, jobs, scale to zero, internal
  environments; suits an API plus workers.
- Azure Kubernetes Service: only with a platform team and many services.
- Azure Functions: event- and timer-driven pieces.
- Azure Virtual Machines: Rehost, Retain on Azure, vendor products, hard OS dependencies.
- Azure Virtual Desktop: rehosted desktop applications (VB6, WinForms, WPF).
- Retain on-premises: with hybrid connectivity.

**Recommendation heuristic:** Baseline first (a mandated ASE or Container Apps
decides it). Otherwise the smallest sufficient PaaS: App Service for a modular
monolith web app or API; Container Apps when containers, jobs and APIs share a
platform or scale to zero matters; AKS only with a platform team and many services;
VMs only for Rehost, Retain or hard blockers.

**Grill probes:**
- Does any component still need Windows (COM, GAC, registry, IIS modules)?
- Is there in-memory session or local-disk state that breaks scale-out?
- Does the chosen host also allow the `batch-jobs` host?
- Who patches any VMs?

**Unlocks:** `batch-jobs`, `frontend-hosting`, `network-connectivity`,
`notifications`, `specialised-workloads`, `cicd`, `observability`, `resilience-dr`,
`cost-posture`, `alternatives`.

### `frontend-hosting` — Frontend hosting

**Ask when / prune when:** Ask when a web UI exists. Prune for API-only or
desktop-only scope.

**Facts to find first:** Single-page app or server-rendered; token pattern from
`authorisation` if already known; internal-only versus internet users; need for a
global CDN or pull-request preview environments; hosting mandate.

**Question:** "Should the built front end be served by the API host from the same
origin, avoiding CORS and enabling a cookie-based BFF?"

**Options:**
- Same origin, served by the API on App Service or Container Apps: simplest
  authentication, one deployment, no CORS.
- [Azure Static Web Apps](https://learn.microsoft.com/azure/static-web-apps/overview):
  global distribution, pull-request staging environments, built-in auth. Linking an
  App Service API backend
  [needs the Standard plan](https://learn.microsoft.com/azure/static-web-apps/apis-app-service).
- Azure Front Door with a Storage static website: edge caching and WAF; separate
  origin means CORS and browser token handling.
- Server-rendered UI (Razor or Blazor): no separate front-end hosting.

**Recommendation heuristic:** Default same origin for internal workforce apps, an
internal ASE mandate or a BFF. Static Web Apps for public SPAs with dispersed users
and no isolation mandate. Front Door with storage when the organisation standardises
on it at the edge.

**Grill probes:**
- Are users internal-only? Static Web Apps endpoints are public by default.
- Will the browser hold access tokens, and is that acceptable for the classification?
- Does a WAF sit in front of static content as well as the API?

**Unlocks:** `alternatives` (closing fan-in).

### `workforce-identity` — Workforce identity

**Ask when / prune when:** Always; never pruned.

**Facts to find first:** `<authentication mode>` and `<identity impersonate>` in
`Web.config`; `WindowsIdentity`, Kerberos delegation; `System.DirectoryServices` or
LDAP (note plain `ldap://` without TLS); ASP.NET Membership or Role providers;
custom user tables with password hashes; `Integrated Security=SSPI` connection
strings; JAAS or WebLogic security realms; SAML; the organisation tenant from
`platform-baselines`.

**Question:** "Should staff sign in with Microsoft Entra ID (OIDC) in the
organisation's tenant, replacing `<Windows authentication, LDAP>`, with app roles
for coarse access?"

**Options:**
- Microsoft Entra ID with OIDC and OAuth 2.0 (Microsoft.Identity.Web, MSAL):
  Conditional Access and MFA; default.
- Microsoft Entra application proxy (Private Access): publishes retained or rehosted
  apps that still use Integrated Windows Authentication or header-based auth.
- Microsoft Entra Domain Services: rehosted VMs that still need Kerberos or LDAP.
- An organisation-mandated federation service: interim only.
- Retaining a custom user store: not recommended; record the risk.

**Recommendation heuristic:** Default Entra ID. Replace SSPI or impersonation to the
database with managed identity plus application-level authorisation unless audit
needs per-user database identity. Plain LDAP without TLS is a finding to retire.

**Grill probes:**
- Does the database rely on each user's Windows identity for audit or row security?
- Which service accounts use stored passwords today?
- Are administrators and support staff in the same tenant as users?

**Unlocks:** `authorisation`.

### `external-identity` — External identity

**Ask when / prune when:** Ask when public, citizen, partner or other external users
exist. Prune when `users-channels` and evidence show workforce-only access.

**Facts to find first:** Self-registration pages; custom user and password tables;
social or email sign-in; partner organisation lists; existing Azure AD B2C tenants
(`*.b2clogin.com`, `B2C_1_` policies); national or government digital-identity
integrations (the user names the provider).

**Question:** "Should citizens sign in through Microsoft Entra External ID in an
external tenant, and partner-organisation staff through Entra B2B collaboration,
rather than every external user becoming a workforce guest?"

**Options** (see [External ID overview](https://learn.microsoft.com/entra/external-id/external-identities-overview)):
- Entra External ID, external tenant: consumer sign-up and sign-in, branding,
  email one-time passcode and social providers.
- Entra B2B collaboration in the workforce tenant: partner-organisation staff with
  their own organisational identity; govern with access reviews.
- Azure AD B2C: end of sale for new customers on 1 May 2025; existing tenants
  supported to at least May 2030 (verify in the
  [B2C FAQ](https://learn.microsoft.com/azure/active-directory-b2c/faq#general));
  plan migration, never select for new work.
- Federation with a named government or national digital-identity provider.
- Anonymous access for public read-only content.

**Recommendation heuristic:** External ID for citizens, B2B for partner
organisations; do not assume every public representative becomes a workforce guest.
An existing B2C tenant gets a migration decision, not an extension.

**Grill probes:**
- Do partner organisations have their own identity provider?
- How are existing external accounts and passwords migrated or re-registered?
- What level of identity proofing does each external group need?

**Unlocks:** `authorisation`.

### `authorisation` — Authorisation model

**Ask when / prune when:** Always; never pruned.

**Facts to find first:** Role checks (`User.IsInRole`, `[Authorize(Roles=…)]`,
`PrincipalPermission`, `isUserInRole`); custom permission tables; record-level
rules (ownership, region, case assignment); SQL row-level security; admin screens;
insecure direct object reference findings.

**Question:** "Should coarse roles come from Entra app roles, resource-level rules be
enforced in the API with policy-based authorisation against application data, and
tokens stay server-side in a BFF?"

**Options:**
- Entra app roles for coarse access plus API-enforced resource-level policies: default.
- Group claims: workable, but large group counts cause claim overage; prefer app roles.
- An application-managed permission store for fine-grained rules, with an admin UI.
- SQL row-level security as defence in depth, not the only control.
- Token handling: BFF with secure cookies (tokens server-side) versus MSAL in the
  SPA (tokens in the browser).

**Recommendation heuristic:** Always keep sign-in and authorisation separate; carry
existing resource rules into the parity inventory. BFF for sensitive or classified
data; MSAL in the SPA acceptable for low-risk internal apps.

**Grill probes:**
- Where do today's record-level rules live, and are they inventoried as business rules?
- Who administers role membership after go-live?
- Do workforce and external users share the same rules?

**Unlocks:** `alternatives` (closing fan-in).

### `integration-messaging` — Integration and messaging

**Ask when / prune when:** Ask when integrations exist (`INT-###` records, HTTP or
SOAP clients, MSMQ `System.Messaging`, JMS, ESB or BizTalk, HL7 v2/MLLP, SFTP/FTP,
file drops, database links, inbound email processing). Prune with evidence of none.

**Facts to find first:** Per integration: direction, protocol, contract owner,
volume, ordering and transaction needs, retry behaviour, partner constraints and
whether the other end is on-premises.

**Question:** "Should `<integration>` use `<Azure Service Bus queues or topics>`,
with partner `<SOAP, HL7 or SFTP>` contracts kept unchanged behind `<API Management
or Logic Apps>`?"

**Options** (see [messaging comparison](https://learn.microsoft.com/azure/service-bus-messaging/compare-messaging-services)):
- Azure Service Bus: transactional queues and topics, sessions for ordering,
  dead-lettering; replaces MSMQ or JMS.
- Azure Event Grid: reactive event routing (including Blob events).
- Azure Event Hubs: high-volume streaming and telemetry ingestion.
- Azure Logic Apps (Standard): connectors, SFTP, B2B/EDI and HL7 handling, workflows.
- Azure API Management: façade, partner authentication, throttling.
- The organisation's ESB or integration platform (Reuse).
- Azure Functions: custom adapters.

**Recommendation heuristic:** Keep partner contracts stable; re-platform only what
the organisation controls. Service Bus by default for commands and work queues,
Event Grid for notifications, Event Hubs only for streams. Reuse the organisation's
ESB or gateway when the baseline says so. Use an outbox for database-plus-message
atomicity.

**Grill probes:**
- Who owns each partner contract, and can it change?
- Does any flow need ordering or exactly-once effects?
- Can Azure reach each on-premises endpoint, and over which path?

**Unlocks:** `network-connectivity`, `transition-cutover`.

### `network-connectivity` — Network connectivity and ingress

**Ask when / prune when:** Always; never pruned.

**Facts to find first:** On-premises dependencies in configuration (database links,
shares, LDAP, SMTP relays, partner VPNs, mainframe or ERP endpoints) and their
protocols and ports; hostnames and DNS zones; certificates (bindings, client
certificates); internet versus internal exposure; hub, firewall and egress
standards from `platform-baselines`.

**Question:** "Should ingress be `<Azure Front Door Premium with WAF>` for internet
users or `<Application Gateway WAF v2>` for internal users, with private endpoints
for data services, VNet integration for outbound traffic, hub firewall egress and
`<the platform's VPN or ExpressRoute>` to on-premises dependencies?"

**Options:**
- Ingress: Azure Front Door Standard or Premium with WAF (global; Private Link
  origins in Premium); Application Gateway WAF v2 (regional, inside the VNet);
  internal-only through an ILB App Service Environment or internal Container Apps environment.
- Private access: private endpoints with Private DNS zones; VNet integration for outbound.
- [Hybrid connectivity](https://learn.microsoft.com/azure/networking/design-guide/hybrid-connectivity):
  VPN Gateway (encrypted over the internet; hours to days to set up) or ExpressRoute
  (private, higher bandwidth; weeks to months; not encrypted by default, so add VPN
  or MACsec where required).
- Azure DNS Private Resolver for hybrid DNS; Azure Firewall or the hub's appliance
  for egress; certificates in Key Vault.

**Recommendation heuristic:** Inventory on-premises dependencies before choosing.
Reuse the platform hub's connectivity and egress. Private endpoints for data
services when classification requires; Front Door for internet-facing apps;
Application Gateway for internal-only apps.

**Grill probes:**
- Which on-premises systems must the workload reach, on which ports and protocols?
- Who owns DNS and certificate issuance and renewal?
- Will chatty database or file calls cross the hybrid link and add latency?
- Which outbound partner endpoints need egress allow-listing?

**Unlocks:** `alternatives` (closing fan-in).

### `secrets-keys` — Secrets, keys and configuration

**Ask when / prune when:** Always; never pruned.

**Facts to find first:** Locations (never values) of hard-coded keys, passwords and
connection strings; `machineKey`; custom cryptography; certificates; secret-scanning
alerts; configuration transforms (`Web.*.config`, `SetParameters.*.xml`, Spring profiles).

**Question:** "Should all secrets, keys and certificates move to Azure Key Vault,
accessed by managed identity, with every previously committed secret rotated, and
non-secret settings in Azure App Configuration?"

**Options:**
- Azure Key Vault with managed identities: default.
- Azure Key Vault Managed HSM: single-tenant, validated HSMs when policy requires.
- Azure App Configuration: settings and feature flags, with Key Vault references.
- Customer-managed keys for storage and database encryption when policy requires.
- Workload identity federation for pipelines instead of stored credentials.

**Recommendation heuristic:** Managed identity everywhere; no secrets in
configuration, code or IaC. Moving a committed secret is not remediation; rotate it.
Customer-managed keys and HSMs only when a named policy requires them.

**Grill probes:**
- Has every secret ever committed to source been rotated?
- Who owns key and certificate rotation, and how is expiry alerted?
- Is any custom cryptography still needed, or can platform encryption replace it?

**Unlocks:** `alternatives` (closing fan-in).

### `notifications` — Notifications

**Ask when / prune when:** Ask when email, SMS or push evidence exists
(`System.Net.Mail.SmtpClient`, `MailMessage`, SMTP settings, Database Mail
`sp_send_dbmail`, JavaMail, SMS gateway or push SDKs). Prune with evidence of none.

**Facts to find first:** Volumes; sender domains; templates; bounce handling;
internal versus external recipients; Database Mail usage; mail relay mandates from
`platform-baselines`.

**Question:** "Should application email go through `<Azure Communication Services
Email with a verified custom domain>` (or `<the organisation's mandated relay>`),
with templates held in the application?"

**Options:**
- Azure Communication Services Email: managed sending with custom domains.
- Microsoft Graph `sendMail` through Exchange Online: mail from an organisational
  mailbox; subject to throttling.
- SMTP relay (organisation or Exchange Online): minimal change; fallback.
- Azure Communication Services SMS: check number availability for the country.
- Azure Notification Hubs: mobile push.

**Recommendation heuristic:** Baseline first; mail-relay mandates are common. Azure
Communication Services Email for application-generated external mail; Graph for
mail that must come from a staff mailbox. Database Mail stays only if Managed
Instance is the database target.

**Grill probes:**
- Who manages the sender domain's SPF, DKIM and DMARC records?
- Are any notifications records or legal notices that need retention?
- What volumes and peaks must the service handle?

**Unlocks:** `alternatives` (closing fan-in).

### `specialised-workloads` — Specialised workloads

**Ask when / prune when:** Ask when evidence shows GIS (ArcGIS JS `esri/` modules,
`@arcgis/*` packages, SQL `geography`/`geometry`, map services), document
generation engines, payments (gateway SDKs, card fields), capture or scanning
(Kofax, TWAIN), OCR, e-signature or other vendor products. Prune with evidence of none.

**Facts to find first:** Product, version and licence; vendor support for Azure;
integration points and data flows; payment-card data scope.

**Question:** "Should `<capability>` be provided by `<the vendor product on Azure,
an Azure service or an enterprise service>`?"

**Options:**
- GIS: retain or upgrade ArcGIS Enterprise on Azure VMs or AKS (vendor-supported);
  an enterprise geospatial service (Reuse); Azure Maps for basemaps, geocoding and
  routing (not a GIS analysis platform); spatial data in Azure SQL or PostgreSQL
  with PostGIS; ArcGIS Pro on GPU-enabled
  [Azure Virtual Desktop](https://learn.microsoft.com/azure/architecture/example-scenario/data/esri-arcgis-azure-virtual-desktop).
- Document generation: see `reporting`; vendor engines in containers.
- Payments: a provider-hosted payment page keeps card data out of the workload.
- Capture and OCR: retain the capture product on VMs, or Azure AI Document
  Intelligence for extraction.

**Recommendation heuristic:** Follow the vendor's supported Azure deployment for
vendor products; minimise compliance scope; Azure Maps does not replace ArcGIS
analysis or editing.

**Grill probes:**
- Is the product version supported by the vendor on the target OS and on Azure?
- Is the licence portable to Azure?
- Has the owner confirmed the payment-card scope reduction?

**Unlocks:** `alternatives` (closing fan-in).

### `environments` — Environments and promotion

**Ask when / prune when:** Always; never pruned.

**Facts to find first:** Existing environments from configuration transforms
(`Web.Debug.config`, `Web.Release.config`, `SetParameters.*.xml`, Spring profiles,
`appsettings.*.json`); the landing zone's subscription and management-group model;
production data copies in non-production; release approval steps.

**Question:** "Should the workload have `<dev, test, UAT and prod>` environments in
separate subscriptions under the landing zone, with one build artefact promoted
through them and masked data outside production?"

**Options:**
- Environment set: dev, test, UAT and prod (default); add pre-prod or performance
  only with a driver; ephemeral pull-request environments where the host supports them.
- Isolation: separate subscriptions for production and non-production (default in
  most landing zones) or resource groups in a shared subscription.
- Data: synthetic or masked data in non-production; production copies only with an
  approved exception.

**Recommendation heuristic:** Follow the landing zone's subscription model. Build
once, deploy many; never rebuild per environment. Production data stays in
production unless the data owner approves masking or an exception.

**Grill probes:**
- Which environment will rehearse data migration and DR restore?
- Who approves promotion to production?
- Does any non-production environment hold real personal data today?

**Unlocks:** `alternatives` (closing fan-in).

### `iac` — Infrastructure as Code

**Ask when / prune when:** Always; never pruned. This skill decides the IaC approach
only; it authors no IaC. Hand authoring to the
[`azure-target-deployment`](../../azure-target-deployment/SKILL.md) skill.

**Facts to find first:** Existing IaC in the repository (`*.bicep`, `*.tf`, ARM
JSON, `azure.yaml`); the organisation's IaC standard and module library from
`platform-baselines`; landing-zone vending process; team skills.

**Question:** "Should the workload's infrastructure be defined in `<Bicep using Azure
Verified Modules>` (or `<the organisation's Terraform modules>`), deployed only
through the pipeline?"

**Options:**
- Bicep with Azure Verified Modules: native Azure, no state file; default for
  Azure-only teams.
- Terraform (AzureRM or AzAPI providers) with Azure Verified Modules: multi-cloud
  standard; needs a state backend.
- The organisation's module library or landing-zone vending (Reuse).
- Azure Developer CLI (`azd`) templates for app-level provisioning and deployment.
- Portal or manual build: not recommended; record the risk.

**Recommendation heuristic:** The organisation standard wins. Otherwise Bicep with
Azure Verified Modules. Platform (landing zone) and workload IaC stay separate.

**Grill probes:**
- Who owns shared resources (VNets, DNS zones, firewall rules) the workload needs?
- Where is Terraform state stored and protected, if Terraform is chosen?
- Is drift detection or policy-as-code required?

**Unlocks:** `cicd`.

### `cicd` — CI/CD and release

**Ask when / prune when:** Always; never pruned.

**Facts to find first:** Existing pipelines (`.github/workflows/*.yml`,
`azure-pipelines.yml`, Jenkinsfile, TeamCity, Octopus, manual copy); source-control
platform; branch strategy; test automation; database deployment method (dacpac,
migrations, scripts); code-scanning tools; the organisation's DevOps standard.

**Question:** "Should `<GitHub Actions>` build, scan and deploy the workload using
OIDC workload identity federation (no stored credentials), with `<slot swaps or
revisions>` for releases and versioned database migrations?"

**Options:**
- GitHub Actions or Azure Pipelines: follow where the source lives and the standard.
- Authentication: OIDC workload identity federation to Azure (default); service
  principal secrets only by exception.
- Release: App Service deployment slots with swap; Container Apps revisions with
  traffic splitting; blue-green through Front Door.
- Artefacts: Azure Container Registry for images.
- Database: dacpac (SqlPackage), EF Core migration bundles, Flyway or Liquibase.
- Security: GitHub Advanced Security, Microsoft Defender for Cloud DevOps security.

**Recommendation heuristic:** Organisation standard first. Gate releases on tests
and scanning. Treat database changes as versioned, reviewed migrations. Stop timers
and jobs in staging slots so they don't run twice.

**Grill probes:**
- Will a staging slot or second revision run scheduled jobs a second time?
- Who approves production releases, and is the approval recorded?
- How are database rollbacks handled when a migration fails?

**Unlocks:** `alternatives` (closing fan-in).

### `observability` — Observability and audit

**Ask when / prune when:** Always; never pruned.

**Facts to find first:** Logging frameworks (log4net, NLog, Serilog, ELMAH,
log4j); event-log writes; custom audit tables and triggers; statutory audit
requirements from `security-classification`; the organisation's monitoring platform
and SIEM from `platform-baselines`; PII in current logs.

**Question:** "Should telemetry use Application Insights with the Azure Monitor
OpenTelemetry Distro into the platform's Log Analytics workspace, with statutory
audit kept separately in `<a complete, tamper-evident audit store>`?"

**Options:**
- Application Insights (workspace-based) with the Azure Monitor OpenTelemetry
  Distro: traces, metrics, dependency maps; default.
- Log Analytics workspace (central or workload) and Azure Monitor alerts and workbooks.
- Microsoft Sentinel when it is the organisation's SIEM; otherwise export to the
  named SIEM.
- Audit store: application audit tables, immutable Blob Storage (WORM policies),
  or an enterprise audit service (Reuse).

**Recommendation heuristic:** Telemetry may be sampled; audit must not be. Never
treat Application Insights as the audit trail. No PII or secrets in telemetry;
mask or omit. Use the platform's workspace and alert routing.

**Grill probes:**
- Which events are legally required audit, and for how long?
- Who responds to alerts, and in which hours?
- Does today's logging write personal data that must not move to telemetry?

**Unlocks:** `alternatives` (closing fan-in).

### `resilience-dr` — Resilience and disaster recovery

**Ask when / prune when:** Always; never pruned.

**Facts to find first:** User-stated RPO and RTO from `nfr-targets` (never invent);
the primary region's availability-zone support and its paired region's (see
[regions list](https://learn.microsoft.com/azure/reliability/regions-list) and
[paired regions](https://learn.microsoft.com/azure/reliability/regions-paired));
data-residency limits from `constraints`; current backup and DR arrangements;
DR-capable tiers of the chosen database and compute.

**Question:** "Given RPO `<user value>` and RTO `<user value>`, should the workload
use `<zone redundancy in the primary region with backup-restore to a secondary
region>`, rehearsed before go-live?"

**Options** (see the [DR design guide](https://learn.microsoft.com/azure/well-architected/design-guides/disaster-recovery)
and [availability zones](https://learn.microsoft.com/azure/reliability/availability-zones-overview)):
- Backup and restore: platform backups, geo-redundant storage; the baseline.
- Zone redundancy in the primary region: zone-redundant App Service, Container Apps,
  Azure SQL and storage (ZRS).
- Active-passive (cold or warm standby): SQL auto-failover groups, GZRS or RA-GZRS,
  Azure Site Recovery for VMs, IaC redeploy of compute.
- Active-active across regions: Azure Front Door routing; highest cost and
  complexity, needs data-consistency design.

**Recommendation heuristic:** Backup-restore is always present. Add zone redundancy
where the region supports it and the RTO justifies it; cross-region standby only
when the user's RPO and RTO need it. Note when the paired region has no
availability zones (as at 2026-10, `australiasoutheast` has none, while
`australiaeast` has three; verify) and when residency rules out the pair.

**Grill probes:**
- Who confirmed the RPO and RTO, and is the cost of meeting them accepted?
- Have dependencies (identity, on-premises systems, partners) got matching DR?
- When was a restore last tested, and who runs the rehearsal?

**Unlocks:** `cost-posture`.

### `cost-posture` — Cost posture

**Ask when / prune when:** Always; never pruned. Not a priced TCO.

**Facts to find first:** Usage patterns (business hours only, seasonal peaks,
batch windows); existing Microsoft licensing the user can confirm (Windows Server
or SQL Server with Software Assurance); organisation purchasing commitments;
budget and tagging policy from `platform-baselines`.

**Question:** "Should the workload favour `<consumption and scale-to-zero for
variable loads, provisioned capacity with autoscale for steady loads>`, apply
reservations or a savings plan only after a usage baseline, and carry budgets and
cost tags?"

**Options:**
- Consumption or scale-to-zero (Container Apps, Functions Flex Consumption,
  serverless Azure SQL Database) for variable or business-hours load.
- Provisioned with autoscale for steady load.
- Azure Reservations or Azure savings plan for compute after a usage baseline.
- Azure Hybrid Benefit: only when the user confirms eligible licences.
- Dev/test pricing for non-production subscriptions; budgets, alerts and tags.

**Recommendation heuristic:** Right-size from evidence, not guesses; commit only
after a baseline. Never trade away a stated security or DR requirement for cost;
raise a challenge instead.

**Grill probes:**
- Does the cost posture contradict the chosen resilience or isolation tier?
- Who owns the budget, and who receives alerts?
- Are licences for Hybrid Benefit confirmed, or assumed?

**Unlocks:** `alternatives` (closing fan-in).

### `transition-cutover` — Transition and cutover

**Ask when / prune when:** Always; never pruned.

**Facts to find first:** Per-component dispositions; data-migration approach and
volumes; integrations whose partners must switch; business calendar constraints
(statutory deadlines, peak periods, freeze windows); downtime the user will accept.

**Question:** "Should the transition use `<a strangler fig, routing slices from the
legacy app to the new one through Front Door or API Management>`, with one system
owning writes for each entity at any time and a rehearsed, data-aware rollback?"

**Options:**
- Strangler fig: incremental slices routed by URL or API; coexistence period.
- Big bang: one cutover; simplest when scope is small and downtime is acceptable.
- Parallel run: both systems process the same work and results are compared; costly.
- Pilot or phased by user group, region or business unit.

**Recommendation heuristic:** Strangler fig for large or high-risk apps with
separable slices; big bang for small apps or when coexistence costs more than it
saves. Rollback means reconciling data written after cutover, not just re-routing
traffic. One write owner per entity throughout coexistence.

**Grill probes:**
- During coexistence, which system owns writes for each entity?
- How is data written after cutover reconciled on rollback?
- When do partners switch endpoints, and who coordinates them?

**Unlocks:** `alternatives` (closing fan-in).

### `alternatives` — Target alternatives and ideal

**Ask when / prune when:** Always; never pruned. Closes the tree: it depends on the
spine (dispositions, compute, database, stacks) and on every leaf of the earlier
layers, so it reaches the frontier only when the rest of the target is decided.
Revising any earlier node therefore reopens it through `dependants`. Closing-layer
rule: a `deferred` prerequisite does not block a `programme` node. The deferral
stays an unknown, and every affected alternative description says it is open.

**Facts to find first:** All settled and assumed decisions in the earlier layers,
including per-component dispositions; the Azure bill of materials (`services`);
the evidence package's component IDs; whether `low-code-option` kept a Power
Platform-led alternative open.

**Question:** "Should the options assessment compare these alternatives: `<do-minimum,
like-for-like, pragmatic, ideal>`, with `<ideal>` (the settled decisions) as the
ideal target?"

**Options** (each becomes one `targetAlternatives` entry `{id, name, description,
componentIds}`):
- Do-minimum: Retain, Rehost or Retire; security and supportability fixes only.
- Like-for-like: Rehost or Replatform the same architecture onto Azure.
- Pragmatic: Replatform most components, Refactor or Re-architect the parts with the
  strongest drivers.
- Ideal: the full set of settled decisions in this run.
- Power Platform-led: only when `low-code-option` kept it open.

**Recommendation heuristic:** Three or four distinct, comparable alternatives; each
covers every in-scope component, even as Retire or Retain. The ideal must be one of
them and consistent with every settled node. Use evidence-package component IDs
verbatim. Descriptions state style, hosting, pinned stack versions, data target and
dispositions. No costs, effort or durations.

**Grill probes:**
- Does every alternative cover every in-scope component?
- Is any alternative a strawman nobody would approve?
- Does the ideal contradict a platform baseline or a stated constraint?

**Unlocks:** `success-criteria`, `rubric`.

### `success-criteria` — Success criteria

**Ask when / prune when:** Always; never pruned. Business fact: thresholds come only
from the user.

**Facts to find first:** Ranked drivers; user-stated NFR targets; any measurable
baselines in evidence (incident counts, unsupported components, release frequency,
page response times from monitoring); the brief has no success-criteria field, so
these become `constraints` strings.

**Question:** "Should success be measured by `<metric per driver>`, each with a
baseline (or null if unknown), a target you supply and a verification method?"

**Options:**
- One or more metrics per ranked driver, for example unsupported components
  remaining, critical findings open, deployment frequency, availability, page
  response time or manual steps removed.
- Baseline: measured value from evidence, or `null` with an owner to measure it.
- Target: user-supplied, or unset and recorded as an unknown.
- Verification: test, monitoring query, audit or report.

**Recommendation heuristic:** Recommend metrics and verification methods, never
target numbers. Approving the alternatives does not approve thresholds; ask
separately. Criteria are proposed outcomes, never results.

**Grill probes:**
- Who supplies each threshold, and by when?
- Can each baseline actually be measured today?
- Does each metric trace to a ranked driver?

**Unlocks:** none in the tree.

### `rubric` — Complexity rubric

**Ask when / prune when:** Always; never pruned.

**Facts to find first:** Whether the team has a calibrated relative-complexity scale
with anchors; the provisional rubric in the contracts
[brief template](../../assessment-artifact-contracts/assets/assessment-brief.template.json).

**Question:** "Should the options assessment use the provisional Fibonacci
complexity rubric (1, 2, 3, 5, 8, 13), recorded as provisional, until your team
calibrates its own?"

**Options:**
- Provisional Fibonacci: the template rubric verbatim (`id: provisional-fibonacci`,
  `basis: provisional`, anchors exactly 1, 2, 3, 5, 8, 13, with its limitations).
- Team-calibrated: `basis: team`, unique anchors the team defines, with a
  description for each.

**Recommendation heuristic:** Default provisional Fibonacci unless the team has a
calibrated scale. Either needs explicit approval. Points are relative complexity,
never time; never convert them to days, cost or effort.

**Grill probes:**
- Has the team explicitly approved the rubric, or only accepted the alternatives?
- Does anyone expect these points to become a schedule?

**Unlocks:** none in the tree.
