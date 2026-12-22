# Target architecture — {{APPLICATION_ID}}

> Generated from `{{STATE_PATH}}`, the source of truth. Regenerate it whenever
> shared understanding is presented, on request, and in the confirmed run; never
> edit it by hand. Facts are observed evidence, recommendations
> are the agent's, decisions are the user's, and assumptions stay open until
> their owners close them. Write `None.` under any empty section.

| Field | Value |
|---|---|
| Application | {{APPLICATION_ID}} |
| Run | `{{RUN_ID}}` |
| State | `{{STATE_PATH}}` (`{{STATE_ID}}`) |
| Status | {{DOCUMENT_STATUS}} <!-- draft (state in-progress) / awaiting-confirmation / confirmed --> |
| Confirmation provenance | {{CONFIRMATION_PROVENANCE_OR_NOT_CONFIRMED}} <!-- user's verbatim words and confirmedAt; never inferred --> |
| Design tree | {{TREE_ID}} (`{{TREE_PATH}}`) |
| Evidence package | {{EVIDENCE_PACKAGE_OR_NONE}} |
| Brief | {{BRIEF_PATH_OR_LIMITATION}} |
| Decision log | `{{DECISIONS_PATH}}` |
| Updated | {{UPDATED_AT}} |

## 1. Executive summary

<!-- Five bullets for a C-level reader. Plain language, no jargon, no prices.
Every bullet traces to settled or assumed nodes. -->

* **Why change:** {{DRIVERS_SUMMARY}} <!-- from nodes: drivers, constraints -->
* **What we will do:** {{DISPOSITION_SUMMARY}} <!-- from nodes: disposition, scope -->
* **Where it will run:** {{TARGET_PLATFORM_SUMMARY}} <!-- from nodes: compute, database-target, landing-zone -->
* **How we get there:** {{TRANSITION_SUMMARY}} <!-- from nodes: transition-cutover, data-migration -->
* **What is still open:** {{OPEN_ITEMS_SUMMARY}} <!-- assumed or deferred nodes, open challenges, unknowns -->

## 2. Scope and dispositions by component

<!-- from nodes: scope, disposition@<componentId>. One row per component in state. -->

| Component | Current stack (evidence) | Disposition | Target | Decision ids |
|---|---|---|---|---|
| {{COMPONENT_NAME}} (`{{COMPONENT_ID}}`) | {{CURRENT_STACK}} ({{EVIDENCE_LOCATORS}}) | {{DISPOSITION}} | {{TARGET_SUMMARY}} | `disposition@{{COMPONENT_ID}}`, {{OTHER_NODE_IDS}} |

**Out of scope:** {{OUT_OF_SCOPE_OR_NONE}}

## 3. Target technology stack

<!-- Pin versions (major.minor) and give each a support end date from the
runtime facts in the azure-service-catalogue. Never write "latest" or "X+". -->

| Layer | Choice (pinned version) | Decision id | Rationale |
|---|---|---|---|
| Architecture style | {{ARCHITECTURE_STYLE}} | `architecture-style` | {{RATIONALE}} |
| Backend | {{BACKEND_STACK_AND_VERSION}} | `backend-stack` | {{RATIONALE}} |
| Frontend | {{FRONTEND_STACK_AND_VERSION}} | `frontend-stack` | {{RATIONALE}} |
| API and integration style | {{API_STYLE}} | `api-integration-style` | {{RATIONALE}} |
| Data access | {{DATA_ACCESS}} | `data-access` | {{RATIONALE}} |
| Low-code | {{LOW_CODE_DECISION_OR_NOT_APPLICABLE}} | `low-code-option` | {{RATIONALE}} |
| {{OTHER_LAYER}} | {{CHOICE}} | `{{NODE_ID}}` | {{RATIONALE}} |

## 4. Azure bill of materials

<!-- Generate from `grill_state.py services`: only azureServices on settled or
assumed nodes. Never add a service here that is absent from state. No prices,
SKU quotes or cost estimates; posture only, such as "zone-redundant",
"private endpoint only" or "reuse the enterprise instance". -->

| Azure service | Purpose | Replaces legacy (INT / FACT) | Tier and posture (no prices) | Decision ids |
|---|---|---|---|---|
| {{AZURE_SERVICE}} | {{PURPOSE}} | {{INT_OR_FACT_IDS_OR_NEW}} | {{TIER_POSTURE}} | {{NODE_IDS}} |

**Enterprise services reused, not provisioned:** {{SHARED_PLATFORM_REUSE_OR_NONE}} <!-- from nodes: shared-platform-reuse, landing-zone -->

## 5. Target architecture diagram

<!-- Replace placeholders with services from §4 only. Drop nodes that do not
apply, and keep labels quoted. Show on-premises dependencies only when
network-connectivity records hybrid connectivity. -->

