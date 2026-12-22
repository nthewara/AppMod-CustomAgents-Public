"""Read-only integrity checks for an assessment registry, parity matrix and coverage ledger.

Usage (from the workspace root):

    python .github/skills/modernization-parity-check/scripts/check_parity.py <assessment-root>
        [--workspace .] [--gate coverage|signoff] [--json]

<assessment-root> is the folder holding registry/ and parity/ (for example
`assessment/` or `Assessments/<App>-CustomAgent/assessment/`). The script never
imports or executes application code and performs no network IO.

Exit codes: 0 gate passed, 1 integrity/gate failure, 2 missing dependency or
unreadable input.
"""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

try:
    import jsonschema
    import yaml
except ModuleNotFoundError as error:
    print(f"Missing {error.name}. Install pyyaml and jsonschema in an approved environment.", file=sys.stderr)
    sys.exit(2)

SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_REGISTRY_SCHEMAS = SKILL_DIR.parent / "legacy-code-assessment" / "schemas"
PARITY_SCHEMA = SKILL_DIR / "schemas" / "parity-matrix.schema.json"
LEDGER_SCHEMA = SKILL_DIR / "schemas" / "coverage-ledger.schema.json"

# registry file stem -> (top-level key, parity type, ID prefix)
REGISTRIES = {
    "features": ("features", "feature", "FEAT"),
    "domain-entities": ("entities", "entity", "ENT"),
    "data-objects": ("data_objects", "data_object", "DO"),
    "business-rules": ("business_rules", "business_rule", "BR"),
    "integrations": ("integrations", "integration", "INT"),
    "dependencies": ("dependencies", None, "DEP"),
}
REFERENCE_LIST_FIELDS = ("maps_to", "inputs", "business_rules", "entities", "data_objects", "integrations")
REFERENCE_SCALAR_FIELDS = ("feature", "related_integration")
ID_PATTERN = re.compile(r"^(FEAT|ENT|DO|BR|INT|DEP)-[0-9]{3}$")
LOCATOR_SUFFIX = re.compile(r"(#L\d+(-L?\d+)?|:\d+(-\d+)?)$")
TEST_LOCATOR = re.compile(r"^([^:]+)::(.+)$")


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def schema_errors(value: Any, schema_path: Path) -> list[str]:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator_class = jsonschema.validators.validator_for(schema)
    validator_class.check_schema(schema)
    return [
        f"{schema_path.name}: {'/'.join(map(str, error.absolute_path)) or '<root>'}: {error.message}"
        for error in validator_class(schema).iter_errors(value)
    ]


def workspace_path(workspace: Path, value: str) -> Path | None:
    """Resolve a workspace-relative locator (optionally suffixed with :line or #Lline)."""
    cleaned = LOCATOR_SUFFIX.sub("", value.strip())
    if Path(cleaned).is_absolute():
        return None
    target = (workspace / cleaned).resolve()
    if not target.is_relative_to(workspace):
        return None
    return target


def display(path: Path, workspace: Path) -> str:
    return str(path.relative_to(workspace)) if path.is_relative_to(workspace) else str(path)


def check_registries(root: Path, workspace: Path, schemas: Path, errors: list[str], warnings: list[str]
                     ) -> tuple[dict[str, dict[str, Any]], dict[str, tuple[dict[str, Any], str]], dict[str, int]]:
    records: dict[str, dict[str, Any]] = {}
    parity_expected: dict[str, tuple[dict[str, Any], str]] = {}
    counts: dict[str, int] = {}
    for stem, (key, item_type, prefix) in REGISTRIES.items():
        path = root / "registry" / f"{stem}.yaml"
        if not path.is_file():
            warnings.append(f"Registry not present: {display(path, workspace)}")
            continue
        value = load_yaml(path) or {}
        schema_path = schemas / f"{stem}.schema.json"
        if schema_path.is_file():
            errors.extend(f"{stem}: {message}" for message in schema_errors(value, schema_path))
        else:
            warnings.append(f"No schema for {stem}; structural validation skipped")
        items = value.get(key) or []
        counts[key] = len(items)
        for record in items:
            identifier = record.get("id", "<missing>")
            if not ID_PATTERN.match(identifier) or not identifier.startswith(prefix + "-"):
                errors.append(f"{stem}: ID {identifier} does not use prefix {prefix}-###")
            if identifier in records:
                errors.append(f"Duplicate registry ID: {identifier}")
            records[identifier] = record
            if item_type:
                parity_expected[identifier] = (record, item_type)
            for source in record.get("source") or []:
                target = workspace_path(workspace, source)
                if target is None or not target.exists():
                    errors.append(f"{identifier}: source path does not exist: {source}")

    for identifier, record in records.items():
        references: list[str] = []
        for field in REFERENCE_LIST_FIELDS:
            references.extend(record.get(field) or [])
        references.extend(record[field] for field in REFERENCE_SCALAR_FIELDS if record.get(field))
        references.extend(link["target"] for link in record.get("relationships") or [])
        for reference in references:
            if reference not in records:
                errors.append(f"{identifier}: dangling reference {reference}")
    return records, parity_expected, counts


