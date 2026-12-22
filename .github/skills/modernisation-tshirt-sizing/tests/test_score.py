"""Synthetic consistency tests, not empirical delivery calibration.

Run: python -m unittest discover -s .\\tests -p "test_*.py"
"""

from __future__ import annotations

from contextlib import redirect_stderr
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from score import ANCHORS, GATES, REGISTRY_KINDS, assessment_path, band, main, registry_ids, score, workspace_path


def area(
    index: int = 1,
    ai: list[int] | None = None,
    human: list[int] | None = None,
    *,
    category: str = "behaviour",
    depth: str = "Moderate",
    impacts: list[str] | None = None,
) -> dict[str, object]:
    return {
        "id": f"AREA-{index:03}", "component": "COMP-001",
        "category": category, "depth": depth,
        "deliverableKey": f"deliverable-{index}",
        "description": "Synthetic bounded delivery area",
        "acceptance": "Synthetic acceptance boundary",
        "catalogueIds": ["FEAT-001"], "evidenceIds": ["E-catalogue", "E-target-state", "E-features"],
        "impacts": impacts if impacts is not None else ["baseline"],
        "rationale": "Synthetic anchor judgement; not a measured application",
        "ai": ai if ai is not None else [3, 5],
        "human": human if human is not None else [3, 5],
    }


class SizingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.workspace = Path(self.temporary.name)
        self.assessments = self.workspace / "Assessments"
        self.assessments.mkdir()
        self.run = self.assessments / "sizing" / "app" / "option" / "run"
        self.run.mkdir(parents=True)
        self.evidence = []
        for role in ("catalogue", "current-state", "target-state", "loc", "decision", "execution"):
            path = self.assessments / f"{role}.txt"
            path.write_text(f"Synthetic {role} evidence, not a real application", encoding="utf-8")
            self.evidence.append({
                "id": f"E-{role}", "role": role,
                "path": str(path.relative_to(self.workspace)),
                "revision": "synthetic-revision-1", "locator": "Synthetic test claim",
            })
        registries = []
        for kind, prefix in REGISTRY_KINDS.items():
            path = self.assessments / f"{kind}.yaml"
            path.write_text(f"{kind}:\n  - id: {prefix}-001\n    name: Synthetic application-only item\n",
                            encoding="utf-8")
            self.evidence.insert(-1, {
                "id": f"E-{kind}", "role": "catalogue",
                "path": str(path.relative_to(self.workspace)),
                "revision": "synthetic-revision-1", "locator": f"{prefix}-001",
            })
            registries.append({
                "component": "COMP-001", "kind": kind, "evidenceId": f"E-{kind}",
                "items": [{
                    "catalogueId": f"{prefix}-001", "outcome": "not-applicable", "areaIds": [],
                    "rationale": "Synthetic application-only behaviour; no database change in this option",
                }],
            })
        self.data = {
            "schemaVersion": "1.1", "application": "Synthetic application",
            "option": "Synthetic option", "scope": "One bounded capability",
            "exclusions": [], "aiWorkflow": "Synthetic model/tool/test workflow",
            "gates": {key: True for key in GATES} | {"executionValidated": False},
            "evidence": deepcopy(self.evidence[:-1]),
            "components": [{"id": "COMP-001", "disposition": "Refactor"}],
            "workAreas": [area()], "openQuestions": [], "criticalPathNotes": [],
            "databaseReview": {
                "change": "none", "rationale": "Synthetic option retains the database unchanged",
                "registries": registries,
            },
        }

    def result(self, **changes: object) -> dict[str, object]:
        return score({**self.data, **changes}, self.workspace)

    def database_work_review(self, rows: list[dict[str, object]]) -> dict[str, object]:
        review = deepcopy(self.data["databaseReview"])
        review["change"] = "migration"
        review["rationale"] = "Synthetic database migration with explicitly mapped work"
        for registry in review["registries"]:
            for item in registry["items"]:
                refs = [row["id"] for row in rows
                        if "database" in row["impacts"] and item["catalogueId"] in row["catalogueIds"]]
                if refs:
                    item.update(outcome="work", areaIds=refs, rationale="Work includes migration and verification")
        return review

    def test_complete_assessment_is_small_medium_confidence_uncalibrated(self) -> None:
        result = self.result()
        self.assertEqual((result["status"], result["size"]), ("estimated", "S"))
        self.assertEqual(result["confidence"], "Medium")
        self.assertEqual(result["calibration"], "uncalibrated")
        self.assertEqual(result["archetype"], "Behaviour-led")
        self.assertIsNone(result["aiTokenWork"]["tokens"])
        self.assertIsNone(result["humanWork"]["personDays"])

    def test_exact_band_boundaries(self) -> None:
        expected = {
            0: "No delivery work", 1: "S", 8: "S", 9: "M", 21: "M",
            22: "L", 55: "L", 56: "XL", 144: "XL", 145: "exceeds-rubric",
        }
        for value, label in expected.items():
            with self.subTest(value=value):
                self.assertEqual(band(value), label)

    def test_interval_crossing_boundary_is_not_collapsed(self) -> None:
        result = self.result(workAreas=[area(ai=[8, 13], human=[3, 5])])
        self.assertEqual(result["sizeRange"], ["S", "M"])
        self.assertIsNone(result["size"])

    def test_human_and_ai_axes_are_not_summed(self) -> None:
        result = self.result(workAreas=[area(ai=[8, 8], human=[8, 8])])
        self.assertEqual(result["size"], "S")
        self.assertEqual(result["aiTokenWork"]["fullBounds"], [8, 8])
        self.assertEqual(result["humanWork"]["fullBounds"], [8, 8])

    def test_human_work_can_dominate_ai_friendly_change(self) -> None:
        rows = [area(i, ai=[1, 1], human=[13, 13]) for i in range(1, 4)]
        result = self.result(workAreas=rows)
        self.assertEqual(result["size"], "L")
        self.assertEqual(result["aiTokenWork"]["sizeRange"], ["S", "S"])
        self.assertEqual(result["humanWork"]["sizeRange"], ["L", "L"])

    def test_more_known_work_never_reduces_delivery_bounds(self) -> None:
        rows = []
        previous = 0
        for i in range(1, 20):
            rows.append(area(i, ai=[3, 5], human=[5, 8]))
            result = self.result(workAreas=rows)
            high = max(result["aiTokenWork"]["knownSubtotal"][1],
                       result["humanWork"]["knownSubtotal"][1])
            self.assertGreaterEqual(high, previous)
            previous = high

    def test_anchor_increases_never_reduce_bounds(self) -> None:
        previous = 0
        for anchor in sorted(ANCHORS - {0}):
            result = self.result(workAreas=[area(ai=[anchor, anchor], human=[1, 1])])
            self.assertGreaterEqual(result["aiTokenWork"]["fullBounds"][1], previous)
            previous = anchor

    def test_database_stored_rules_add_incremental_work(self) -> None:
        baseline = area(ai=[5, 5], human=[5, 5])
        translation = area(2, ai=[8, 8], human=[8, 8],
                           category="behaviour", depth="Deep", impacts=["database"])
        reconciliation = area(3, ai=[5, 5], human=[13, 13],
                              category="entities", impacts=["database"])
        self.assertEqual(self.result(workAreas=[baseline])["size"], "S")
        rows = [baseline, translation, reconciliation]
        result = self.result(workAreas=rows, databaseReview=self.database_work_review(rows))
        self.assertEqual(result["sizeRange"], ["L", "L"])
        self.assertEqual(result["changeDepth"], "Deep")

    def test_shared_database_integration_tag_is_not_double_counted(self) -> None:
        single_rows = [area(impacts=["database"])]
        shared_rows = [area(impacts=["database", "integration"])]
        review = self.database_work_review(single_rows)
        single = self.result(workAreas=single_rows, databaseReview=review)
        shared = self.result(workAreas=shared_rows, databaseReview=review)
        self.assertEqual(single["aiTokenWork"], shared["aiTokenWork"])
        self.assertEqual(single["humanWork"], shared["humanWork"])

    def test_more_distinct_changed_integrations_add_work(self) -> None:
        rows = [area(i, ai=[5, 5], human=[8, 8], category="integrations",
                     impacts=["integration"]) for i in range(1, 5)]
        result = self.result(workAreas=rows)
        self.assertEqual(result["size"], "L")
        self.assertEqual(result["archetype"], "Integration-led")

    def test_catalogue_count_is_not_an_effort_multiplier(self) -> None:
        row = area()
        row["catalogueIds"] = [f"DO-{i:03}" for i in range(1, 501)]
        grouped = self.result(workAreas=[row])
        self.assertEqual(grouped["sizeRange"], self.result()["sizeRange"])
        self.assertEqual(grouped["aiTokenWork"], self.result()["aiTokenWork"])

    def test_security_findings_can_share_one_remediation(self) -> None:
        row = area(category="security")
        row["catalogueIds"] = [f"FINDING-{i:03}" for i in range(1, 40)]
        result = self.result(workAreas=[row])
        self.assertEqual(result["archetype"], "Assurance-led")
        self.assertEqual(result["humanWork"]["knownSubtotal"], [3, 5])

    def test_disposition_label_is_not_a_multiplier(self) -> None:
        for disposition in ("Rehost", "Replatform", "Refactor", "Rebuild", "Retire", "Re-architect"):
            with self.subTest(disposition=disposition):
                self.assertEqual(self.result(components=[
                    {"id": "COMP-001", "disposition": disposition}
                ])["sizeRange"], self.result()["sizeRange"])

    def test_large_shallow_rehost_can_exceed_tiny_deep_rebuild(self) -> None:
        tiny = self.result(workAreas=[area(ai=[1, 1], human=[1, 1], depth="Deep")],
                           components=[{"id": "COMP-001", "disposition": "Rebuild"}])
        large = self.result(
            workAreas=[area(i, ai=[8, 8], human=[13, 13], category="platform", depth="Shallow")
                       for i in range(1, 7)],
            components=[{"id": "COMP-001", "disposition": "Rehost"}],
        )
        self.assertEqual((tiny["size"], tiny["changeDepth"]), ("S", "Deep"))
        self.assertEqual((large["size"], large["changeDepth"]), ("XL", "Shallow"))

    def test_hybrid_dispositions_and_alias_are_preserved(self) -> None:
        result = self.result(components=[
            {"id": "COMP-001", "disposition": "Rearchitect"},
            {"id": "COMP-002", "disposition": "Retain"},
        ])
        self.assertEqual(result["components"], [
            {"id": "COMP-001", "disposition": "Re-architect"},
            {"id": "COMP-002", "disposition": "Retain"},
        ])
        self.assertEqual(result["modernisationStrategy"], {
            "strategy": "Mixed",
            "dispositions": ["Re-architect", "Retain"],
            "includesProgrammeExtension": True,
            "targetConfirmed": True,
        })

    def test_each_of_six_rs_has_an_explicit_strategy_summary(self) -> None:
        for disposition in ("Rehost", "Replatform", "Refactor", "Rebuild", "Retire", "Retain"):
            with self.subTest(disposition=disposition):
                result = self.result(components=[
                    {"id": "COMP-001", "disposition": disposition},
                    {"id": "COMP-002", "disposition": disposition},
                ])
                self.assertEqual(result["modernisationStrategy"], {
                    "strategy": disposition,
                    "dispositions": [disposition],
                    "includesProgrammeExtension": False,
                    "targetConfirmed": True,
                })

    def test_strategy_summary_is_stable_across_component_order(self) -> None:
        components = [
            {"id": "COMP-001", "disposition": "Refactor"},
            {"id": "COMP-002", "disposition": "Rehost"},
        ]
        first = self.result(components=components)
        second = self.result(components=list(reversed(components)))
        self.assertEqual(first["modernisationStrategy"], second["modernisationStrategy"])
        self.assertEqual(first["modernisationStrategy"]["strategy"], "Mixed")

    def test_unconfirmed_target_is_not_reported_as_confirmed_strategy(self) -> None:
        gates = {key: True for key in GATES} | {"executionValidated": False, "targetConfirmed": False}
        result = self.result(gates=gates)
        self.assertFalse(result["modernisationStrategy"]["targetConfirmed"])
        self.assertEqual(result["status"], "withheld")

    def test_user_supplied_loc_and_target_records_can_be_referenced(self) -> None:
        target = self.run / "target-state" / "target.json"
        target.parent.mkdir(parents=True)
        target.write_text(json.dumps({
            "origin": "user-provided", "target": "Synthetic confirmed target",
            "date": "2026-10-27", "sourceRevision": "synthetic-revision-1",
        }), encoding="utf-8")
        loc = target.parent.parent / "loc-manual.json"
        loc.write_text(json.dumps({
            "origin": "user-provided", "count": 12000, "accuracy": "measured",
            "scope": "Synthetic application", "date": "2026-10-27",
            "sourceRevision": "synthetic-revision-1", "exclusions": ["vendor code"],
        }), encoding="utf-8")
        evidence = deepcopy(self.evidence[:-1])
        for item in evidence:
            if item["role"] == "loc":
                item["path"] = str(loc.relative_to(self.workspace))
                item["locator"] = "User-entered count and scope; not independently measured"
            elif item["role"] == "target-state":
                item["path"] = str(target.relative_to(self.workspace))
                item["locator"] = "User-supplied target; confirmation referenced separately"
        result = self.result(evidence=evidence)
        self.assertEqual(result["status"], "estimated")
        self.assertEqual(result["size"], "S")
        self.assertTrue(any(item["path"] == str(loc.relative_to(self.workspace))
                            for item in result["evidence"]))

    def test_depth_and_size_are_independent(self) -> None:
        shallow = self.result(workAreas=[area(depth="Shallow")])
        deep = self.result(workAreas=[area(depth="Deep")])
        self.assertEqual(shallow["size"], deep["size"])
        self.assertNotEqual(shallow["changeDepth"], deep["changeDepth"])

    def test_mixed_archetype_on_exact_tie(self) -> None:
        result = self.result(workAreas=[area(), area(2, category="entities")])
        self.assertEqual(result["archetype"], "Mixed")

    def test_critical_path_waiting_does_not_inflate_work(self) -> None:
        result = self.result(criticalPathNotes=["External test slot may take three months"])
        self.assertEqual(result["sizeRange"], self.result()["sizeRange"])
        self.assertEqual(len(result["criticalPathNotes"]), 1)

    def test_unmeasured_age_or_loc_claim_does_not_inflate_work(self) -> None:
        before = self.result()
        self.evidence[0]["locator"] = "Very old application, large LOC; scope unchanged"
        after = self.result(evidence=self.evidence[:-1])
        self.assertEqual(before["sizeRange"], after["sizeRange"])

    def test_unknown_work_withholds_full_size_but_keeps_subtotal(self) -> None:
        row = area(2)
        row["ai"] = None
        row["human"] = None
        result = self.result(workAreas=[area(), row])
        self.assertEqual((result["status"], result["estimateKind"]), ("withheld", "subtotal"))
        self.assertIsNone(result["sizeRange"])
        self.assertIsNone(result["aiTokenWork"]["fullBounds"])
        self.assertEqual(result["aiTokenWork"]["knownSubtotal"], [3, 5])
        self.assertEqual(result["unknownAreaIds"], ["AREA-002"])
        self.assertEqual(result["confidence"], "Low")

    def test_one_unknown_axis_does_not_masquerade_as_full_estimate(self) -> None:
        row = area()
        row["human"] = None
        result = self.result(workAreas=[row])
        self.assertEqual(result["status"], "withheld")
        self.assertEqual(result["aiTokenWork"]["knownSubtotal"], [3, 5])
        self.assertIsNone(result["aiTokenWork"]["fullBounds"])

    def test_all_unknown_has_not_estimable_kind(self) -> None:
        row = area()
        row["ai"] = row["human"] = None
        result = self.result(workAreas=[row])
        self.assertEqual(result["estimateKind"], "not-estimable")

    def test_each_unmet_gate_withholds(self) -> None:
        for gate in GATES:
            with self.subTest(gate=gate):
                gates = {key: True for key in GATES} | {"executionValidated": False, gate: False}
                result = self.result(gates=gates)
                self.assertEqual(result["status"], "withheld")
                self.assertEqual(result["confidence"], "Low")

    def test_missing_each_required_role_withholds(self) -> None:
        for role in ("catalogue", "current-state", "target-state", "loc", "decision"):
            with self.subTest(role=role):
                result = self.result(evidence=[entry for entry in self.evidence[:-1]
                                              if entry["role"] != role],
                                     workAreas=[],
                                     databaseReview={**self.data["databaseReview"], "registries": []})
                self.assertEqual(result["status"], "withheld")
                self.assertIn(f"Missing evidence role: {role}", result["limitations"])

    def test_bounded_material_question_lowers_confidence_not_invented_size(self) -> None:
        result = self.result(openQuestions=["Test window uncertain; included bounds cover active effort"])
        self.assertEqual(result["status"], "estimated")
        self.assertEqual(result["confidence"], "Low")
        self.assertEqual(result["sizeRange"], self.result()["sizeRange"])

    def test_high_confidence_requires_execution_evidence(self) -> None:
        gates = {key: True for key in GATES} | {"executionValidated": True}
        with self.assertRaisesRegex(ValueError, "requires relevant execution evidence"):
            self.result(gates=gates)
        result = self.result(gates=gates, evidence=self.evidence)
        self.assertEqual(result["confidence"], "High")
        self.assertEqual(result["calibration"], "uncalibrated")

    def test_no_work_retain_is_not_small(self) -> None:
        result = self.result(workAreas=[], components=[{"id": "COMP-001", "disposition": "Retain"}])
        self.assertEqual(result["status"], "not-applicable")
        self.assertIsNone(result["size"])
        self.assertIsNone(result["changeDepth"])

    def test_empty_changed_option_is_withheld(self) -> None:
        self.assertEqual(self.result(workAreas=[])["status"], "withheld")

    def test_outsize_is_not_saturated_at_xl(self) -> None:
        result = self.result(workAreas=[area(i, ai=[13, 13], human=[13, 13])
                                      for i in range(1, 13)])
        self.assertEqual(result["status"], "exceeds-rubric")
        self.assertIsNone(result["size"])
        self.assertEqual(result["aiTokenWork"]["fullBounds"], [156, 156])

    def test_zero_ai_work_and_optional_work_are_valid(self) -> None:
        result = self.result(workAreas=[area(ai=[0, 0], human=[3, 5])])
        self.assertEqual(result["size"], "S")
        optional = self.result(workAreas=[area(ai=[0, 3], human=[0, 5])])
        self.assertEqual(optional["sizeRange"], ["No delivery work", "S"])
        self.assertIsNone(optional["size"])

    def test_zero_work_row_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "no work"):
            self.result(workAreas=[area(ai=[0, 0], human=[0, 0])])

    def test_duplicate_area_and_normalised_deliverable_are_rejected(self) -> None:
        for other in (area(), {**area(2), "deliverableKey": "  DELIVERABLE-1 "}):
            with self.subTest(other=other["id"]), self.assertRaisesRegex(ValueError, "Duplicate"):
                self.result(workAreas=[area(), other])

    def test_invalid_bounds_rejected(self) -> None:
        for invalid in ([5, 3], [-1, 3], [3, 4], [True, 5], [3.0, 5], [1], "small"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                row = area()
                row["ai"] = invalid
                self.result(workAreas=[row])

    def test_unknown_fields_or_missing_fields_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "unexpected"):
            self.result(legacyAgeMultiplier=2)
        data = deepcopy(self.data)
        del data["scope"]
        with self.assertRaisesRegex(ValueError, "missing"):
            score(data, self.workspace)
        row = area()
        row["severityMultiplier"] = 5
        with self.assertRaisesRegex(ValueError, "unexpected"):
            self.result(workAreas=[row])

    def test_invalid_gate_types_rejected(self) -> None:
        gates = {key: True for key in GATES} | {"executionValidated": False, "rubricAccepted": 1}
        with self.assertRaisesRegex(ValueError, "boolean"):
            self.result(gates=gates)

    def test_unknown_component_category_depth_and_evidence_rejected(self) -> None:
        for key, value in (("component", "absent"), ("category", "age"),
                           ("depth", "XL"), ("evidenceIds", ["absent"]), ("impacts", [])):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.result(workAreas=[{**area(), key: value}])

    def test_duplicate_evidence_and_components_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "Duplicate evidence"):
            self.result(evidence=self.evidence[:-1] + [self.evidence[0]])
        with self.assertRaisesRegex(ValueError, "Duplicate component"):
            self.result(components=[{"id": "COMP-001", "disposition": "Refactor"}] * 2)

    def test_unknown_disposition_is_not_forced_to_a_known_r(self) -> None:
        with self.assertRaisesRegex(ValueError, "unsupported disposition"):
            self.result(components=[{"id": "COMP-001", "disposition": "Replace"}])

    def test_generated_paths_under_each_repository_assessments_are_accepted(self) -> None:
        relative = Path("Assessments") / "sizing" / "app" / "option" / "run" / "result.json"
        for repository in ("RepoA", "RepoB", "RepoC"):
            workspace = self.workspace / repository
            for path in (relative, workspace / relative):
                with self.subTest(repository=repository, path=path):
                    self.assertEqual(assessment_path(path, workspace), (workspace / relative).resolve())

    def test_generated_paths_outside_assessments_rejected(self) -> None:
        for path in (Path("outside.txt"), Path("assessment") / "result.json",
                     self.workspace / "outside.txt", Path("Assessments"),
                     Path("Assessments") / ".." / "assessment" / "result.json"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "inside Assessments"):
                assessment_path(path, self.workspace)

    def test_evidence_paths_cannot_escape_workspace(self) -> None:
        for path in (Path("..") / "outside.txt", self.workspace.parent / "outside.txt"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "inside the workspace"):
                workspace_path(path, self.workspace)

    def test_confirmed_alternative_source_location_is_accepted(self) -> None:
        alternative = self.workspace / "confirmed-inputs"
        alternative.mkdir()
        evidence = deepcopy(self.evidence[:-1])
        for entry in evidence:
            source = self.workspace / entry["path"]
            destination = alternative / source.name
            destination.write_bytes(source.read_bytes())
            entry["path"] = str(destination.relative_to(self.workspace))
        result = self.result(evidence=evidence)
        self.assertEqual(result["status"], "estimated")
        self.assertEqual(result["databaseReview"]["coverageStatus"], "complete")

    def test_absolute_evidence_path_rejected(self) -> None:
        evidence = deepcopy(self.evidence[:-1])
        evidence[0]["path"] = str(self.assessments / "catalogue.txt")
        with self.assertRaisesRegex(ValueError, "workspace-relative"):
            self.result(evidence=evidence)

    def test_missing_evidence_file_rejected(self) -> None:
        evidence = deepcopy(self.evidence[:-1])
        evidence[0]["path"] = str(Path("Assessments") / "missing.txt")
        with self.assertRaisesRegex(ValueError, "does not exist"):
            self.result(evidence=evidence)

    def test_evidence_hash_changes_when_artifact_changes(self) -> None:
        before = self.result()["evidence"][0]["sha256"]
        (self.assessments / "catalogue.txt").write_text("Changed synthetic evidence", encoding="utf-8")
        self.assertNotEqual(before, self.result()["evidence"][0]["sha256"])

    def test_cli_writes_persistent_result_without_modifying_input(self) -> None:
        source = self.run / "input.json"
        output = self.run / "result.json"
        source.write_text(json.dumps(self.data), encoding="utf-8")
        original = source.read_bytes()
        self.assertEqual(main([str(source), "--workspace", str(self.workspace),
                               "--output", str(output)]), 0)
        result = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(result["size"], "S")
        self.assertEqual(len(result["inputSha256"]), 64)
        self.assertEqual(source.read_bytes(), original)
        self.assertTrue(result["generatedAt"].endswith("+00:00"))

    def test_cli_rejects_legacy_assessment_input_and_output_paths(self) -> None:
        source = self.run / "input.json"
        source.write_text(json.dumps(self.data), encoding="utf-8")
        legacy = self.workspace / "assessment"
        for input_path, output in (
            (legacy / "input.json", self.run / "result.json"),
            (source, legacy / "result.json"),
        ):
            with self.subTest(input=input_path, output=output), self.assertLogs("score", level="ERROR") as logs:
                self.assertEqual(main([str(input_path), "--workspace", str(self.workspace),
                                       "--output", str(output)]), 2)
            self.assertIn("inside Assessments", "\n".join(logs.output))
            self.assertFalse(output.exists())

    def test_cli_refuses_existing_result_and_input_overwrite(self) -> None:
        source = self.run / "input.json"
        source.write_text(json.dumps(self.data), encoding="utf-8")
        existing = self.run / "existing-result.json"
        existing.write_text("Existing result must not change", encoding="utf-8")
        for output in (source, existing, self.assessments / "catalogue.txt"):
            before = output.read_bytes()
            with self.subTest(output=output), self.assertLogs("score", level="ERROR"):
                self.assertEqual(main([str(source), "--workspace", str(self.workspace),
                                       "--output", str(output)]), 2)
                self.assertEqual(output.read_bytes(), before)

    def test_cli_invalid_json_and_output_location_are_errors(self) -> None:
        source = self.run / "bad.json"
        source.write_text("{", encoding="utf-8")
        for output in (self.run / "result.json", self.workspace / "outside.json",
                       self.assessments / "result.json"):
            with self.subTest(output=output), self.assertLogs("score", level="ERROR"):
                self.assertEqual(main([str(source), "--workspace", str(self.workspace),
                                       "--output", str(output)]), 2)
                self.assertFalse(output.exists())

    def test_cli_missing_file_is_explicit_error(self) -> None:
        with self.assertLogs("score", level="ERROR"):
            self.assertEqual(main([str(self.run / "absent.json"),
                                   "--workspace", str(self.workspace),
                                   "--output", str(self.run / "result.json")]), 2)

    def test_cli_missing_arguments_are_configuration_error(self) -> None:
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as caught:
            main([])
        self.assertEqual(caught.exception.code, 2)

    def test_bundled_template_withholds_instead_of_claiming_success(self) -> None:
        template = Path(__file__).resolve().parents[1] / "assets" / "input.template.json"
        result = score(json.loads(template.read_text(encoding="utf-8")), self.workspace)
        self.assertEqual(result["status"], "withheld")
        self.assertEqual(result["estimateKind"], "not-estimable")
        self.assertIsNone(result["size"])
        self.assertEqual(result["confidence"], "Low")

    def test_unknown_schema_version_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "schemaVersion"):
            self.result(schemaVersion="2.0")

    def test_old_schema_does_not_silently_bypass_database_review(self) -> None:
        with self.assertRaisesRegex(ValueError, "migrating 1.0"):
            self.result(schemaVersion="1.0")
        data = deepcopy(self.data)
        del data["databaseReview"]
        with self.assertRaisesRegex(ValueError, "databaseReview"):
            score(data, self.workspace)

    def test_omitted_database_review_blocks_even_when_manual_gates_are_true(self) -> None:
        review = deepcopy(self.data["databaseReview"])
        review["registries"][0]["items"] = []
        result = self.result(databaseReview=review)
        self.assertEqual(result["status"], "withheld")
        self.assertEqual(result["databaseReview"]["coverageStatus"], "incomplete")
        self.assertIn("Unreviewed database impact: COMP-001/business_rules/BR-001", result["limitations"])
        self.assertEqual(result["humanWork"]["knownSubtotal"], [3, 5])
        self.assertTrue(all(result["gates"][key] for key in GATES))

    def test_new_stored_rule_in_registry_cannot_disappear_from_review(self) -> None:
        path = self.assessments / "business_rules.yaml"
        with path.open("a", encoding="utf-8") as stream:
            stream.write("  - id: BR-002\n    name: Stored procedure requires migration\n")
        result = self.result()
        self.assertEqual(result["status"], "withheld")
        self.assertIn("Unreviewed database impact: COMP-001/business_rules/BR-002", result["limitations"])

    def test_work_without_ledger_mapping_withholds(self) -> None:
        review = deepcopy(self.data["databaseReview"])
        review["change"] = "migration"
        review["registries"][0]["items"][0]["outcome"] = "work"
        result = self.result(databaseReview=review)
        self.assertEqual(result["status"], "withheld")
        self.assertIn("Unmapped database work: COMP-001/business_rules/BR-001", result["limitations"])

    def test_unknown_database_concern_withholds_full_size(self) -> None:
        review = deepcopy(self.data["databaseReview"])
        review["registries"][0]["items"][0]["outcome"] = "unknown"
        result = self.result(databaseReview=review)
        self.assertEqual(result["status"], "withheld")
        self.assertEqual(result["confidence"], "Low")
        self.assertIsNone(result["sizeRange"])

    def test_unknown_database_scope_withholds(self) -> None:
        result = self.result(databaseReview={**self.data["databaseReview"], "change": "unknown"})
        self.assertEqual(result["status"], "withheld")
        self.assertIn("Database change scope is unknown", result["limitations"])

    def test_database_change_cannot_claim_all_work_is_unchanged(self) -> None:
        for change in ("compatibility", "migration"):
            with self.subTest(change=change):
                result = self.result(databaseReview={**self.data["databaseReview"], "change": change})
                self.assertEqual(result["status"], "withheld")
                self.assertIn("Database change requires mapped database work", result["limitations"])

    def test_unchanged_database_requires_review_but_adds_no_automatic_points(self) -> None:
        review = deepcopy(self.data["databaseReview"])
        for registry in review["registries"]:
            registry["items"][0].update(
                outcome="unchanged", rationale="Source and target retain this database behaviour; validation is in baseline",
            )
        result = self.result(databaseReview=review)
        self.assertEqual(result["databaseReview"]["coverageStatus"], "complete")
        self.assertEqual(result["status"], "estimated")
        self.assertEqual(result["humanWork"]["knownSubtotal"], [3, 5])

    def test_all_six_registry_kinds_required_for_every_component(self) -> None:
        for kind in REGISTRY_KINDS:
            with self.subTest(kind=kind):
                review = deepcopy(self.data["databaseReview"])
                review["registries"] = [item for item in review["registries"] if item["kind"] != kind]
                result = self.result(databaseReview=review)
                self.assertEqual(result["status"], "withheld")
                self.assertIn(f"Missing registry review: COMP-001/{kind}", result["limitations"])
        result = self.result(components=[
            {"id": "COMP-001", "disposition": "Refactor"}, {"id": "COMP-002", "disposition": "Rehost"},
        ])
        self.assertIn("Missing registry review: COMP-002/business_rules", result["limitations"])

    def test_shared_multi_registry_fix_scores_once(self) -> None:
        row = area(ai=[5, 5], human=[8, 8], impacts=["database", "integration"])
        row["catalogueIds"] = [f"{prefix}-001" for prefix in REGISTRY_KINDS.values()]
        row["evidenceIds"] += [f"E-{kind}" for kind in REGISTRY_KINDS if kind != "features"]
        result = self.result(workAreas=[row], databaseReview=self.database_work_review([row]))
        self.assertEqual(result["databaseReview"]["coverageStatus"], "complete")
        self.assertEqual(result["status"], "estimated")
        self.assertEqual(result["aiTokenWork"]["knownSubtotal"], [5, 5])
        self.assertEqual(result["humanWork"]["knownSubtotal"], [8, 8])

    def test_mapping_must_match_component_database_tag_item_and_evidence(self) -> None:
        rows = [area(impacts=["database"])]
        review = self.database_work_review(rows)
        for field, value in (("impacts", ["baseline"]), ("catalogueIds", []),
                             ("evidenceIds", ["E-target-state"])):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "must match"):
                self.result(workAreas=[{**rows[0], field: value}], databaseReview=review)
        components = self.data["components"] + [{"id": "COMP-002", "disposition": "Refactor"}]
        with self.assertRaisesRegex(ValueError, "must match"):
            self.result(workAreas=[{**rows[0], "component": "COMP-002"}],
                        databaseReview=review, components=components)

    def test_unknown_work_area_is_an_explicit_error(self) -> None:
        rows = [area(impacts=["database"])]
        review = self.database_work_review(rows)
        review["registries"][3]["items"][0]["areaIds"] = ["AREA-MISSING"]
        with self.assertRaisesRegex(ValueError, "unknown work area"):
            self.result(workAreas=rows, databaseReview=review)

    def test_database_area_cannot_exist_outside_reconciliation(self) -> None:
        result = self.result(workAreas=[area(impacts=["database"])])
        self.assertEqual(result["status"], "withheld")
        self.assertIn("Unreconciled database work area: AREA-001", result["limitations"])

    def test_false_no_change_cannot_contain_mapped_database_work(self) -> None:
        rows = [area(impacts=["database"])]
        review = self.database_work_review(rows)
        review["change"] = "none"
        with self.assertRaisesRegex(ValueError, "contradicts"):
            self.result(workAreas=rows, databaseReview=review)

    def test_review_requires_real_unique_registry_items_and_rationales(self) -> None:
        for field, value in (("catalogueId", "BR-999"), ("rationale", ""),
                             ("outcome", "ignore"), ("areaIds", ["AREA-001"])):
            with self.subTest(field=field), self.assertRaises(ValueError):
                review = deepcopy(self.data["databaseReview"])
                review["registries"][0]["items"][0][field] = value
                self.result(databaseReview=review)
        review = deepcopy(self.data["databaseReview"])
        review["registries"][0]["items"] *= 2
        with self.assertRaisesRegex(ValueError, "duplicate registry item"):
            self.result(databaseReview=review)

    def test_missing_registry_files_and_wrong_evidence_are_not_silenced(self) -> None:
        review = deepcopy(self.data["databaseReview"])
        review["registries"][0]["evidenceId"] = "E-target-state"
        with self.assertRaisesRegex(ValueError, "requires catalogue evidence"):
            self.result(databaseReview=review)
        review["registries"][0]["evidenceId"] = "E-catalogue"
        with self.assertRaisesRegex(ValueError, "requires .json, .yaml or .yml"):
            self.result(databaseReview=review)

    def test_duplicate_registry_review_is_rejected(self) -> None:
        review = deepcopy(self.data["databaseReview"])
        review["registries"].append(deepcopy(review["registries"][0]))
        with self.assertRaisesRegex(ValueError, "Duplicate registry review"):
            self.result(databaseReview=review)

    def test_registry_inventory_supports_json_block_and_inline_yaml(self) -> None:
        path = self.assessments / "registry.yaml"
        path.write_text("dependencies:\n  - {id: DEP-001, name: Example}\n", encoding="utf-8")
        self.assertEqual(registry_ids(path, "dependencies"), {"DEP-001"})
        path.write_text("business_rules:\n- id: 'BR-001'\n  name: Rule\n", encoding="utf-8")
        self.assertEqual(registry_ids(path, "business_rules"), {"BR-001"})
        path = path.with_suffix(".json")
        path.write_text('{"entities": [{"id": "ENT-001"}, {"id": "ENT-002"}]}', encoding="utf-8")
        self.assertEqual(registry_ids(path, "entities"), {"ENT-001", "ENT-002"})

    def test_empty_registry_is_explicit_not_a_failed_parse(self) -> None:
        path = self.assessments / "registry.yaml"
        path.write_text("business_rules: []\n", encoding="utf-8")
        self.assertEqual(registry_ids(path, "business_rules"), set())
        path.write_text("business_rules:\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "no readable registry rows"):
            registry_ids(path, "business_rules")

    def test_unsupported_layout_and_duplicate_ids_are_rejected(self) -> None:
        path = self.assessments / "registry.yaml"
        for content in (
            "business_rules:\n  - name: Example\n    id: BR-001\n",
            "business_rules:\n  - id: BR-001\n  - id: BR-001\n",
            "business_rules:\n  - id: ENT-001\n",
            "entities:\n  - id: ENT-001\n",
        ):
            with self.subTest(content=content), self.assertRaises(ValueError):
                path.write_text(content, encoding="utf-8")
                registry_ids(path, "business_rules")

    def test_extra_supplied_registry_cannot_be_ignored(self) -> None:
        path = self.assessments / "extra.yaml"
        path.write_text("business_rules:\n  - id: BR-900\n    name: External stored rule\n", encoding="utf-8")
        evidence = deepcopy(self.evidence[:-1]) + [{
            "id": "E-extra", "role": "catalogue", "path": str(path.relative_to(self.workspace)),
            "revision": "synthetic-revision-1", "locator": "BR-900",
        }]
        result = self.result(evidence=evidence)
        self.assertEqual(result["status"], "withheld")
        self.assertIn("Unreconciled catalogue file: E-extra", result["limitations"])

    def test_detailed_input_and_review_are_preserved_in_cli_output(self) -> None:
        source = self.run / "input.json"
        output = self.run / "result.json"
        source.write_text(json.dumps(self.data), encoding="utf-8")
        self.assertEqual(main([str(source), "--workspace", str(self.workspace), "--output", str(output)]), 0)
        result = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(result["schemaVersion"], "1.1")
        self.assertEqual(result["databaseReview"]["registries"], self.data["databaseReview"]["registries"])
        self.assertEqual(result["databaseReview"]["coverageStatus"], "complete")


if __name__ == "__main__":
    unittest.main()