```mermaid
flowchart LR
    subgraph USERS["Users and channels"]
        WF["{{WORKFORCE_USERS}}"]
        EXT["{{EXTERNAL_USERS}}"]
        PARTNER["{{PARTNER_SYSTEMS}}"]
    end

    subgraph IDP["Identity"]
        ENTRA["{{WORKFORCE_IDENTITY}}"]
        EXTID["{{EXTERNAL_IDENTITY}}"]
    end

    subgraph AZURE["Azure — {{REGION_PRIMARY}} application landing zone"]
        INGRESS["{{INGRESS_AND_WAF}}"]
        SPA["{{FRONTEND_HOSTING}}"]
        API["{{API_COMPUTE}}"]
        APIM["{{API_GATEWAY}}"]
        JOBS["{{BATCH_COMPUTE}}"]
        MSG["{{MESSAGING}}"]
        DB[("{{DATABASE}}")]
        FILES[("{{FILE_STORAGE}}")]
        RPT["{{REPORTING}}"]
        KV["{{SECRETS}}"]
        MAIL["{{NOTIFICATIONS}}"]
        OBS["{{OBSERVABILITY}}"]
    end

    subgraph ONPREM["On-premises and partner dependencies"]
        HYB["{{HYBRID_CONNECTIVITY}}"]
        LEGACY["{{ON_PREM_DEPENDENCY}}"]
    end

    WF --> ENTRA
    EXT --> EXTID
    WF --> INGRESS
    EXT --> INGRESS
    INGRESS --> SPA
    INGRESS --> API
    PARTNER --> APIM
    APIM --> API
    API --> DB
    API --> FILES
    API --> MSG
    MSG --> JOBS
    JOBS --> DB
    API --> MAIL
    RPT --> DB
    API -. managed identity .-> KV
    JOBS -. managed identity .-> KV
    API -. telemetry .-> OBS
    API --> HYB
    HYB --> LEGACY
```

**Regions:** primary {{REGION_PRIMARY}}; DR {{REGION_DR_OR_NONE}}; zones {{ZONE_POSTURE}} <!-- from nodes: resilience-dr, constraints -->

## 6. Identity and security

<!-- from nodes: workforce-identity, external-identity, authorisation, secrets-keys, security-classification, network-connectivity -->

| Concern | Decision | Decision id | Notes and evidence |
|---|---|---|---|
| Workforce sign-in | {{WORKFORCE_IDENTITY_DECISION}} | `workforce-identity` | {{NOTES}} |
| External users (citizens, customers, partners) | {{EXTERNAL_IDENTITY_DECISION}} | `external-identity` | {{NOTES}} |
| Authorisation (roles and record-level rules) | {{AUTHORISATION_DECISION}} | `authorisation` | {{LEGACY_ROLE_MAPPING}} |
| Secrets, keys and configuration | {{SECRETS_DECISION}} | `secrets-keys` | {{ROTATION_OF_EXPOSED_SECRETS}} |
| Data classification | {{CLASSIFICATION}} | `security-classification` | {{STANDARD_AND_VERSION}} |
| Network exposure | {{PUBLIC_VS_PRIVATE_ENDPOINTS}} | `network-connectivity` | {{DNS_AND_HYBRID_NOTES}} |
| Accessibility | {{ACCESSIBILITY_COMMITMENT}} | `nfr-targets` | {{VERIFICATION_METHOD}} |

## 7. Data and migration

<!-- from nodes: database-target, data-migration, file-storage, records-management, reporting, data-access -->

| Data concern | Current (evidence) | Target | Migration approach | Decision id |
|---|---|---|---|---|
| Relational data | {{CURRENT_DB}} | {{TARGET_DB}} | {{MIGRATION_APPROACH}} | `database-target`, `data-migration` |
| Files and documents | {{CURRENT_FILES}} | {{TARGET_FILES}} | {{MIGRATION_APPROACH}} | `file-storage` |
| Records management | {{CURRENT_RECORDS}} | {{TARGET_RECORDS_SYSTEM}} | {{DISPOSAL_AND_RETENTION}} | `records-management` |
| Reports | {{CURRENT_REPORTS}} | {{TARGET_REPORTING}} | {{FIDELITY_ACCEPTANCE}} | `reporting` |
| {{OTHER_DATA}} | {{CURRENT}} | {{TARGET}} | {{APPROACH}} | `{{NODE_ID}}` |

**Feature gaps to redesign** (for example Agent jobs, CLR, linked servers, Oracle packages or Oracle Text): {{FEATURE_GAPS_OR_NONE}}

**Write ownership during coexistence:** {{WRITE_OWNER_PER_ENTITY_OR_NOT_APPLICABLE}}

## 8. Operations

<!-- from nodes: environments, iac, cicd, observability, resilience-dr, batch-jobs, integration-messaging, cost-posture -->