def check_matrix(root: Path, workspace: Path, gate: str, parity_expected: dict[str, tuple[dict[str, Any], str]],
                 errors: list[str]) -> tuple[Counter[str], int | None]:
    statuses: Counter[str] = Counter()
    matrix_path = root / "parity" / "parity-matrix.yaml"
    if not matrix_path.is_file():
        errors.append(f"Parity matrix not found: {display(matrix_path, workspace)}")
        return statuses, None
    matrix = load_yaml(matrix_path) or {}
    errors.extend(f"parity: {message}" for message in schema_errors(matrix, PARITY_SCHEMA))
    entries = matrix.get("entries") or []
    ids = [entry.get("id") for entry in entries]
    errors.extend(f"Duplicate parity entry: {key}" for key, total in Counter(ids).items() if total > 1)
    errors.extend(f"Coverage gate: registry item missing from parity matrix: {key}"
                  for key in sorted(set(parity_expected) - set(ids)))
    errors.extend(f"Coverage gate: parity entry has no registry item: {key}"
                  for key in sorted(set(ids) - set(parity_expected)))
    for entry in entries:
        identifier, status = entry.get("id"), entry.get("status")
        statuses[status or "<missing>"] += 1
        if identifier in parity_expected:
            record, item_type = parity_expected[identifier]
            if entry.get("type") != item_type:
                errors.append(f"{identifier}: parity type {entry.get('type')} != {item_type}")
            if entry.get("name") != record.get("name"):
                errors.append(f"{identifier}: parity name differs from registry")
            if entry.get("legacy_source") != record.get("source"):
                errors.append(f"{identifier}: parity legacy_source differs from registry source")
            if record.get("track") and entry.get("track") != record["track"]:
                errors.append(f"{identifier}: parity track differs from registry track")
        artifacts = entry.get("modern_artifact") or []
        for artifact in artifacts:
            target = workspace_path(workspace, artifact)
            if target is None or not target.exists():
                errors.append(f"{identifier}: modern_artifact not on disk (phantom progress): {artifact}")
        if status in {"Implemented", "Verified"} and not artifacts:
            errors.append(f"{identifier}: {status} requires a modern_artifact on disk")
        if status == "Verified" and not entry.get("parity_test"):
            errors.append(f"{identifier}: Verified requires parity_test")
        if gate == "signoff" and status != "Verified":
            errors.append(f"Sign-off gate: {identifier} is {status}, not Verified")
    return statuses, len(entries)


def check_ledger(root: Path, workspace: Path, gate: str, records: dict[str, dict[str, Any]],
                 errors: list[str], warnings: list[str]) -> dict[str, Any] | None:
    ledger_path = root / "parity" / "coverage-ledger.yaml"
    if not ledger_path.is_file():
        warnings.append("No parity/coverage-ledger.yaml; inventory completeness is not measured")
        if gate == "signoff":
            errors.append("Sign-off gate: parity/coverage-ledger.yaml is required")
        return None
    ledger = load_yaml(ledger_path) or {}
    errors.extend(f"ledger: {message}" for message in schema_errors(ledger, LEDGER_SCHEMA))
    by_status: Counter[str] = Counter()
    by_kind: dict[str, Counter[str]] = {}
    seen: set[str] = set()
    for entry in ledger.get("entries") or []:
        source, status = entry.get("source", ""), entry.get("status")
        if source in seen:
            errors.append(f"ledger: duplicate source {source}")
        seen.add(source)
        target = workspace_path(workspace, source)
        if target is None or not target.exists():
            errors.append(f"ledger: source does not exist: {source}")
        by_status[status] += 1
        by_kind.setdefault(entry.get("kind", "?"), Counter())[status] += 1
        for identifier in entry.get("ids") or []:
            if identifier not in records:
                errors.append(f"ledger: {source} maps to unknown ID {identifier}")
        if status == "mapped" and not entry.get("ids"):
            errors.append(f"ledger: mapped source {source} lists no IDs")
        if gate == "signoff" and status == "not-yet-assessed":
            errors.append(f"Sign-off gate: ledger source not yet assessed: {source}")
    populations = ledger.get("populations") or []
    population_kinds: set[str] = set()
    for population in populations:
        kind = population["kind"]
        if kind in population_kinds:
            errors.append(f"ledger: duplicate population kind {kind}")
        population_kinds.add(kind)
        listed = sum(by_kind.get(kind, Counter()).values())
        if listed > population["total"]:
            errors.append(f"ledger: {listed} {kind} entries exceed declared total {population['total']}")
        if gate == "signoff" and listed != population["total"]:
            errors.append(f"Sign-off gate: {kind} population accounts for {listed} of {population['total']} enumerated sources")
    if gate == "signoff":
        if not populations:
            errors.append("Sign-off gate: coverage ledger must declare every enumerated population, including zero-count populations")
        for kind in set(by_kind) - population_kinds:
            errors.append(f"Sign-off gate: ledger entries for {kind} have no declared population")
    return {
        "entries": sum(by_status.values()),
        "byStatus": dict(by_status),
        "byKind": {kind: dict(counter) for kind, counter in sorted(by_kind.items())},
        "populations": {item["kind"]: item["total"] for item in populations},
    }


