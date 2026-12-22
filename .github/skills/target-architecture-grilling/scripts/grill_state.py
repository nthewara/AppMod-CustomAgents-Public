"""Read-only state helpers for target-architecture grilling runs (stdlib only)."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import logging
from pathlib import Path
import re
import sys
from typing import Any, Callable

LOGGER = logging.getLogger(__name__)
Record = dict[str, Any]

SCHEMA_VERSION = "1.0"
TREE_SCHEMA_VERSION = "1.0"
PACKAGE_TYPE = "target-grill-state"
LAYERS = ("framing", "strategy", "application", "data", "platform", "operations", "programme")
CLOSING_LAYER = LAYERS[-1]
KINDS = {"decision", "business-fact"}
BRIEF_FIELDS = {"constraints", "priorities", "unknowns", "targetAlternatives", "idealTargetId", "rubric"}
NODE_STATUSES = {"open", "asked", "settled", "assumed", "deferred", "not-applicable"}
RESOLVED = {"settled", "assumed", "not-applicable"}
DECIDED = {"settled", "assumed"}
UNANSWERED = {"open", "asked"}
ASKED_OR_DECIDED = {"asked"} | DECIDED
STATE_STATUSES = {"in-progress", "awaiting-confirmation", "confirmed"}
FINAL_STATUSES = {"awaiting-confirmation", "confirmed"}
FACT_STATUSES = {"found", "pending", "not-found"}
CHALLENGE_STATUSES = {"open", "resolved", "overridden"}
TREE_NODE_ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
COMPONENT_ID = re.compile(r"^[A-Za-z0-9._-]+$")
NODE_ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*(@[A-Za-z0-9._-]+)?$")
FACT_ID = re.compile(r"^FACT-\d{3,}$")
CHALLENGE_ID = re.compile(r"^CH-\d{3,}$")
APP_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
SKILLS_PATH = re.compile(r"(?:^|/)\.github/skills/(.+)$")
SKILLS_ROOT = Path(__file__).resolve().parents[2]
ROOT_KEYS = (
    "schemaVersion", "packageType", "id", "applicationId", "status", "createdAt", "updatedAt", "tree",
    "inputs", "preferences", "components", "facts", "nodes", "rounds", "challenges", "confirmation",
)
NODE_KEYS = (
    "id", "title", "layer", "dependsOn", "needsFacts", "kind", "briefField", "status", "recommendation",
    "decision", "reason", "owner", "azureServices", "history",
)
INPUT_PATH_KEYS = ("evidencePackage", "draftBrief", "assessmentRoot", "priorState")


class StateError(Exception):
    """A state or tree problem that prevents a command from producing a result."""


def unique_object(pairs: list[tuple[str, Any]]) -> Record:
    result: Record = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON property: {key}")
        result[key] = value
    return result


def reject_constant(value: str) -> None:
    raise ValueError(f"Non-finite JSON number: {value}")


def read_json(path: Path) -> Record:
    value = json.loads(
        path.read_text(encoding="utf-8-sig"),
        object_pairs_hook=unique_object,
        parse_constant=reject_constant,
    )
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return value


def dump_json(value: Record) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def brief_digest(brief: Record) -> str:
    payload = {key: value for key, value in brief.items() if key not in {"status", "confirmation"}}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def str_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def list_of(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def parse_datetime(value: Any) -> datetime | None:
    """Parse an ISO 8601 date-time with a time zone (a trailing Z means UTC); None otherwise."""
    if not isinstance(value, str) or "T" not in value:
        return None
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def is_datetime(value: Any) -> bool:
    return parse_datetime(value) is not None


def utc_stamp(moment: datetime, compact: bool = False) -> str:
    return moment.strftime("%Y%m%dT%H%M%SZ" if compact else "%Y-%m-%dT%H:%M:%SZ")


def find_cycle(graph: dict[str, list[str]]) -> list[str] | None:
    """Return one dependency cycle as a closed path, or None when the graph is acyclic."""
    colour = {key: 0 for key in graph}
    for start in graph:
        if colour[start]:
            continue
        colour[start] = 1
        path = [start]
        stack = [iter(graph[start])]
        while stack:
            for child in stack[-1]:
                if child not in colour:
                    continue
                if colour[child] == 1:
                    return path[path.index(child):] + [child]
                if colour[child] == 0:
                    colour[child] = 1
                    path.append(child)
                    stack.append(iter(graph[child]))
                    break
            else:
                colour[path.pop()] = 2
                stack.pop()
    return None


def layer_rank(node: Record) -> int:
    layer = node.get("layer")
    return LAYERS.index(layer) if layer in LAYERS else len(LAYERS)


def base_id(node_id: str) -> str:
    return node_id.split("@", 1)[0]


def prerequisite_statuses(node: Record) -> set[str]:
    """Statuses that satisfy a prerequisite; closing-layer nodes proceed past deferred ones."""
    return RESOLVED | {"deferred"} if node.get("layer") == CLOSING_LAYER else RESOLVED


def decision_time(node: Record) -> datetime | None:
    decision = node.get("decision")
    return parse_datetime(decision.get("decidedAt")) if isinstance(decision, dict) else None


def produces_services(node: Record, templates: dict[str, Record] | None = None) -> bool | None:
    """Whether a node may carry Azure services: the tree wins, then the state flag; None when unknown."""
    template = templates.get(base_id(node["id"])) if templates is not None else None
    if template is not None:
        return bool(template.get("producesAzureServices", False))
    value = node.get("producesAzureServices")
    return value if isinstance(value, bool) else None


def tree_errors(tree: Record) -> list[str]:
    errors: list[str] = []
    if tree.get("schemaVersion") != TREE_SCHEMA_VERSION:
        errors.append(f"tree: schemaVersion must be {TREE_SCHEMA_VERSION}")
    if not non_empty_str(tree.get("treeId")):
        errors.append("tree: treeId must be a non-empty string")
    nodes = tree.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        errors.append("tree: nodes must be a non-empty list")
        return errors
    graph: dict[str, list[str]] = {}
    for index, node in enumerate(nodes):
        if not isinstance(node, dict):
            errors.append(f"tree node {index}: expected an object")
            continue
        node_id = node.get("id")
        if not isinstance(node_id, str) or not TREE_NODE_ID.match(node_id):
            errors.append(f"tree node {index}: id must match {TREE_NODE_ID.pattern}")
            continue
        label = f"tree node {node_id}"
        if node_id in graph:
            errors.append(f"{label}: duplicate ID")
            continue
        if not non_empty_str(node.get("title")):
            errors.append(f"{label}: title is required")
        if node.get("layer") not in LAYERS:
            errors.append(f"{label}: layer must be one of {', '.join(LAYERS)}")
        if not str_list(node.get("dependsOn")):
            errors.append(f"{label}: dependsOn must be a list of node IDs")
        if not isinstance(node.get("perComponent", False), bool):
            errors.append(f"{label}: perComponent must be a boolean")
        if node.get("kind", "decision") not in KINDS:
            errors.append(f"{label}: kind must be decision or business-fact")
        if node.get("briefField") is not None and node.get("briefField") not in BRIEF_FIELDS:
            errors.append(f"{label}: unknown briefField {node.get('briefField')!r}")
        if not isinstance(node.get("producesAzureServices", False), bool):
            errors.append(f"{label}: producesAzureServices must be a boolean")
        graph[node_id] = [item for item in list_of(node.get("dependsOn")) if isinstance(item, str)]
    for node_id, dependencies in graph.items():
        for dependency in dependencies:
            if dependency not in graph:
                errors.append(f"tree node {node_id}: unknown dependency {dependency}")
    cycle = find_cycle(graph)
    if cycle:
        errors.append(f"tree: dependency cycle {' -> '.join(cycle)}")
    return errors


def parse_component(value: str) -> tuple[str, str]:
    component_id, separator, name = value.partition("=")
    component_id, name = component_id.strip(), name.strip()
    if not separator or not name:
        raise StateError(f"Component must be id=Name: {value!r}")
    if not COMPONENT_ID.match(component_id):
        raise StateError(f"Component id must match {COMPONENT_ID.pattern}: {component_id!r}")
    return component_id, name


def new_node(template: Record, node_id: str, dependencies: list[str]) -> Record:
    return {
        "id": node_id,
        "title": template["title"],
        "layer": template["layer"],
        "dependsOn": dependencies,
        "needsFacts": [],
        "kind": template.get("kind", "decision"),
        "briefField": template.get("briefField"),
        "producesAzureServices": bool(template.get("producesAzureServices", False)),
        "status": "open",
        "recommendation": None,
        "decision": None,
        "reason": None,
        "owner": None,
        "azureServices": [],
        "history": [],
    }


def instantiate_nodes(tree: Record, component_ids: list[str]) -> list[Record]:
    """Expand per-component templates to `<id>@<componentId>` and rewrite dependencies."""
    templates = tree["nodes"]
    per_component = {node["id"] for node in templates if node.get("perComponent", False)}
    if per_component and not component_ids:
        raise StateError(f"Tree has per-component nodes ({', '.join(sorted(per_component))}); supply --component")

    def expand(dependency: str) -> list[str]:
        if dependency in per_component:
            return [f"{dependency}@{component}" for component in component_ids]
        return [dependency]

    nodes: list[Record] = []
    for template in templates:
        if template["id"] in per_component:
            for component in component_ids:
                dependencies = [
                    f"{item}@{component}" if item in per_component else item for item in template["dependsOn"]
                ]
                nodes.append(new_node(template, f"{template['id']}@{component}", dependencies))
        else:
            dependencies = [instance for item in template["dependsOn"] for instance in expand(item)]
            nodes.append(new_node(template, template["id"], dependencies))
    return nodes


def build_state(tree: Record, tree_path: str, app: str, components: list[tuple[str, str]],
                now: datetime | None = None) -> Record:
    errors = tree_errors(tree)
    if errors:
        raise StateError("; ".join(errors))
    if not APP_ID.match(app):
        raise StateError(f"Application slug must match {APP_ID.pattern}: {app!r}")
    component_ids = [component_id for component_id, _ in components]
    duplicates = sorted({item for item in component_ids if component_ids.count(item) > 1})
    if duplicates:
        raise StateError(f"Duplicate component IDs: {', '.join(duplicates)}")
    moment = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).replace(microsecond=0)
    return {
        "schemaVersion": SCHEMA_VERSION,
        "packageType": PACKAGE_TYPE,
        "id": f"grill-{app}-{utc_stamp(moment, compact=True)}",
        "applicationId": app,
        "status": "in-progress",
        "createdAt": utc_stamp(moment),
        "updatedAt": utc_stamp(moment),
        "tree": {"treeId": tree["treeId"], "path": tree_path},
        "inputs": {
            "evidencePackage": None, "draftBrief": None, "assessmentRoot": None,
            "sourceRoots": [], "priorState": None,
        },
        "preferences": {"maxQuestionsPerRound": None},
        "components": [{"id": component_id, "name": name, "evidence": []} for component_id, name in components],
        "facts": [],
        "nodes": instantiate_nodes(tree, component_ids),
        "rounds": [],
        "challenges": [],
        "confirmation": None,
    }


def records(state: Record, key: str, errors: list[str]) -> list[Record]:
    value = state.get(key)
    if not isinstance(value, list):
        errors.append(f"{key} must be a list")
        return []
    result = []
    for index, item in enumerate(value):
        if isinstance(item, dict):
            result.append(item)
        else:
            errors.append(f"{key}[{index}]: expected an object")
    return result


def check_header(state: Record, errors: list[str]) -> None:
    for key in ROOT_KEYS:
        if key not in state:
            errors.append(f"missing required key: {key}")
    if state.get("schemaVersion") != SCHEMA_VERSION:
        errors.append(f"schemaVersion must be {SCHEMA_VERSION}")
    if state.get("packageType") != PACKAGE_TYPE:
        errors.append(f"packageType must be {PACKAGE_TYPE}")
    for key in ("id", "applicationId"):
        if not non_empty_str(state.get(key)):
            errors.append(f"{key} must be a non-empty string")
    if state.get("status") not in STATE_STATUSES:
        errors.append(f"status must be one of {', '.join(sorted(STATE_STATUSES))}")
    for key in ("createdAt", "updatedAt"):
        if not is_datetime(state.get(key)):
            errors.append(f"{key} must be an ISO 8601 date-time with a time zone")
    tree = state.get("tree")
    if not isinstance(tree, dict) or not non_empty_str(tree.get("treeId")) or not non_empty_str(tree.get("path")):
        errors.append("tree must have non-empty treeId and path")
    inputs = state.get("inputs")
    if not isinstance(inputs, dict):
        errors.append("inputs must be an object")
    else:
        for key in INPUT_PATH_KEYS:
            if key not in inputs or not (inputs[key] is None or non_empty_str(inputs[key])):
                errors.append(f"inputs.{key} must be a path string or null")
        if not str_list(inputs.get("sourceRoots")):
            errors.append("inputs.sourceRoots must be a list of paths")
    preferences = state.get("preferences")
    limit = preferences.get("maxQuestionsPerRound") if isinstance(preferences, dict) else 0
    if not isinstance(preferences, dict) or not (limit is None or (is_int(limit) and limit >= 1)):
        errors.append("preferences.maxQuestionsPerRound must be null or a positive integer")


def check_components(state: Record, errors: list[str]) -> set[str]:
    seen: set[str] = set()
    for index, component in enumerate(records(state, "components", errors)):
        component_id = component.get("id")
        if not isinstance(component_id, str) or not COMPONENT_ID.match(component_id):
            errors.append(f"components[{index}]: id must match {COMPONENT_ID.pattern}")
            continue
        if component_id in seen:
            errors.append(f"component {component_id}: duplicate ID")
        seen.add(component_id)
        if not non_empty_str(component.get("name")):
            errors.append(f"component {component_id}: name is required")
        if not str_list(component.get("evidence")):
            errors.append(f"component {component_id}: evidence must be a list of locators")
    return seen


def check_facts(state: Record, errors: list[str]) -> dict[str, Record]:
    facts: dict[str, Record] = {}
    for index, fact in enumerate(records(state, "facts", errors)):
        fact_id = fact.get("id")
        if not isinstance(fact_id, str) or not FACT_ID.match(fact_id):
            errors.append(f"facts[{index}]: id must match FACT-###")
            continue
        if fact_id in facts:
            errors.append(f"fact {fact_id}: duplicate ID")
            continue
        facts[fact_id] = fact
        if not non_empty_str(fact.get("statement")):
            errors.append(f"fact {fact_id}: statement is required")
        if not str_list(fact.get("evidence")):
            errors.append(f"fact {fact_id}: evidence must be a list of locators")
        if fact.get("status") not in FACT_STATUSES:
            errors.append(f"fact {fact_id}: status must be found, pending or not-found")
        elif fact["status"] == "found" and not list_of(fact.get("evidence")):
            errors.append(f"fact {fact_id}: a found fact needs at least one evidence locator")
        if fact.get("source") is not None and not isinstance(fact.get("source"), str):
            errors.append(f"fact {fact_id}: source must be a string or null")
    return facts


def check_rounds(state: Record, errors: list[str]) -> list[Record]:
    rounds = records(state, "rounds", errors)
    for position, item in enumerate(rounds, start=1):
        if item.get("number") != position or not is_int(item.get("number")):
            errors.append(f"round {position}: numbers must run 1..n in order")
        if not is_datetime(item.get("askedAt")):
            errors.append(f"round {position}: askedAt must be a date-time")
        if item.get("answeredAt") is not None and not is_datetime(item.get("answeredAt")):
            errors.append(f"round {position}: answeredAt must be a date-time or null")
        node_ids = item.get("nodeIds")
        challenge_ids = [] if item.get("challengeIds") is None else item["challengeIds"]
        if not str_list(node_ids):
            errors.append(f"round {position}: nodeIds must be a list of node IDs")
        if not str_list(challenge_ids):
            errors.append(f"round {position}: challengeIds must be a list of challenge IDs")
        if str_list(node_ids) and str_list(challenge_ids) and not node_ids and not challenge_ids:
            errors.append(f"round {position}: needs a non-empty nodeIds or challengeIds list")
    return rounds


def round_covers(round_record: Record, node_id: str, challenges: dict[str, Record]) -> bool:
    """A round asks a node directly through nodeIds or through one of its challenges."""
    if node_id in list_of(round_record.get("nodeIds")):
        return True
    return any(
        isinstance(challenge_id, str) and node_id in list_of(challenges.get(challenge_id, {}).get("nodeIds"))
        for challenge_id in list_of(round_record.get("challengeIds"))
    )


def check_round_references(rounds: list[Record], nodes: dict[str, Record], challenges: dict[str, Record],
                           errors: list[str]) -> None:
    for item in rounds:
        for node_id in list_of(item.get("nodeIds")):
            if isinstance(node_id, str) and node_id not in nodes:
                errors.append(f"round {item.get('number')}: unknown node {node_id}")
        for challenge_id in list_of(item.get("challengeIds")):
            if isinstance(challenge_id, str) and challenge_id not in challenges:
                errors.append(f"round {item.get('number')}: unknown challenge {challenge_id}")


def check_decision(node: Record, label: str, round_numbers: set[int], errors: list[str]) -> None:
    decision = node.get("decision")
    if not isinstance(decision, dict):
        errors.append(f"{label}: {node.get('status')} nodes require a decision object")
        return
    if not non_empty_str(decision.get("answer")):
        errors.append(f"{label}: decision.answer is required")
    if not non_empty_str(decision.get("provenance")):
        errors.append(f"{label}: decision.provenance (the user's words) is required")
    if not is_int(decision.get("round")) or decision.get("round") not in round_numbers:
        errors.append(f"{label}: decision.round must reference a recorded round")
    if not is_datetime(decision.get("decidedAt")):
        errors.append(f"{label}: decision.decidedAt must be a date-time")
    accepted = decision.get("acceptedRecommendation")
    if not isinstance(accepted, bool):
        errors.append(f"{label}: decision.acceptedRecommendation must be a boolean")
    elif accepted and node.get("recommendation") is None:
        errors.append(f"{label}: acceptedRecommendation is true but no recommendation was recorded")


def check_node(node: Record, label: str, components: set[str], facts: dict[str, Record],
               round_numbers: set[int], errors: list[str]) -> None:
    for key in NODE_KEYS:
        if key not in node:
            errors.append(f"{label}: missing required key {key}")
    node_id = node["id"]
    if "@" in node_id and node_id.split("@", 1)[1] not in components:
        errors.append(f"{label}: unknown component {node_id.split('@', 1)[1]}")
    if not non_empty_str(node.get("title")):
        errors.append(f"{label}: title is required")
    if node.get("layer") not in LAYERS:
        errors.append(f"{label}: layer must be one of {', '.join(LAYERS)}")
    if node.get("kind") not in KINDS:
        errors.append(f"{label}: kind must be decision or business-fact")
    if node.get("briefField") is not None and node.get("briefField") not in BRIEF_FIELDS:
        errors.append(f"{label}: unknown briefField {node.get('briefField')!r}")
    for key in ("dependsOn", "needsFacts", "azureServices"):
        if not str_list(node.get(key)):
            errors.append(f"{label}: {key} must be a list of strings")
    if "producesAzureServices" in node and not isinstance(node["producesAzureServices"], bool):
        errors.append(f"{label}: producesAzureServices must be a boolean")
    status = node.get("status")
    if status not in NODE_STATUSES:
        errors.append(f"{label}: status must be one of {', '.join(sorted(NODE_STATUSES))}")
    recommendation = node.get("recommendation")
    if recommendation is None and status in ASKED_OR_DECIDED:
        errors.append(f"{label}: {status} nodes require a recommendation; every question carries a recommended answer")
    elif recommendation is not None:
        if (not isinstance(recommendation, dict) or not non_empty_str(recommendation.get("answer"))
                or not isinstance(recommendation.get("rationale"), str) or not str_list(recommendation.get("evidence"))):
            errors.append(f"{label}: recommendation needs answer, rationale and evidence list")
        else:
            for reference in recommendation["evidence"]:
                if FACT_ID.match(reference) and reference not in facts:
                    errors.append(f"{label}: recommendation cites unknown fact {reference}")
    if status in DECIDED:
        check_decision(node, label, round_numbers, errors)
    elif node.get("decision") is not None:
        errors.append(f"{label}: decision must be null unless settled/assumed; move prior decisions to history")
    for key, required in (("reason", {"assumed", "deferred", "not-applicable"}), ("owner", {"assumed", "deferred"})):
        value = node.get(key)
        if status in required and not non_empty_str(value):
            errors.append(f"{label}: {status} nodes require a non-empty {key}")
        elif value is not None and not isinstance(value, str):
            errors.append(f"{label}: {key} must be a string or null")
    services = list_of(node.get("azureServices"))
    if services and status not in DECIDED:
        errors.append(f"{label}: azureServices are only allowed on settled or assumed nodes")
    if any(not non_empty_str(service) for service in services) or len(services) != len(set(services)):
        errors.append(f"{label}: azureServices must be unique non-empty names")
    for fact_id in list_of(node.get("needsFacts")):
        if fact_id not in facts:
            errors.append(f"{label}: unknown fact {fact_id}")
    history = node.get("history")
    if not isinstance(history, list) or any(
        not isinstance(entry, dict) or not non_empty_str(entry.get("answer"))
        or not non_empty_str(entry.get("supersededReason")) for entry in history
    ):
        errors.append(f"{label}: history entries need the prior answer and a supersededReason")


def check_challenges(state: Record, nodes: dict[str, Record], round_numbers: set[int],
                     errors: list[str]) -> list[Record]:
    seen: set[str] = set()
    challenges = records(state, "challenges", errors)
    for index, challenge in enumerate(challenges):
        challenge_id = challenge.get("id")
        if not isinstance(challenge_id, str) or not CHALLENGE_ID.match(challenge_id):
            errors.append(f"challenges[{index}]: id must match CH-###")
            continue
        if challenge_id in seen:
            errors.append(f"challenge {challenge_id}: duplicate ID")
        seen.add(challenge_id)
        node_ids = challenge.get("nodeIds")
        if not str_list(node_ids) or not node_ids:
            errors.append(f"challenge {challenge_id}: nodeIds must be a non-empty list")
        else:
            for node_id in node_ids:
                if node_id not in nodes:
                    errors.append(f"challenge {challenge_id}: unknown node {node_id}")
        if not non_empty_str(challenge.get("issue")):
            errors.append(f"challenge {challenge_id}: issue is required")
        status = challenge.get("status")
        if status not in CHALLENGE_STATUSES:
            errors.append(f"challenge {challenge_id}: status must be open, resolved or overridden")
        elif status == "open" and challenge.get("resolution") is not None:
            errors.append(f"challenge {challenge_id}: open challenges have a null resolution")
        elif status != "open" and not non_empty_str(challenge.get("resolution")):
            errors.append(f"challenge {challenge_id}: {status} challenges need a resolution")
        for key in ("raisedRound", "resolvedRound"):
            value = challenge.get(key)
            if value is not None and (not is_int(value) or value not in round_numbers):
                errors.append(f"challenge {challenge_id}: {key} must reference a recorded round")
    return challenges


def check_provenance(nodes: dict[str, Record], rounds: list[Record], challenges: dict[str, Record],
                     errors: list[str]) -> None:
    """A decision belongs to an answered round that asked the node, directly or through a challenge."""
    by_number = {item["number"]: item for item in rounds if is_int(item.get("number"))}
    for node_id, node in nodes.items():
        decision = node.get("decision")
        if node.get("status") not in DECIDED or not isinstance(decision, dict):
            continue
        number = decision.get("round")
        round_record = by_number.get(number) if is_int(number) else None
        if round_record is None:
            continue
        if round_record.get("answeredAt") is None:
            errors.append(f"node {node_id}: decision.round {number} has no answeredAt")
        if not round_covers(round_record, node_id, challenges):
            errors.append(f"node {node_id}: decision.round {number} did not ask this node "
                          "(not in its nodeIds or its challenges' nodeIds)")


def check_readiness(nodes: dict[str, Record], errors: list[str], warnings: list[str]) -> None:
    """Asked or decided nodes need resolved prerequisites; warn when a prerequisite was revised later."""
    for node_id, node in nodes.items():
        status = node.get("status")
        if status not in ASKED_OR_DECIDED:
            continue
        allowed = prerequisite_statuses(node)
        decided_at = decision_time(node)
        for dependency in list_of(node.get("dependsOn")):
            prerequisite = nodes.get(dependency) if isinstance(dependency, str) else None
            if prerequisite is None:
                continue
            if prerequisite.get("status") not in allowed:
                errors.append(f"node {node_id}: {status} but prerequisite {dependency} is {prerequisite.get('status')}")
                continue
            revised_at = decision_time(prerequisite)
            if (list_of(prerequisite.get("history")) and decided_at is not None and revised_at is not None
                    and revised_at > decided_at):
                warnings.append(f"{dependency} was revised after {node_id} was decided; "
                                f"confirm {node_id} was reviewed (run dependants)")


def check_service_producers(nodes: dict[str, Record], tree: Record | None, errors: list[str]) -> None:
    templates = {template["id"]: template for template in tree["nodes"]} if tree is not None else None
    for node_id, node in nodes.items():
        if list_of(node.get("azureServices")) and produces_services(node, templates) is False:
            errors.append(f"node {node_id}: azureServices recorded but the node does not produce Azure services "
                          "(producesAzureServices is false)")


def check_lifecycle(state: Record, nodes: dict[str, Record], facts: dict[str, Record],
                    challenges: list[Record], errors: list[str]) -> None:
    status = state.get("status")
    if status in FINAL_STATUSES:
        unanswered = [node_id for node_id, node in nodes.items() if node.get("status") in UNANSWERED]
        if unanswered:
            errors.append(f"status {status} requires no open/asked nodes: {', '.join(unanswered)}")
        open_challenges = [item.get("id", "?") for item in challenges if item.get("status") == "open"]
        if open_challenges:
            errors.append(f"status {status} requires no open challenges: {', '.join(map(str, open_challenges))}")
        pending = [fact_id for fact_id, fact in facts.items() if fact.get("status") == "pending"]
        if pending:
            errors.append(f"status {status} requires no pending facts: {', '.join(pending)}")
    confirmation = state.get("confirmation")
    if status == "confirmed":
        if not isinstance(confirmation, dict):
            errors.append("confirmed status requires a confirmation object")
        else:
            if not non_empty_str(confirmation.get("provenance")):
                errors.append("confirmation.provenance must hold the user's verbatim words")
            if not is_datetime(confirmation.get("confirmedAt")):
                errors.append("confirmation.confirmedAt must be a date-time")
    elif confirmation is not None:
        errors.append("confirmation must be null until status is confirmed")


def check_tree_coverage(state: Record, tree: Record, errors: list[str]) -> list[str]:
    """Every state node comes from the tree, every per-component template covers every component, and
    shared tree nodes are pruned rather than removed (a warning while in progress, an error once final)."""
    node_ids = [node["id"] for node in records(state, "nodes", []) if isinstance(node.get("id"), str)]
    template_ids = {template["id"] for template in tree["nodes"]}
    for node_id in node_ids:
        if base_id(node_id) not in template_ids:
            errors.append(f"node {node_id}: {base_id(node_id)} is not a node of design tree {tree['treeId']}")
    present = set(node_ids)
    components = [item.get("id") for item in records(state, "components", []) if isinstance(item.get("id"), str)]
    missing_shared: list[str] = []
    for template in tree["nodes"]:
        if template.get("perComponent", False):
            for component in components:
                if f"{template['id']}@{component}" not in present:
                    errors.append(f"per-component node {template['id']} is not instantiated for component {component}")
        elif template["id"] not in present:
            missing_shared.append(template["id"])
    if not missing_shared:
        return []
    absent = f"absent from state (prune with not-applicable rather than removing): {', '.join(missing_shared)}"
    status = state.get("status")
    if status in FINAL_STATUSES:
        errors.append(f"status {status}: tree nodes {absent}")
        return []
    return [f"Tree nodes {absent}"]


def check_state(state: Record, tree: Record | None = None, warnings: list[str] | None = None) -> list[str]:
    errors: list[str] = []
    check_header(state, errors)
    components = check_components(state, errors)
    facts = check_facts(state, errors)
    rounds = check_rounds(state, errors)
    round_numbers = {item["number"] for item in rounds if is_int(item.get("number"))}
    nodes: dict[str, Record] = {}
    for index, node in enumerate(records(state, "nodes", errors)):
        node_id = node.get("id")
        if not isinstance(node_id, str) or not NODE_ID.match(node_id):
            errors.append(f"nodes[{index}]: id must match {NODE_ID.pattern}")
            continue
        if node_id in nodes:
            errors.append(f"node {node_id}: duplicate ID")
            continue
        nodes[node_id] = node
        check_node(node, f"node {node_id}", components, facts, round_numbers, errors)
    if not nodes:
        errors.append("nodes must contain at least one node")
    graph: dict[str, list[str]] = {}
    for node_id, node in nodes.items():
        graph[node_id] = [item for item in list_of(node.get("dependsOn")) if isinstance(item, str)]
        for dependency in graph[node_id]:
            if dependency not in nodes:
                errors.append(f"node {node_id}: unknown dependency {dependency}")
    cycle = find_cycle(graph)
    if cycle:
        errors.append(f"dependency cycle {' -> '.join(cycle)}")
    challenges = check_challenges(state, nodes, round_numbers, errors)
    challenge_index = {item["id"]: item for item in challenges if isinstance(item.get("id"), str)}
    check_round_references(rounds, nodes, challenge_index, errors)
    asked = [node_id for node_id, node in nodes.items() if node.get("status") == "asked"]
    if asked:
        latest = rounds[-1] if rounds else None
        for node_id in asked:
            if latest is None or not round_covers(latest, node_id, challenge_index):
                errors.append(f"node {node_id}: asked nodes must belong to the latest round")
        if latest is not None and latest.get("answeredAt") is not None:
            errors.append("latest round is answered but still has asked nodes; reopen unanswered nodes")
    check_provenance(nodes, rounds, challenge_index, errors)
    found_warnings: list[str] = []
    check_readiness(nodes, errors, found_warnings)
    check_lifecycle(state, nodes, facts, challenges, errors)
    if tree is not None:
        found_warnings.extend(check_tree_coverage(state, tree, errors))
    check_service_producers(nodes, tree, errors)
    if warnings is not None:
        warnings.extend(found_warnings)
    return errors


def tree_candidates(recorded: str) -> list[Path]:
    """The recorded path (absolute, else cwd-relative), then its .github/skills/ tail under this skills root."""
    normalised = recorded.replace("\\", "/")
    path = Path(normalised)
    candidates = [path if path.is_absolute() else Path.cwd() / path]
    match = SKILLS_PATH.search(normalised)
    if match and ".." not in Path(match.group(1)).parts:
        candidates.append(SKILLS_ROOT / match.group(1))
    return candidates


def locate_tree(state: Record, override: Path | None) -> tuple[Record | None, list[str]]:
    """Find the design tree for coverage checks; any problem degrades to a warning."""
    reference = state.get("tree") if isinstance(state.get("tree"), dict) else {}
    skipped = "tree coverage checks skipped"
    if override is not None:
        found: Path | None = override
    else:
        value = reference.get("path")
        if not non_empty_str(value):
            return None, [f"State has no tree path; {skipped}"]
        candidates = tree_candidates(value)
        found = next((candidate for candidate in candidates if candidate.suffix == ".json" and candidate.is_file()), None)
        if found is None:
            tried = ", ".join(str(candidate) for candidate in candidates)
            return None, [f"Design tree not found at {value} (tried {tried}); {skipped}"]
    try:
        tree = read_json(found)
    except (OSError, ValueError) as error:
        return None, [f"Design tree unreadable ({error}); {skipped}"]
    problems = tree_errors(tree)
    if problems:
        return None, [f"Design tree {found} is invalid ({'; '.join(problems[:3])}); {skipped}"]
    if tree.get("treeId") != reference.get("treeId"):
        return None, [f"Design tree id {tree.get('treeId')} does not match state tree {reference.get('treeId')}; {skipped}"]
    return tree, []


def node_index(state: Record) -> dict[str, Record]:
    nodes = state.get("nodes")
    if not isinstance(nodes, list):
        raise StateError("State nodes must be a list; run check")
    index: dict[str, Record] = {}
    for node in nodes:
        if isinstance(node, dict) and isinstance(node.get("id"), str) and node["id"] not in index:
            index[node["id"]] = node
    return index


def ordering(nodes: dict[str, Record]) -> Callable[[str], tuple[int, int]]:
    position = {node_id: index for index, node_id in enumerate(nodes)}
    return lambda node_id: (layer_rank(nodes[node_id]), position[node_id])


def compute_frontier(state: Record, limit: int | None = None) -> Record:
    nodes = node_index(state)
    facts = {
        fact["id"]: fact for fact in list_of(state.get("facts"))
        if isinstance(fact, dict) and isinstance(fact.get("id"), str)
    }
    memo: dict[str, list[str]] = {}

    def deferred_ancestors(node_id: str, trail: frozenset[str]) -> list[str]:
        """Deferred nodes blocking this one; closing-layer nodes are not blocked by direct deferrals."""
        if node_id in memo:
            return memo[node_id]
        tolerates_deferral = "deferred" in prerequisite_statuses(nodes[node_id])
        found: set[str] = set()
        for dependency in list_of(nodes[node_id].get("dependsOn")):
            status = nodes.get(dependency, {}).get("status")
            if status == "deferred":
                if not tolerates_deferral:
                    found.add(dependency)
            elif status in UNANSWERED and dependency not in trail:
                found.update(deferred_ancestors(dependency, trail | {dependency}))
        memo[node_id] = sorted(found)
        return memo[node_id]

    ready: list[str] = []
    blocked: list[Record] = []
    waiting: list[Record] = []
    for node_id, node in nodes.items():
        if node.get("status") != "open":
            continue
        deferred = deferred_ancestors(node_id, frozenset({node_id}))
        if deferred:
            blocked.append({"id": node_id, "deferred": deferred})
            continue
        allowed = prerequisite_statuses(node)
        if not all(nodes.get(item, {}).get("status") in allowed for item in list_of(node.get("dependsOn"))):
            continue
        pending = [item for item in list_of(node.get("needsFacts")) if facts.get(item, {}).get("status") == "pending"]
        if pending:
            waiting.append({"id": node_id, "facts": pending})
            continue
        ready.append(node_id)
    key = ordering(nodes)
    ready.sort(key=key)
    preferences = state.get("preferences") if isinstance(state.get("preferences"), dict) else {}
    preferred = preferences.get("maxQuestionsPerRound")
    if limit is None and is_int(preferred) and preferred >= 1:
        limit = preferred
    selected = ready[:limit] if limit else ready
    return {
        "frontier": [
            {"id": node_id, "title": nodes[node_id].get("title"), "layer": nodes[node_id].get("layer"),
             "kind": nodes[node_id].get("kind")}
            for node_id in selected
        ],
        "frontierTotal": len(ready),
        "asked": sorted((node_id for node_id, node in nodes.items() if node.get("status") == "asked"), key=key),
        "blockedByDeferral": sorted(blocked, key=lambda item: key(item["id"])),
        "waitingOnFacts": sorted(waiting, key=lambda item: key(item["id"])),
        "done": not any(node.get("status") in UNANSWERED for node in nodes.values()),
    }


def transitive_dependants(state: Record, node_id: str) -> list[str]:
    nodes = node_index(state)
    if node_id not in nodes:
        raise StateError(f"Unknown node: {node_id}")
    reverse: dict[str, list[str]] = {key: [] for key in nodes}
    for key, node in nodes.items():
        for dependency in list_of(node.get("dependsOn")):
            if dependency in reverse:
                reverse[dependency].append(key)
    seen: set[str] = set()
    queue = [node_id]
    while queue:
        for child in reverse[queue.pop()]:
            if child != node_id and child not in seen:
                seen.add(child)
                queue.append(child)
    return sorted(seen, key=ordering(nodes))


def aggregate_services(state: Record, skipped: list[str] | None = None) -> dict[str, list[str]]:
    """Map services to settled/assumed nodes; nodes flagged producesAzureServices false go to `skipped`."""
    services: dict[str, set[str]] = {}
    for node_id, node in node_index(state).items():
        if node.get("status") not in DECIDED:
            continue
        names = [service.strip() for service in list_of(node.get("azureServices")) if non_empty_str(service)]
        if names and produces_services(node) is False:
            if skipped is not None:
                skipped.append(node_id)
            continue
        for name in names:
            services.setdefault(name, set()).add(node_id)
    return {name: sorted(services[name]) for name in sorted(services, key=lambda item: (item.casefold(), item))}


def warn_if_invalid(state: Record) -> None:
    errors = check_state(state)
    if errors:
        LOGGER.warning("State has %d integrity error(s); run check before relying on this output.", len(errors))


def command_init(args: argparse.Namespace) -> int:
    tree = read_json(Path(args.tree))
    errors = tree_errors(tree)
    if errors:
        for error in errors:
            LOGGER.error("%s", error)
        return 1
    components = [parse_component(value) for value in args.component]
    state = build_state(tree, args.tree, args.app, components)
    problems = check_state(state)
    if problems:
        raise StateError(f"Initialised state failed integrity checks: {'; '.join(problems)}")
    if args.out.exists():
        LOGGER.error("Refusing to overwrite existing %s; use a new run directory", args.out)
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(dump_json(state))
    instances = sum(1 for node in state["nodes"] if "@" in node["id"])
    LOGGER.info("Initialised %s: %d nodes (%d per-component instances) -> %s",
                state["id"], len(state["nodes"]), instances, args.out)
    return 0


def command_frontier(args: argparse.Namespace) -> int:
    state = read_json(args.state)
    warn_if_invalid(state)
    result = compute_frontier(state, args.max)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    shown, total = len(result["frontier"]), result["frontierTotal"]
    print(f"Frontier: {total} ready" + (f" (showing {shown})" if shown != total else "") + ", layer order")
    for number, item in enumerate(result["frontier"], start=1):
        print(f"  {number}. {item['id']} [{item['layer']}] {item['title']} ({item['kind']})")
    if result["asked"]:
        print(f"Asked, awaiting answers: {', '.join(result['asked'])}")
    print("Waiting on pending facts:" + ("" if result["waitingOnFacts"] else " none"))
    for item in result["waitingOnFacts"]:
        print(f"  - {item['id']} ({', '.join(item['facts'])})")
    print("Blocked by deferral:" + ("" if result["blockedByDeferral"] else " none"))
    for item in result["blockedByDeferral"]:
        print(f"  - {item['id']} (deferred: {', '.join(item['deferred'])})")
    print(f"Done: {'yes' if result['done'] else 'no'}")
    return 0


def command_check(args: argparse.Namespace) -> int:
    state = read_json(args.state)
    tree, warnings = locate_tree(state, args.tree)
    errors = check_state(state, tree, warnings)
    for warning in warnings:
        LOGGER.warning("%s", warning)
    for error in errors:
        LOGGER.error("%s", error)
    if errors:
        return 1
    nodes = node_index(state)
    unanswered = sum(1 for node in nodes.values() if node.get("status") in UNANSWERED)
    LOGGER.info("Grill state checks passed: %d nodes, %d open/asked, status %s.",
                len(nodes), unanswered, state.get("status"))
    LOGGER.info("Decision quality, evidence truth and genuine consent require manual review.")
    return 0


def command_dependants(args: argparse.Namespace) -> int:
    state = read_json(args.state)
    warn_if_invalid(state)
    dependants = transitive_dependants(state, args.node)
    nodes = node_index(state)
    if not dependants:
        print(f"No dependants of {args.node}")
    for node_id in dependants:
        node = nodes[node_id]
        print(f"{node_id}\t{node.get('status')}\t{node.get('layer')}\t{node.get('title')}")
    return 0


def command_services(args: argparse.Namespace) -> int:
    state = read_json(args.state)
    warn_if_invalid(state)
    skipped: list[str] = []
    services = aggregate_services(state, skipped)
    if skipped:
        LOGGER.warning("Ignored Azure services on nodes that do not produce Azure services: %s", ", ".join(skipped))
    if args.json:
        print(json.dumps(services, indent=2, ensure_ascii=False))
        return 0
    if not services:
        print("No Azure services recorded on settled or assumed nodes")
    nodes = node_index(state)
    for name, node_ids in services.items():
        labels = [f"{node_id} (assumed)" if nodes[node_id].get("status") == "assumed" else node_id for node_id in node_ids]
        print(f"{name}: {', '.join(labels)}")
    return 0


def command_digest(args: argparse.Namespace) -> int:
    brief = read_json(args.brief)
    if brief.get("packageType") != "assessment-brief":
        raise ValueError("digest requires an assessment brief")
    print(brief_digest(brief))
    return 0


def positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="Instantiate a grill state from a design tree")
    init.add_argument("--tree", required=True, help="Design tree JSON; recorded in the state as passed")
    init.add_argument("--app", required=True, help="Application slug")
    init.add_argument("--component", action="append", default=[], metavar="ID=NAME")
    init.add_argument("--out", required=True, type=Path)
    init.set_defaults(handler=command_init)
    deferral_rule = (f"A deferred prerequisite blocks its dependants (blockedByDeferral), except nodes in the "
                     f"closing {CLOSING_LAYER!r} layer, which proceed and carry the deferral as an unknown.")
    frontier = commands.add_parser(
        "frontier", help=f"List open decisions whose prerequisites are resolved; deferral blocks except in {CLOSING_LAYER}",
        description=f"List open decisions whose prerequisites are settled, assumed or not-applicable. {deferral_rule}",
    )
    frontier.add_argument("state", type=Path)
    frontier.add_argument("--max", type=positive_int)
    frontier.add_argument("--json", action="store_true")
    frontier.set_defaults(handler=command_frontier)
    check = commands.add_parser("check", help="Validate grill state integrity")
    check.add_argument("state", type=Path)
    check.add_argument("--tree", type=Path, help="Override the tree path recorded in the state")
    check.set_defaults(handler=command_check)
    dependants = commands.add_parser("dependants", help="List transitive dependants of a node")
    dependants.add_argument("state", type=Path)
    dependants.add_argument("node")
    dependants.set_defaults(handler=command_dependants)
    services = commands.add_parser("services", help="Aggregate Azure services from settled/assumed nodes")
    services.add_argument("state", type=Path)
    services.add_argument("--json", action="store_true")
    services.set_defaults(handler=command_services)
    digest = commands.add_parser("digest", help="Print the canonical assessment-brief content digest")
    digest.add_argument("brief", type=Path)
    digest.set_defaults(handler=command_digest)
    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = create_parser().parse_args(argv)
    try:
        return args.handler(args)
    except StateError as error:
        LOGGER.error("%s", error)
        return 1
    except (OSError, ValueError) as error:
        LOGGER.error("%s", error)
        return 2
    except KeyboardInterrupt:
        LOGGER.error("Interrupted")
        return 130


if __name__ == "__main__":
    sys.exit(main())
