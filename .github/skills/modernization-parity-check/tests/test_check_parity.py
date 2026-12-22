"""Synthetic tests for check_parity.py. Fixtures are fabricated, not assessment findings."""

from __future__ import annotations

from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_parity  # noqa: E402


def write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(value, sort_keys=False), encoding="utf-8")


class CheckParityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp.name).resolve()
        (self.workspace / "legacy").mkdir()
        (self.workspace / "legacy" / "Orders.cs").write_text("// fixture", encoding="utf-8")
        self.root = self.workspace / "assessment"
        write(self.root / "registry" / "features.yaml", {"features": [{
            "id": "FEAT-001", "name": "Place order", "actors": ["Clerk"],
            "scenario": {"given": "a", "when": "b", "then": "c"},
            "business_rules": ["BR-001"], "source": ["legacy/Orders.cs"]}]})
        write(self.root / "registry" / "business-rules.yaml", {"business_rules": [{
            "id": "BR-001", "name": "Order total", "statement": "x", "category": "calculation",
            "feature": "FEAT-001", "source": ["legacy/Orders.cs:10"]}]})
        for stem, key in [
            ("domain-entities", "entities"), ("data-objects", "data_objects"),
            ("integrations", "integrations"),
        ]:
            write(self.root / "registry" / f"{stem}.yaml", {key: []})
        self.matrix = {"generated": "2026-01-01", "entries": [
            {"id": "FEAT-001", "type": "feature", "name": "Place order", "legacy_source": ["legacy/Orders.cs"],
             "modern_artifact": [], "track": "code", "status": "NotStarted"},
            {"id": "BR-001", "type": "business_rule", "name": "Order total", "legacy_source": ["legacy/Orders.cs:10"],
             "modern_artifact": [], "track": "code", "status": "NotStarted"},
        ]}
        write(self.root / "parity" / "parity-matrix.yaml", self.matrix)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def run_check(self, gate: str = "coverage") -> list[str]:
        errors, _, _ = check_parity.check(self.root, self.workspace, gate, check_parity.DEFAULT_REGISTRY_SCHEMAS)
        return errors

    def test_valid_fixture_passes_coverage_gate(self) -> None:
        self.assertEqual(self.run_check(), [])

    def test_signoff_gate_requires_verified(self) -> None:
        self.assertTrue(any("Sign-off gate" in error for error in self.run_check("signoff")))

    def test_signoff_requires_every_registry_ledger_population_and_test_receipt(self) -> None:
        (self.root / "registry" / "integrations.yaml").unlink()
        errors, _, _ = check_parity.check(
            self.root, self.workspace, "signoff", check_parity.DEFAULT_REGISTRY_SCHEMAS
        )
        self.assertTrue(any("explicit integrations registry" in error for error in errors))
        self.assertTrue(any("coverage-ledger.yaml is required" in error for error in errors))
        self.assertTrue(any("parity-test-results.json is required" in error for error in errors))

    def test_signoff_rejects_under_enumerated_ledger_population(self) -> None:
        self._commit_workspace()
        write(self.root / "parity" / "coverage-ledger.yaml", {
            "generated": "2026-01-01", "method": "fixture",
            "populations": [{"kind": "controller", "enumeration": "fixture", "total": 2}],
            "entries": [{"source": "legacy/Orders.cs", "kind": "controller", "status": "mapped",
                         "ids": ["FEAT-001"]}],
        })
        self.assertTrue(any("accounts for 1 of 2" in error for error in self.run_check("signoff")))

    def test_signoff_accepts_complete_receipt_for_verified_tests(self) -> None:
        self._commit_workspace()
        test_cases = {
            "FEAT-001": ("tests/web-e2e/orders.spec.ts", "Parity_FEAT_001_PlaceOrder",
                         "// Synthetic browser locator fixture; not executed.\n"),
            "BR-001": ("tests/Api.Tests/OrdersTests.cs", "Parity_BR_001_OrderTotal",
                       "// Synthetic API locator fixture; not executed.\n"),
        }
        for entry in self.matrix["entries"]:
            relative_path, test_name, content = test_cases[entry["id"]]
            test_file = self.workspace / relative_path
            test_file.parent.mkdir(parents=True, exist_ok=True)
            test_file.write_text(content, encoding="utf-8")
            entry.update(status="Verified", modern_artifact=["legacy/Orders.cs"],
                         parity_test=f"{relative_path}::{test_name}")
        write(self.root / "parity" / "parity-matrix.yaml", self.matrix)
        write(self.root / "parity" / "coverage-ledger.yaml", {
            "generated": "2026-01-01", "method": "fixture",
            "populations": [{"kind": "controller", "enumeration": "fixture", "total": 1}],
            "entries": [{"source": "legacy/Orders.cs", "kind": "controller", "status": "mapped",
                         "ids": ["FEAT-001", "BR-001"]}],
        })
        self._commit_workspace()
        matrix_path = self.root / "parity" / "parity-matrix.yaml"
        commit = subprocess.run(
            ["git", "-C", str(self.workspace), "rev-parse", "HEAD"], capture_output=True,
            text=True, check=True,
        ).stdout.strip()
        receipt = {
            "schemaVersion": "1.0", "executedAt": "2026-01-01T00:00:00Z",
            "runner": "synthetic test runner", "commit": commit,
            "matrixSha256": hashlib.sha256(matrix_path.read_bytes()).hexdigest(),
            "tests": [{
                "id": entry["id"], "parityTest": entry["parity_test"], "result": "passed",
                "testFileSha256": hashlib.sha256(
                    (self.workspace / test_cases[entry["id"]][0]).read_bytes()
                ).hexdigest(),
            } for entry in self.matrix["entries"]],
        }
        receipt_path = self.root / "parity" / "parity-test-results.json"
        receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
        errors, _, summary = check_parity.check(
            self.root, self.workspace, "signoff", check_parity.DEFAULT_REGISTRY_SCHEMAS
        )
        self.assertEqual([], errors)
        self.assertEqual(2, summary["testResults"]["tests"])
        self._commit_workspace()
        errors, _, _ = check_parity.check(
            self.root, self.workspace, "signoff", check_parity.DEFAULT_REGISTRY_SCHEMAS
        )
        self.assertEqual([], errors)

    def test_signoff_rejects_changed_test_file_and_wrong_commit(self) -> None:
        self._commit_workspace()
        test_file = self.workspace / "tests" / "test_orders.py"
        test_file.parent.mkdir()
        test_file.write_text("def test_order_parity(): pass\n", encoding="utf-8")
        for entry in self.matrix["entries"]:
            entry.update(status="Verified", modern_artifact=["legacy/Orders.cs"],
                         parity_test="tests/test_orders.py::test_order_parity")
        write(self.root / "parity" / "parity-matrix.yaml", self.matrix)
        self._commit_workspace()
        commit = subprocess.run(
            ["git", "-C", str(self.workspace), "rev-parse", "HEAD"], capture_output=True,
            text=True, check=True,
        ).stdout.strip()
        matrix_path = self.root / "parity" / "parity-matrix.yaml"
        receipt = {
            "schemaVersion": "1.0", "executedAt": "2026-01-01T00:00:00Z",
            "runner": "synthetic test runner", "commit": "0" * 40,
            "matrixSha256": hashlib.sha256(matrix_path.read_bytes()).hexdigest(),
            "tests": [{
                "id": entry["id"], "parityTest": entry["parity_test"], "result": "passed",
                "testFileSha256": hashlib.sha256(test_file.read_bytes()).hexdigest(),
            } for entry in self.matrix["entries"]],
        }
        (self.root / "parity" / "coverage-ledger.yaml").parent.mkdir(parents=True, exist_ok=True)
        write(self.root / "parity" / "coverage-ledger.yaml", {
            "generated": "2026-01-01", "method": "fixture",
            "populations": [{"kind": "controller", "enumeration": "fixture", "total": 1}],
            "entries": [{"source": "legacy/Orders.cs", "kind": "controller", "status": "mapped",
                         "ids": ["FEAT-001", "BR-001"]}],
        })
        receipt_path = self.root / "parity" / "parity-test-results.json"
        receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
        self._commit_workspace()
        receipt["commit"] = commit
        receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
        test_file.write_text("def test_order_parity(): assert True\n", encoding="utf-8")
        errors, _, _ = check_parity.check(
            self.root, self.workspace, "signoff", check_parity.DEFAULT_REGISTRY_SCHEMAS
        )
        self.assertTrue(any("test file changed" in error for error in errors))

    def test_missing_source_path_fails(self) -> None:
        write(self.root / "registry" / "features.yaml", {"features": [{
            "id": "FEAT-001", "name": "Place order", "actors": ["Clerk"],
            "scenario": {"given": "a", "when": "b", "then": "c"}, "source": ["legacy/Missing.cs"]}]})
        self.assertTrue(any("source path does not exist" in error for error in self.run_check()))

    def test_bijection_and_phantom_progress(self) -> None:
        self.matrix["entries"].pop()
        self.matrix["entries"][0].update(status="Implemented", modern_artifact=["modern/Orders.cs"])
        write(self.root / "parity" / "parity-matrix.yaml", self.matrix)
        errors = self.run_check()
        self.assertTrue(any("missing from parity matrix: BR-001" in error for error in errors))
        self.assertTrue(any("phantom progress" in error for error in errors))

    def test_ledger_unknown_id_and_missing_reason(self) -> None:
        write(self.root / "parity" / "coverage-ledger.yaml", {
            "generated": "2026-01-01", "method": "fixture",
            "populations": [{"kind": "controller", "enumeration": "fixture", "total": 1}],
            "entries": [
                {"source": "legacy/Orders.cs", "kind": "controller", "status": "mapped", "ids": ["FEAT-999"]},
                {"source": "legacy", "kind": "tool", "status": "out-of-scope"},
            ]})
        errors = self.run_check()
        self.assertTrue(any("unknown ID FEAT-999" in error for error in errors))
        self.assertTrue(any("ledger:" in error and "reason" in error for error in errors))

    def _commit_workspace(self) -> None:
        subprocess.run(["git", "-C", str(self.workspace), "init"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(self.workspace), "config", "user.email", "test@example.test"],
                       check=True, capture_output=True)
        subprocess.run(["git", "-C", str(self.workspace), "config", "user.name", "Test User"],
                       check=True, capture_output=True)
        subprocess.run(["git", "-C", str(self.workspace), "add", "."], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(self.workspace), "commit", "-m", "fixture"],
                       check=True, capture_output=True)


if __name__ == "__main__":
    unittest.main()