def check_test_results(root: Path, workspace: Path, matrix: dict[str, Any] | None,
                       errors: list[str]) -> dict[str, Any] | None:
    receipt_path = root / "parity" / "parity-test-results.json"
    if not receipt_path.is_file():
        errors.append("Sign-off gate: parity/parity-test-results.json is required")
        return None
    try:
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        errors.append(f"Sign-off gate: cannot read test-results receipt: {error}")
        return None
    if not isinstance(receipt, dict):
        errors.append("Sign-off gate: test-results receipt must be a JSON object")
        return None
    schema_path = SKILL_DIR / "schemas" / "parity-test-results.schema.json"
    errors.extend(f"test-results: {message}" for message in schema_errors(receipt, schema_path))
    if matrix is None:
        return None
    matrix_path = root / "parity" / "parity-matrix.yaml"
    if receipt.get("matrixSha256") != hashlib.sha256(matrix_path.read_bytes()).hexdigest():
        errors.append("Sign-off gate: test-results receipt does not match the current parity matrix")
    receipt_relative = receipt_path.resolve().relative_to(workspace.resolve()).as_posix()
    try:
        head = subprocess.run(
            ["git", "-C", str(workspace), "rev-parse", "HEAD"], capture_output=True,
            text=True, check=True, timeout=30,
        ).stdout.strip()
        status = subprocess.run(
            ["git", "-C", str(workspace), "status", "--porcelain"], capture_output=True,
            text=True, check=True, timeout=60,
        ).stdout.splitlines()
    except (OSError, subprocess.SubprocessError) as error:
        errors.append(f"Sign-off gate: cannot establish a clean source commit: {error}")
        return None
    unexpected_changes = [
        line for line in status
        if line[3:].strip().replace("\\", "/") != receipt_relative
    ]
    if unexpected_changes:
        errors.append("Sign-off gate: workspace must be clean except for the test-results receipt")
    receipt_commit = receipt.get("commit")
    if receipt_commit != head:
        if not isinstance(receipt_commit, str) or not re.fullmatch(r"[a-f0-9]{40}", receipt_commit):
            errors.append("Sign-off gate: test-results receipt commit is not a valid Git commit ID")
            return None
        try:
            ancestor = subprocess.run(
                ["git", "-C", str(workspace), "merge-base", "--is-ancestor", receipt_commit, head],
                capture_output=True, check=False, timeout=30,
            ).returncode == 0
            changed_paths = subprocess.run(
                ["git", "-C", str(workspace), "diff", "--name-only", receipt_commit, head],
                capture_output=True, text=True, check=True, timeout=30,
            ).stdout.splitlines()
        except (OSError, subprocess.SubprocessError) as error:
            errors.append(f"Sign-off gate: cannot compare the test receipt commit with HEAD: {error}")
        else:
            if not ancestor or any(path.replace("\\", "/") != receipt_relative for path in changed_paths):
                errors.append("Sign-off gate: workspace HEAD contains source changes after the test-results commit")

    test_results = receipt.get("tests")
    if not isinstance(test_results, list):
        return None
    verified = {
        entry.get("id"): entry
        for entry in matrix.get("entries", [])
        if entry.get("status") == "Verified"
    }
    results: dict[str, dict[str, Any]] = {}
    for result in test_results:
        if not isinstance(result, dict):
            continue
        identifier = result.get("id")
        if not isinstance(identifier, str):
            continue
        if identifier in results:
            errors.append(f"Sign-off gate: duplicate test result for {identifier}")
        results[identifier] = result
        if identifier not in verified:
            errors.append(f"Sign-off gate: test result has no Verified matrix entry: {identifier}")
    for identifier, entry in verified.items():
        locator = entry.get("parity_test", "")
        if not isinstance(locator, str):
            locator = ""
        match = TEST_LOCATOR.fullmatch(locator)
        if not match:
            errors.append(f"Sign-off gate: {identifier} parity_test must be 'workspace-relative-test-file::test-name'")
            continue
        relative_test_file, test_name = match.groups()
        if Path(relative_test_file).is_absolute() or "\\" in relative_test_file:
            errors.append(f"Sign-off gate: {identifier} test path must be workspace-relative and use '/' separators")
            continue
        test_path = workspace_path(workspace, relative_test_file)
        result = results.get(identifier)
        if result is None:
            errors.append(f"Sign-off gate: no test result for Verified entry {identifier}")
            continue
        if result.get("parityTest") != locator:
            errors.append(f"Sign-off gate: {identifier} test result does not match its matrix parity_test")
        if result.get("result") != "passed":
            errors.append(f"Sign-off gate: {identifier} parity test did not pass")
        if not test_path or not test_path.is_file():
            errors.append(f"Sign-off gate: {identifier} parity test file does not exist: {relative_test_file}")
        elif hashlib.sha256(test_path.read_bytes()).hexdigest() != result.get("testFileSha256"):
            errors.append(f"Sign-off gate: {identifier} parity test file changed since the recorded test run")
        if not test_name.strip():
            errors.append(f"Sign-off gate: {identifier} parity_test has no test name")
    return {"commit": receipt.get("commit"), "tests": len(test_results)}