| Concern | Decision | Decision id | Notes |
|---|---|---|---|
| Environments | {{ENVIRONMENTS}} | `environments` | {{NON_PROD_DATA_POLICY}} |
| Infrastructure as code | {{IAC_TOOL}} | `iac` | {{BASELINE_ALIGNMENT}} |
| CI/CD | {{CICD_TOOL_AND_RELEASE_PATTERN}} | `cicd` | {{SLOTS_OR_REVISIONS}} |
| Observability | {{OBSERVABILITY}} | `observability` | {{AUDIT_TRAIL_SEPARATION}} |
| Resilience and DR | {{DR_PATTERN}} | `resilience-dr` | RPO {{RPO}}; RTO {{RTO}}; {{BACKUP}} |
| Scheduled and batch work | {{BATCH_HOSTING}} | `batch-jobs` | {{SINGLETON_IDEMPOTENCY}} |
| Messaging and integration | {{MESSAGING}} | `integration-messaging` | {{PARTNER_CONTRACTS_RETAINED}} |
| Cost posture | {{COST_POSTURE}} | `cost-posture` | {{BUDGET_OWNER}} |

## 9. Transition and cutover

<!-- from nodes: transition-cutover, data-migration, disposition -->

* **Approach:** {{CUTOVER_APPROACH}} <!-- for example strangler fig by component, phased or big bang -->
* **Sequence:** {{COMPONENT_SEQUENCE}}
* **Coexistence and routing:** {{COEXISTENCE}}
* **Rollback (including reconciliation of writes after cutover):** {{ROLLBACK}}
* **Cutover window and constraints:** {{CUTOVER_WINDOW}}

## 10. Alternatives for comparison

<!-- from nodes: alternatives, rubric → brief targetAlternatives, idealTargetId, rubric.
Mark exactly one row as ideal. componentIds must cover the in-scope components. -->

| Id | Name | Description | Component ids | Ideal |
|---|---|---|---|---|
| `{{ALTERNATIVE_ID}}` | {{ALTERNATIVE_NAME}} | {{ALTERNATIVE_DESCRIPTION}} | {{COMPONENT_IDS}} | {{IDEAL_MARK}} <!-- "✅ ideal" on exactly one row --> |

**Complexity rubric** (`{{RUBRIC_ID}}`; basis: {{RUBRIC_BASIS}}; approval: {{RUBRIC_APPROVAL_STATE}}):

| Points | Description |
|---:|---|
| {{POINTS}} | {{ANCHOR_DESCRIPTION}} |

**Rubric limitations:** {{RUBRIC_LIMITATIONS}} <!-- relative complexity only; not time, cost or effort -->

## 11. Constraints and priorities

<!-- from nodes: constraints, drivers, platform-baselines, nfr-targets → brief constraints and priorities -->

**Priorities (ordered):**

1. {{PRIORITY}}

**Constraints:**

| Constraint | Source (user's words or baseline) | Decision id |
|---|---|---|
| {{CONSTRAINT}} | {{SOURCE}} | `{{NODE_ID}}` |

## 12. Assumptions, unknowns and deferred items

<!-- Assumed and deferred nodes, not-found facts and overridden challenges → brief unknowns -->

| Item | Type | Working position | Reason | Owner | Affects |
|---|---|---|---|---|---|
| {{ITEM}} | {{ASSUMED_DEFERRED_UNKNOWN_OR_OVERRIDDEN}} | {{WORKING_POSITION}} | {{REASON}} | {{OWNER}} | {{NODE_IDS}} |

**Accepted risks from overridden challenges:**

| Challenge | Nodes | Accepted risk | User's words |
|---|---|---|---|
| {{CHALLENGE_ID}} | {{NODE_IDS}} | {{ACCEPTED_RISK}} | "{{USER_WORDS}}" |

## 13. Proposed success criteria

<!-- from nodes: success-criteria, nfr-targets. Thresholds come only from the
user. The baseline is null (write "unknown — owner") when it is not evidenced. -->

| Criterion | Measure | Baseline | Target (user-supplied) | Owner | Source |
|---|---|---|---|---|---|
| {{CRITERION}} | {{MEASURE}} | {{BASELINE_OR_NULL}} | {{TARGET_THRESHOLD}} | {{OWNER}} | "{{USER_WORDS}}" |

## 14. Next steps

The user decides whether and when each step starts. Nothing here is scheduled
or provisioned.

1. **Options assessment:** run the Modernization Architect with the confirmed
   brief ({{CONFIRMED_BRIEF_PATH_OR_PENDING}}) to compare the alternatives in §10.
2. **Code track:** port components through `code-modernization`, using the
   stack in §3. Only when the brief is confirmed.
3. **Azure track:** agree an infrastructure delivery owner to map, author IaC
   and deploy using the services in §4. Only when the brief is confirmed and
   the user separately approves the work.
4. **Close open items:** the owners in §12 resolve their items, then the grill
   resumes from `{{STATE_PATH}}` without re-asking settled questions.

---

This is a decision record of a target architecture elicited from the user and
evidence. It is not an implementation plan, a cost estimate or a compliance
certification. Product facts are dated (as at {{FACTS_AS_AT}}); verify them
before acting.

> Brought to you by LegacyAppMod/Shared
