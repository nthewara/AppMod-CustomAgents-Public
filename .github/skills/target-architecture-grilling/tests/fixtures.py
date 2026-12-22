"""Synthetic design-tree and grill-state helpers; not a real application or tree."""

from __future__ import annotations

from typing import Any

Record = dict[str, Any]
TIMESTAMP = "2026-10-27T09:00:00Z"
COMPONENTS = [("web", "Web front end"), ("db", "Database")]


def tree_node(node_id: str, layer: str, depends_on: list[str], **extra: Any) -> Record:
    node: Record = {
        "id": node_id, "title": node_id.replace("-", " ").capitalize(), "layer": layer,
        "dependsOn": depends_on, "perComponent": False, "appliesWhen": "always", "kind": "decision",
        "briefField": None, "producesAzureServices": False, "question": f"Synthetic question for {node_id}?",
    }
    node.update(extra)
    return node


def tree_fixture() -> Record:
    """Tree order deliberately lists an operations node before strategy nodes."""
    return {
        "schemaVersion": "1.0",
        "treeId": "synthetic-tree",
        "nodes": [
            tree_node("scope", "framing", []),
            tree_node("drivers", "framing", [], briefField="priorities"),
            tree_node("constraints", "framing", [], kind="business-fact", briefField="constraints"),
            tree_node("iac", "operations", ["constraints"]),
            tree_node("disposition", "strategy", ["scope", "drivers", "constraints"], perComponent=True,
                      briefField="targetAlternatives"),
            tree_node("component-runtime", "application", ["disposition"], perComponent=True),
            tree_node("landing-zone", "strategy", ["constraints"], producesAzureServices=True),
            tree_node("architecture-style", "application", ["disposition", "drivers"]),
            tree_node("database-target", "data", ["disposition"], producesAzureServices=True),
            tree_node("compute", "platform", ["architecture-style", "component-runtime", "landing-zone"],
                      producesAzureServices=True),
            tree_node("cost-posture", "operations", ["compute", "database-target"], briefField="constraints"),
            tree_node("alternatives", "programme", ["disposition", "compute"], briefField="targetAlternatives"),
        ],
    }


def node(state: Record, node_id: str) -> Record:
    return next(item for item in state["nodes"] if item["id"] == node_id)


def add_round(state: Record, node_ids: list[str], answered: bool = True,
              challenge_ids: list[str] | None = None) -> int:
    number = len(state["rounds"]) + 1
    state["rounds"].append({
        "number": number, "askedAt": TIMESTAMP, "nodeIds": node_ids,
        "answeredAt": TIMESTAMP if answered else None,
    })
    if challenge_ids is not None:
        state["rounds"][-1]["challengeIds"] = challenge_ids
    return number


def recommend(item: Record) -> None:
    """Every asked question carries a recommended answer."""
    if item["recommendation"] is None:
        item["recommendation"] = {
            "answer": f"Synthetic recommendation for {item['id']}", "rationale": "Synthetic", "evidence": [],
        }


def decide(state: Record, node_ids: list[str], status: str = "settled", services: list[str] | None = None,
           decided_at: str = TIMESTAMP) -> None:
    """Record user answers for the given nodes in a new answered round."""
    number = add_round(state, node_ids)
    for node_id in node_ids:
        item = node(state, node_id)
        recommend(item)
        item.update(status=status, azureServices=list(services or []))
        item["decision"] = {
            "answer": f"Synthetic answer for {node_id}", "provenance": "yes" if status == "settled" else "don't know",
            "round": number, "decidedAt": decided_at, "acceptedRecommendation": False,
        }
        if status == "assumed":
            item.update(reason="Synthetic: user did not know", owner="Synthetic owner")


def revise(state: Record, node_id: str, decided_at: str) -> None:
    """Supersede a decision: keep the old one in history and settle again in a new round."""
    item = node(state, node_id)
    item["history"].append(dict(item["decision"], supersededAt=decided_at, supersededReason="Synthetic revision"))
    decide(state, [node_id], decided_at=decided_at)


def park(state: Record, node_id: str, status: str = "deferred") -> None:
    item = node(state, node_id)
    item.update(status=status, reason=f"Synthetic {status} reason")
    if status == "deferred":
        item["owner"] = "Synthetic owner"
