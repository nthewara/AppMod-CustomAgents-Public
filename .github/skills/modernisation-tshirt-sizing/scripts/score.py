#!/usr/bin/env python3
"""Score provisional relative modernisation work, without predicting time or tokens.

Example:
    python score.py C:\\workspace\\Assessments\\sizing\\app\\option\\run\\input.json --workspace C:\\workspace --output C:\\workspace\\Assessments\\sizing\\app\\option\\run\\result.json
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
import logging
from pathlib import Path
import re
import sys

ANCHORS = {0, 1, 2, 3, 5, 8, 13}
BANDS = ((8, "S"), (21, "M"), (55, "L"), (144, "XL"))
DEPTHS = ("Shallow", "Moderate", "Deep")
DISPOSITIONS = {
    "Rehost", "Replatform", "Refactor", "Rebuild", "Retire", "Retain",
    "Re-architect",
}
ARCHETYPES = {
    "behaviour": "Behaviour-led", "contracts": "Contract-led",
    "entities": "Data-led", "integrations": "Integration-led",
    "dependencies": "Dependency-led", "security": "Assurance-led",
    "platform": "Platform-led",
}
ROLES = {"catalogue", "current-state", "target-state", "loc", "decision", "execution"}
REGISTRY_KINDS = {
    "business_rules": "BR", "entities": "ENT", "data_objects": "DO",
    "features": "FEAT", "integrations": "INT", "dependencies": "DEP",
}
GATES = (
    "scopeConfirmed", "targetConfirmed", "rubricAccepted", "sourceAligned",
    "catalogueComplete", "workAreasComplete", "overlapReviewed",
)
LOGGER = logging.getLogger(__name__)


def mapping(value: object, label: str) -> dict[str, object]:
    if not isinstance(value, dict) or not all(isinstance(k, str) for k in value):
        raise ValueError(f"{label} must be an object with string keys")
    return dict(value)


def sequence(value: object, label: str) -> list[object]:
    if not isinstance(value, list):
        raise ValueError(f"{label} must be an array")
    return list(value)


def text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return value


def texts(value: object, label: str) -> list[str]:
    return [text(item, label) for item in sequence(value, label)]


def boolean(value: object, label: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{label} must be a boolean")
    return value


def fields(data: dict[str, object], required: set[str], label: str) -> None:
    missing, extra = required - data.keys(), data.keys() - required
    if missing or extra:
        raise ValueError(f"{label}: missing fields {sorted(missing)}; unexpected {sorted(extra)}")


def workspace_path(path: Path, workspace: Path) -> Path:
    root = workspace.resolve()
    resolved = (workspace / path).resolve()
    if not resolved.is_relative_to(root) or resolved == root:
        raise ValueError(f"Path must be inside the workspace: {path}")
    return resolved


def assessment_path(path: Path, workspace: Path) -> Path:
    root = workspace_path(Path("Assessments"), workspace)
    resolved = workspace_path(path, workspace)
    if not resolved.is_relative_to(root) or resolved == root:
        raise ValueError(f"Generated manifest and output must be inside Assessments: {path}")
    return resolved


def bounds(value: object, label: str) -> tuple[int, int] | None:
    if value is None:
        return None
    pair = sequence(value, label)
    if len(pair) != 2 or any(type(n) is not int or n not in ANCHORS for n in pair):
        raise ValueError(f"{label} must be null or two anchors from {sorted(ANCHORS)}")
    low, high = pair
    if not isinstance(low, int) or not isinstance(high, int) or low > high:
        raise ValueError(f"{label} low must not exceed high")
    return low, high


def band(points: int) -> str:
    if points == 0:
        return "No delivery work"
    return next((name for limit, name in BANDS if points <= limit), "exceeds-rubric")


def indicator(known_low: int, known_high: int, complete: bool) -> dict[str, object]:
    return {
        "knownSubtotal": [known_low, known_high],
        "fullBounds": [known_low, known_high] if complete else None,
        "sizeRange": [band(known_low), band(known_high)] if complete else None,
    }


def registry_ids(path: Path, kind: str) -> set[str]:
    """Read stable IDs from JSON or the assessment registries' ID-first YAML rows.

    This inventories IDs only; it does not interpret YAML or infer database logic.
    Unsupported YAML layouts require a provenance-preserving JSON export.
    """
    content = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        root = mapping(json.loads(content), f"registry {path.name}")
        values = [mapping(item, "registry item").get("id")
                  for item in sequence(root.get(kind), kind)]
    elif path.suffix.lower() in {".yaml", ".yml"}:
        lines = [line for line in content.splitlines()
                 if line.strip() and not line.lstrip().startswith("#")]
        if not lines or not re.fullmatch(rf"{kind}:\s*(?:\[\])?\s*(?:#.*)?", lines[0]):
            raise ValueError(f"{path.name}: expected {kind} registry root; export unsupported YAML to JSON")
        if re.fullmatch(rf"{kind}:\s*\[\]\s*(?:#.*)?", lines[0]):
            if len(lines) != 1:
                raise ValueError(f"{path.name}: content follows an empty registry")
            return set()
        starts = [(len(line) - len(line.lstrip()), line.strip())
                  for line in lines[1:] if line.lstrip().startswith("- ")]
        if not starts:
            raise ValueError(f"{path.name}: no readable registry rows; use explicit [] or export JSON")
        indent = min(level for level, _ in starts)
        values = []
        for level, line in starts:
            if level != indent:
                continue
            match = re.match(r"""^-\s+(?:\{\s*)?id:\s*['"]?([A-Z]+-\d+)['"]?(?=\s*(?:,|\}|#|$))""", line)
            if match is None:
                raise ValueError(f"{path.name}: unsupported registry row; use ID-first YAML or export JSON")
            values.append(match[1])
    else:
        raise ValueError(f"{path.name}: registry inventory requires .json, .yaml or .yml")
    ids = [text(value, "registry.id") for value in values]
    if any(not re.fullmatch(rf"{REGISTRY_KINDS[kind]}-\d+", value) for value in ids):
        raise ValueError(f"{path.name}: unsupported {kind} ID")
    if len(set(ids)) != len(ids):
        raise ValueError(f"{path.name}: duplicate registry IDs")
    return set(ids)


def reconcile_database(
    value: object,
    evidence: dict[str, dict[str, object]],
    components: dict[str, str],
    areas: list[dict[str, object]],
    workspace: Path,
) -> dict[str, object]:
    """Require every supplied registry item to have an explicit database decision."""
    review = mapping(value, "databaseReview")
    fields(review, {"change", "rationale", "registries"}, "databaseReview")
    change = text(review["change"], "databaseReview.change")
    if change not in {"none", "compatibility", "migration", "unknown"}:
        raise ValueError("databaseReview.change must be none, compatibility, migration or unknown")
    text(review["rationale"], "databaseReview.rationale")
    limitations = ["Database change scope is unknown"] if change == "unknown" else []
    checked: set[tuple[str, str]] = set()
    paths: set[Path] = set()
    linked: set[str] = set()
    by_id = {str(area["id"]): area for area in areas}
    for item in sequence(review["registries"], "databaseReview.registries"):
        registry = mapping(item, "registry review")
        fields(registry, {"component", "kind", "evidenceId", "items"}, "registry review")
        cid = text(registry["component"], "registry.component")
        kind = text(registry["kind"], "registry.kind")
        eid = text(registry["evidenceId"], "registry.evidenceId")
        if cid not in components or kind not in REGISTRY_KINDS:
            raise ValueError(f"Unknown registry component or kind: {cid}, {kind}")
        if (cid, kind) in checked:
            raise ValueError(f"Duplicate registry review: {cid}/{kind}; consolidate with provenance")
        if eid not in evidence or evidence[eid]["role"] != "catalogue":
            raise ValueError(f"Registry {cid}/{kind} requires catalogue evidence: {eid}")
        checked.add((cid, kind))
        source = workspace_path(Path(str(evidence[eid]["path"])), workspace)
        paths.add(source)
        expected = registry_ids(source, kind)
        reviewed: set[str] = set()
        for entry in sequence(registry["items"], "registry.items"):
            decision = mapping(entry, "database item decision")
            fields(decision, {"catalogueId", "outcome", "areaIds", "rationale"}, "database item decision")
            catalogue_id = text(decision["catalogueId"], "decision.catalogueId")
            outcome = text(decision["outcome"], "decision.outcome")
            text(decision["rationale"], "decision.rationale")
            if catalogue_id not in expected or catalogue_id in reviewed:
                raise ValueError(f"Unknown or duplicate registry item: {cid}/{kind}/{catalogue_id}")
            reviewed.add(catalogue_id)
            refs = texts(decision["areaIds"], "decision.areaIds")
            if len(refs) != len(set(refs)):
                raise ValueError(f"Duplicate area references for {catalogue_id}")
            if outcome not in {"work", "unchanged", "not-applicable", "unknown"}:
                raise ValueError(f"Unsupported database outcome for {catalogue_id}")
            if outcome != "work" and refs:
                raise ValueError(f"{catalogue_id}: only work decisions may reference areas")
            if outcome == "unknown":
                limitations.append(f"Unknown database impact: {cid}/{kind}/{catalogue_id}")
            if outcome == "work":
                if change == "none":
                    raise ValueError("Database work contradicts databaseReview.change=none")
                if not refs:
                    limitations.append(f"Unmapped database work: {cid}/{kind}/{catalogue_id}")
                for aid in refs:
                    if aid not in by_id:
                        raise ValueError(f"{catalogue_id}: unknown work area {aid}")
                    area = by_id[aid]
                    if (area["component"] != cid or "database" not in area["impacts"]
                            or catalogue_id not in area["catalogueIds"] or eid not in area["evidenceIds"]):
                        raise ValueError(f"{catalogue_id}: {aid} must match component, database impact, catalogue and evidence")
                    linked.add(aid)
        for missing in sorted(expected - reviewed):
            limitations.append(f"Unreviewed database impact: {cid}/{kind}/{missing}")
    for cid in components:
        for kind in REGISTRY_KINDS:
            if (cid, kind) not in checked:
                limitations.append(f"Missing registry review: {cid}/{kind}")
    # Narrative catalogue evidence is allowed; supplied registry roots cannot be skipped.
    for entry in evidence.values():
        path = workspace_path(Path(str(entry["path"])), workspace)
        if entry["role"] != "catalogue" or path in paths:
            continue
        is_registry = False
        if path.suffix.lower() == ".json":
            document = json.loads(path.read_text(encoding="utf-8-sig"))
            is_registry = isinstance(document, dict) and bool(document.keys() & REGISTRY_KINDS.keys())
        elif path.suffix.lower() in {".yaml", ".yml"}:
            is_registry = bool(re.search(
                rf"(?m)^(?:{'|'.join(REGISTRY_KINDS)}):",
                path.read_text(encoding="utf-8-sig"),
            ))
        if is_registry:
            limitations.append(f"Unreconciled catalogue file: {entry['id']}")
    for area in areas:
        if "database" in area["impacts"] and area["id"] not in linked:
            limitations.append(f"Unreconciled database work area: {area['id']}")
    if change in {"compatibility", "migration"} and not linked:
        limitations.append("Database change requires mapped database work")
    return {
        **review, "coverageStatus": "incomplete" if limitations else "complete",
        "limitations": limitations,
    }


def score(value: object, workspace: Path) -> dict[str, object]:
    """Validate a manifest and return relative classification with provenance."""
    data = mapping(value, "input")
    fields(data, {
        "schemaVersion", "application", "option", "scope", "exclusions",
        "aiWorkflow", "gates", "evidence", "components", "workAreas",
        "openQuestions", "criticalPathNotes", "databaseReview",
    }, "input")
    if data["schemaVersion"] != "1.1":
        raise ValueError("schemaVersion must be 1.1; review registries and add databaseReview when migrating 1.0")
    for key in ("application", "option", "scope", "aiWorkflow"):
        text(data[key], key)
    exclusions = texts(data["exclusions"], "exclusions")
    questions = texts(data["openQuestions"], "openQuestions")
    critical_path = texts(data["criticalPathNotes"], "criticalPathNotes")
    gates = mapping(data["gates"], "gates")
    fields(gates, set(GATES) | {"executionValidated"}, "gates")
    for key in gates:
        boolean(gates[key], f"gates.{key}")

    evidence: dict[str, dict[str, object]] = {}
    roles: set[str] = set()
    for item in sequence(data["evidence"], "evidence"):
        entry = mapping(item, "evidence entry")
        fields(entry, {"id", "role", "path", "revision", "locator"}, "evidence entry")
        eid = text(entry["id"], "evidence.id")
        role = text(entry["role"], "evidence.role")
        if eid in evidence or role not in ROLES:
            raise ValueError(f"Duplicate evidence ID or unsupported role: {eid}, {role}")
        source = Path(text(entry["path"], "evidence.path"))
        if source.is_absolute():
            raise ValueError("Evidence paths must be workspace-relative")
        resolved = workspace_path(source, workspace)
        if not resolved.is_file():
            raise ValueError(f"Evidence file does not exist: {source}")
        text(entry["revision"], "evidence.revision")
        text(entry["locator"], "evidence.locator")
        evidence[eid] = {**entry, "sha256": hashlib.sha256(resolved.read_bytes()).hexdigest()}
        roles.add(role)

    components: dict[str, str] = {}
    for item in sequence(data["components"], "components"):
        component = mapping(item, "component")
        fields(component, {"id", "disposition"}, "component")
        cid = text(component["id"], "component.id")
        disposition = text(component["disposition"], "component.disposition")
        if disposition.lower() in {"rearchitect", "re-architect"}:
            disposition = "Re-architect"
        if cid in components or disposition not in DISPOSITIONS:
            raise ValueError(f"Duplicate component or unsupported disposition: {cid}, {disposition}")
        components[cid] = disposition
    if not components:
        raise ValueError("At least one component is required")

    totals = {"ai": [0, 0], "human": [0, 0]}
    known = {"ai": True, "human": True}
    areas: list[dict[str, object]] = []
    ids: set[str] = set()
    deliverables: set[tuple[str, str]] = set()
    categories: dict[str, int] = defaultdict(int)
    unknown: list[str] = []
    depths: list[str] = []
    for item in sequence(data["workAreas"], "workAreas"):
        area = mapping(item, "work area")
        fields(area, {
            "id", "component", "category", "depth", "deliverableKey", "description",
            "acceptance", "catalogueIds", "evidenceIds", "impacts", "rationale",
            "ai", "human",
        }, "work area")
        aid = text(area["id"], "area.id")
        cid = text(area["component"], f"{aid}.component")
        key = text(area["deliverableKey"], f"{aid}.deliverableKey").strip().casefold()
        if aid in ids or (cid, key) in deliverables:
            raise ValueError(f"Duplicate work ID or component deliverable key: {aid}")
        if cid not in components:
            raise ValueError(f"Unknown component in {aid}: {cid}")
        ids.add(aid)
        deliverables.add((cid, key))
        category = text(area["category"], f"{aid}.category")
        depth = text(area["depth"], f"{aid}.depth")
        if category not in ARCHETYPES or depth not in DEPTHS:
            raise ValueError(f"Unsupported category or depth in {aid}")
        depths.append(depth)
        for field in ("description", "acceptance", "rationale"):
            text(area[field], f"{aid}.{field}")
        texts(area["catalogueIds"], f"{aid}.catalogueIds")
        refs = texts(area["evidenceIds"], f"{aid}.evidenceIds")
        if not refs or any(ref not in evidence for ref in refs):
            raise ValueError(f"{aid} requires known evidenceIds")
        impacts = texts(area["impacts"], f"{aid}.impacts")
        if not impacts or not set(impacts) <= {"baseline", "database", "integration"}:
            raise ValueError(f"{aid} has unsupported or empty impacts")
        pairs = {axis: bounds(area[axis], f"{aid}.{axis}") for axis in totals}
        if all(pair == (0, 0) for pair in pairs.values()):
            raise ValueError(f"{aid} has no work; exclude it explicitly instead")
        if any(pair is None for pair in pairs.values()):
            unknown.append(aid)
        categories[category] += max(pair[1] for pair in pairs.values() if pair is not None) if any(
            pair is not None for pair in pairs.values()
        ) else 0
        for axis, pair in pairs.items():
            if pair is None:
                known[axis] = False
            else:
                totals[axis][0] += pair[0]
                totals[axis][1] += pair[1]
        areas.append(area)

    database_review = reconcile_database(data["databaseReview"], evidence, components, areas, workspace)
    limitations = [f"Unmet gate: {key}" for key in GATES if not gates[key]]
    limitations.extend(database_review["limitations"])
    for role in sorted(ROLES - {"execution"} - roles):
        limitations.append(f"Missing evidence role: {role}")
    if gates["executionValidated"] and "execution" not in roles:
        raise ValueError("executionValidated requires relevant execution evidence")
    if not areas and any(disposition != "Retain" for disposition in components.values()):
        limitations.append("No delivery areas for a non-Retain option")
    if unknown:
        limitations.append(f"Unknown work bounds: {', '.join(unknown)}")
    if questions:
        limitations.append("Material open questions remain; bounds require review")
    # Questions lower confidence; explicit bounded scenarios may still be estimated.
    blockers = [item for item in limitations if not item.startswith("Material open questions")]
    complete = not blockers
    low = max(pair[0] for pair in totals.values())
    high = max(pair[1] for pair in totals.values())
    if not complete:
        status = "withheld"
    elif high == 0:
        status = "not-applicable"
    elif high > BANDS[-1][0]:
        status = "exceeds-rubric"
    else:
        status = "estimated"
    size_range = [band(low), band(high)] if status == "estimated" else None
    size = size_range[0] if size_range and size_range[0] == size_range[1] else None
    category_total = sum(categories.values())
    dominant = [key for key, amount in categories.items() if amount > category_total / 2]
    archetype = ARCHETYPES[dominant[0]] if dominant else ("Mixed" if category_total else "Unclassified")
    confidence = "Low" if limitations else ("High" if gates["executionValidated"] else "Medium")
    dispositions = sorted(set(components.values()))
    return {
        "schemaVersion": "1.1", "rubricVersion": "provisional-1",
        "calibration": "uncalibrated", "application": data["application"],
        "option": data["option"], "scope": data["scope"], "exclusions": exclusions,
        "status": status, "estimateKind": "complete" if complete else (
            "subtotal" if areas and any(sum(pair) for pair in totals.values()) else "not-estimable"
        ),
        "modernisationStrategy": {
            "strategy": dispositions[0] if len(dispositions) == 1 else "Mixed",
            "dispositions": dispositions,
            "includesProgrammeExtension": "Re-architect" in dispositions,
            "targetConfirmed": gates["targetConfirmed"],
        },
        "archetype": archetype, "archetypeBasis": "known work only",
        "size": size, "sizeRange": size_range,
        "changeDepth": max(depths, key=DEPTHS.index) if depths else None,
        "changeDepthBasis": "highest depth among recorded work areas",
        "confidence": confidence,
        "confidenceReasons": limitations or [
            "Complete, aligned assessment and manually reviewed overlap",
            "Relevant execution evidence recorded" if gates["executionValidated"]
            else "No execution validation; confidence capped at Medium",
        ],
        "aiTokenWork": {
            **indicator(*totals["ai"], complete and known["ai"]),
            "tokens": None, "workflow": data["aiWorkflow"],
        },
        "humanWork": {**indicator(*totals["human"], complete and known["human"]), "personDays": None},
        "components": [{"id": cid, "disposition": disp} for cid, disp in components.items()],
        "workAreas": areas, "evidence": list(evidence.values()),
        "databaseReview": database_review,
        "gates": gates, "unknownAreaIds": unknown, "limitations": limitations,
        "criticalPathNotes": critical_path,
        "warnings": [
            "Relative indices are not token counts, person-days, prices or schedules.",
            "Band boundaries and archetype threshold are provisional policy, not validated predictions.",
            "File hashes identify artefacts, not source equivalence, claim truth or genuine consent.",
            "Registry coverage checks IDs and links; database interpretation and no-change rationales require source review.",
        ],
    }


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = create_parser().parse_args(argv)
    try:
        source = assessment_path(args.input, args.workspace)
        output = assessment_path(args.output, args.workspace)
        if output.exists():
            raise ValueError(f"Refusing to overwrite existing output: {output}")
        payload = source.read_bytes()
        result = score(json.loads(payload), args.workspace)
        result["inputPath"] = str(source.relative_to(args.workspace.resolve()))
        result["inputSha256"] = hashlib.sha256(payload).hexdigest()
        result["generatedAt"] = datetime.now(timezone.utc).isoformat()
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(result, indent=2, ensure_ascii=True) + "\n")
        LOGGER.info("Processed input: status=%s; result=%s", result["status"], output)
        return 0
    except (OSError, ValueError, TypeError) as error:
        LOGGER.error("%s", error)
        return 2
    except KeyboardInterrupt:
        LOGGER.error("Interrupted")
        return 130


if __name__ == "__main__":
    sys.exit(main())
