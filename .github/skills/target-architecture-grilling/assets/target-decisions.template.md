# Target decisions — {{APPLICATION_ID}}

> Generated from `{{STATE_PATH}}`, the source of truth. Regenerate after every
> round; never edit by hand. Facts are observed evidence, recommendations are the
> agent's, decisions are the user's, and assumptions stay open until their owners
> close them.

| Field | Value |
|---|---|
| Application | {{APPLICATION_ID}} |
| Run | `{{RUN_ID}}` |
| State | `{{STATE_PATH}}` (`{{STATE_ID}}`) |
| Status | {{STATE_STATUS}} |
| Rounds | {{ROUND_COUNT}} |
| Design tree | {{TREE_ID}} (`{{TREE_PATH}}`) |
| Evidence package | {{EVIDENCE_PACKAGE_OR_NONE}} |
| Brief | {{BRIEF_PATH_OR_LIMITATION}} |
| Prior state | {{PRIOR_STATE_OR_NONE}} |
| Updated | {{UPDATED_AT}} |

## Progress

| Settled | Assumed | Deferred | Not applicable | Open or asked | Open challenges | Pending facts |
|---:|---:|---:|---:|---:|---:|---:|
| {{SETTLED_COUNT}} | {{ASSUMED_COUNT}} | {{DEFERRED_COUNT}} | {{NOT_APPLICABLE_COUNT}} | {{OPEN_COUNT}} | {{OPEN_CHALLENGE_COUNT}} | {{PENDING_FACT_COUNT}} |

## Settled decisions

| Node | Decision | Provenance (user's words) | Round | Accepted recommendation? | Azure services |
|---|---|---|---:|---|---|
| `{{NODE_ID}}` {{NODE_TITLE}} | {{DECISION_ANSWER}} | "{{DECISION_PROVENANCE}}" | {{DECISION_ROUND}} | {{YES_OR_NO}} | {{AZURE_SERVICES_OR_NONE}} |

## Assumptions

Working assumptions the user could not confirm. Each is an unknown until its owner validates it.

| Node | Working assumption | Reason | Owner | Provenance | Round |
|---|---|---|---|---|---:|
| `{{NODE_ID}}` {{NODE_TITLE}} | {{ASSUMPTION}} | {{REASON}} | {{OWNER}} | "{{DECISION_PROVENANCE}}" | {{DECISION_ROUND}} |

## Deferred

| Node | Reason | Owner | Waiting dependants |
|---|---|---|---|
| `{{NODE_ID}}` {{NODE_TITLE}} | {{REASON}} | {{OWNER}} | {{DEPENDANT_IDS_OR_NONE}} |

## Not applicable

| Node | Reason (evidence) |
|---|---|
| `{{NODE_ID}}` {{NODE_TITLE}} | {{REASON}} |

## Still open

| Node | Status | Waiting on |
|---|---|---|
| `{{NODE_ID}}` {{NODE_TITLE}} | {{OPEN_OR_ASKED}} | {{FRONTIER_OR_DEPENDENCIES_OR_FACTS}} |

## Challenges

| ID | Nodes | Issue | Status | Resolution or accepted risk |
|---|---|---|---|---|
| {{CHALLENGE_ID}} | {{NODE_IDS}} | {{ISSUE}} | {{OPEN_RESOLVED_OR_OVERRIDDEN}} | {{RESOLUTION_OR_PENDING}} |

## Facts

| ID | Statement | Evidence | Status | Source |
|---|---|---|---|---|
| {{FACT_ID}} | {{STATEMENT}} | {{EVIDENCE_LOCATORS}} | {{FOUND_PENDING_OR_NOT_FOUND}} | {{SOURCE}} |

## Change history

| Node | Previous answer | Superseded at | Reason | Current status |
|---|---|---|---|---|
| `{{NODE_ID}}` | {{PREVIOUS_ANSWER}} | {{SUPERSEDED_AT}} | {{SUPERSEDED_REASON}} | {{CURRENT_STATUS}} |

## Rounds

| Round | Asked | Answered | Questions |
|---:|---|---|---|
| {{ROUND_NUMBER}} | {{ASKED_AT}} | {{ANSWERED_AT_OR_PENDING}} | {{NODE_IDS}} |

Write `None.` under any empty section rather than deleting it.

> Brought to you by LegacyAppMod/Shared