def check(root: Path, workspace: Path, gate: str, schemas: Path) -> tuple[list[str], list[str], dict[str, Any]]:
    errors: list[str] = []
    warnings: list[str] = []
    records, parity_expected, counts = check_registries(root, workspace, schemas, errors, warnings)
    statuses, parity_count = check_matrix(root, workspace, gate, parity_expected, errors)
    if parity_count is not None:
        counts["parity"] = parity_count
    if gate == "signoff":
        for stem in ("features", "domain-entities", "data-objects", "business-rules", "integrations"):
            if not (root / "registry" / f"{stem}.yaml").is_file():
                errors.append(f"Sign-off gate: explicit {stem} registry is required, even when its population is empty")
        tests = check_test_results(root, workspace, load_yaml(root / "parity" / "parity-matrix.yaml")
                                   if (root / "parity" / "parity-matrix.yaml").is_file() else None, errors)
    else:
        tests = None
    ledger_summary = check_ledger(root, workspace, gate, records, errors, warnings)
    summary = {
        "root": display(root, workspace),
        "gate": gate,
        "counts": counts,
        "parityStatuses": dict(statuses),
        "coverageLedger": ledger_summary,
        "testResults": tests,
    }
    return errors, warnings, summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("root", type=Path, help="Assessment root containing registry/ and parity/")
    parser.add_argument("--workspace", type=Path, default=Path.cwd(), help="Workspace root for relative paths (default: cwd)")
    parser.add_argument("--gate", choices=["coverage", "signoff"], default="coverage")
    parser.add_argument("--schemas", type=Path, default=DEFAULT_REGISTRY_SCHEMAS, help="Registry schema folder")
    parser.add_argument("--json", action="store_true", help="Print the summary as JSON")
    args = parser.parse_args()
    workspace = args.workspace.resolve()
    root = (args.root if args.root.is_absolute() else workspace / args.root).resolve()
    try:
        errors, warnings, summary = check(root, workspace, args.gate, args.schemas.resolve())
    except (OSError, ValueError, KeyError, yaml.YAMLError, jsonschema.exceptions.SchemaError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    summary.update(result="fail" if errors else "pass", errors=errors, warnings=warnings)
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        for message in warnings:
            print(f"WARNING: {message}")
        for message in errors:
            print(f"ERROR: {message}")
        print(f"{args.gate} gate: {summary['result']} | counts={summary['counts']} | statuses={summary['parityStatuses']}")
        if summary["coverageLedger"]:
            print(f"coverage ledger: {json.dumps(summary['coverageLedger'])}")
        print("Not proven: claim truth, behavioural parity or completeness beyond the ledger's enumerated populations.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
