"""Positive and negative contract fixtures with no application-code execution."""

from __future__ import annotations

import importlib.util
from html import escape
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace

from fixtures import (
    ai_usage_fixture, assessment_fixture, brief_fixture, evidence_fixture, plan_fixture, report_fixture,
    scorecard_fixture,
    alignment_fixture,
)

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "validate.py"
HTML_TEMPLATE = SCRIPT.parent.parent.parent / "modernisation-options-assessment" / "assets" / "assessment.template.html"
SPEC = importlib.util.spec_from_file_location("assessment_validator", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


class ContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.evidence = evidence_fixture()
        self.brief = brief_fixture()
        self.brief["status"] = "confirmed"
        self.brief["confirmation"] = {
            "provenance": "Synthetic user approval, fixture only",
            "confirmedAt": "2026-10-19T10:00:00Z",
            "contentSha256": validator.brief_digest(self.brief),
        }
        self.assessment = assessment_fixture(self.evidence, self.brief)

    def test_valid_reconciled_package(self) -> None:
        self.assertEqual([], validator.validate(self.evidence))

    def test_valid_draft_brief(self) -> None:
        self.assertEqual([], validator.validate(brief_fixture(), self.evidence))

    def test_valid_confirmed_brief(self) -> None:
        self.assertEqual([], validator.validate(self.brief, self.evidence))

    def test_valid_hybrid_assessment_with_review_and_subtotal(self) -> None:
        self.assertEqual([], validator.validate(self.assessment, self.evidence, self.brief))

    def test_unsupported_contract_version(self) -> None:
        self.evidence["schemaVersion"] = "1.0"
        self.assertTrue(validator.validate(self.evidence))

    def test_unknown_property(self) -> None:
        self.evidence["inventedField"] = "not in contract"
        self.assertTrue(validator.validate(self.evidence))

    def test_malformed_package_type_reports_error(self) -> None:
        self.evidence["packageType"] = ["not-a-string"]
        self.assertEqual(["Unknown packageType"], validator.validate(self.evidence))

    def test_required_field(self) -> None:
        del self.evidence["inputCoverage"]
        self.assertTrue(validator.validate(self.evidence))

    def test_duplicate_ids(self) -> None:
        self.evidence["sources"].append(self.evidence["sources"][0].copy())
        self.assertTrue(validator.validate(self.evidence))

    def test_broken_reference(self) -> None:
        self.evidence["components"][0]["evidenceIds"] = ["missing"]
        self.assertTrue(validator.validate(self.evidence))

    def test_missing_consolidated_dimension(self) -> None:
        self.evidence["coverage"].pop()
        self.assertTrue(validator.validate(self.evidence))

    def test_missing_tool_coverage_without_findings(self) -> None:
        self.evidence["inputCoverage"].pop()
        self.assertTrue(validator.validate(self.evidence))

    def test_contributing_coverage_must_match_cell(self) -> None:
        self.evidence["coverage"][0]["inputCoverageIds"] = [self.evidence["inputCoverage"][-1]["id"]]
        self.assertTrue(validator.validate(self.evidence))

    def test_consolidated_coverage_cannot_hide_tool_exclusions(self) -> None:
        self.evidence["coverage"][0]["inputCoverageIds"].pop()
        self.assertTrue(validator.validate(self.evidence))

    def test_unsupported_language_cannot_be_marked_assessed(self) -> None:
        row = next(row for row in self.evidence["inputCoverage"] if row["scope"] == "unsupported")
        row["status"] = "assessed"
        self.assertTrue(validator.validate(self.evidence))

    def test_review_status_controls_completion(self) -> None:
        self.evidence["status"] = "completed"
        self.assertTrue(validator.validate(self.evidence))

    def test_resolved_review_requires_evidence(self) -> None:
        self.evidence["reviews"][0]["status"] = "resolved"
        self.assertTrue(validator.validate(self.evidence))

    def test_resolved_review_history_is_retained(self) -> None:
        self.evidence["reviews"][0].update(status="resolved", resolutionEvidenceIds=["e-source"])
        self.evidence["status"] = "completed"
        self.evidence["artifacts"]["toBeReviewed"] = None
        assessment = assessment_fixture(self.evidence, self.brief)
        assessment["status"] = "completed"
        assessment["artifacts"]["toBeReviewed"] = None
        self.assertEqual([], validator.validate(assessment, self.evidence, self.brief))
        assessment["reviews"] = []
        self.assertTrue(validator.validate(assessment, self.evidence, self.brief))

    def test_source_revision_mismatch(self) -> None:
        self.brief["sources"][0]["revision"] = "other"
        self.brief["confirmation"]["contentSha256"] = validator.brief_digest(self.brief)
        self.assertTrue(validator.validate(self.brief, self.evidence))

    def test_false_matched_revision(self) -> None:
        self.evidence["inputs"][0]["assessedRevision"] = None
        self.assertTrue(validator.validate(self.evidence))

    def test_draft_brief_cannot_start_architect(self) -> None:
        self.assertTrue(validator.validate(self.assessment, self.evidence, brief_fixture()))

    def test_changed_confirmed_target_invalidates_digest(self) -> None:
        self.brief["targetAlternatives"][0]["description"] = "Changed after approval"
        self.assertTrue(validator.validate(self.brief, self.evidence))

    def test_in_progress_handoff_is_rejected(self) -> None:
        self.evidence["status"] = "in-progress"
        self.assertTrue(validator.validate(self.brief, self.evidence))

    def test_hybrid_requires_every_component_disposition(self) -> None:
        self.assessment["options"][0]["componentDispositions"].pop()
        self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))

    def test_rearchitect_is_an_explicit_seventh_disposition(self) -> None:
        self.assessment["options"][0]["componentDispositions"][0]["disposition"] = "Re-architect"
        self.assertEqual([], validator.validate(self.assessment, self.evidence, self.brief))

    def test_noncanonical_rearchitect_label_requires_mapping(self) -> None:
        self.assessment["options"][0]["componentDispositions"][0]["disposition"] = "Rearchitect"
        self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))

    def test_exact_seven_dispositions(self) -> None:
        values = validator.read_json(validator.SCHEMA_PATH)["$defs"]["disposition"]["enum"]
        self.assertEqual(
            {"Rehost", "Replatform", "Refactor", "Rebuild", "Retire", "Retain", "Re-architect"}, set(values)
        )
        self.assertEqual(7, len(values))

    def test_prior_1_1_requires_explicit_migration(self) -> None:
        self.evidence["schemaVersion"] = "1.1"
        self.assertTrue(validator.validate(self.evidence))

    def test_option_comparison_fields_are_required(self) -> None:
        for field in ["applicability", "benefits", "migrationRisks", "limitations"]:
            with self.subTest(field=field):
                value = self.assessment["options"][0].pop(field)
                self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))
                self.assessment["options"][0][field] = value

    def test_success_criterion_unknown_baseline_is_valid(self) -> None:
        self.assertIsNone(self.assessment["successCriteria"][0]["baseline"])
        self.assertEqual([], validator.validate(self.assessment, self.evidence, self.brief))

    def test_success_criterion_requires_verification_method(self) -> None:
        del self.assessment["successCriteria"][0]["verificationMethod"]
        self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))

    def test_success_criterion_references_are_checked(self) -> None:
        self.assessment["successCriteria"][0]["evidenceIds"] = ["missing"]
        self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))

    def test_confirmed_criterion_requires_approval(self) -> None:
        self.assessment["successCriteria"][0]["status"] = "confirmed"
        self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))
        self.assessment["successCriteria"][0]["confirmationProvenance"] = "Synthetic explicit criterion approval"
        self.assertEqual([], validator.validate(self.assessment, self.evidence, self.brief))

    def test_success_criteria_cannot_claim_passed(self) -> None:
        self.assessment["successCriteria"][0]["status"] = "passed"
        self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))

    def test_html_artifact_is_required(self) -> None:
        del self.assessment["artifacts"]["assessmentHtml"]
        self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))

    def populated_html(self, application: str = "Synthetic fixture") -> str:
        import re

        return re.sub(r"\{\{[A-Z_]+\}\}", lambda match: escape(application), HTML_TEMPLATE.read_text(encoding="utf-8"))

    def test_populated_html_template_passes(self) -> None:
        self.assertEqual([], validator.html_report_errors(self.populated_html()))

    def test_html_template_requires_population(self) -> None:
        self.assertTrue(validator.html_report_errors(HTML_TEMPLATE.read_text(encoding="utf-8")))

    def test_html_requires_every_section(self) -> None:
        self.assertTrue(validator.html_report_errors(self.populated_html().replace('id="success"', 'id="missing"')))

    def test_escaped_untrusted_html_remains_text(self) -> None:
        html = self.populated_html('<script>alert("synthetic")</script>')
        self.assertEqual([], validator.html_report_errors(html))
        self.assertIn("&lt;script&gt;", html)

    def test_html_rejects_active_or_external_content(self) -> None:
        snippets = [
            "<script>alert(1)</script>", '<img src="https://example.test/tracker">',
            '<p onclick="alert(1)">test</p>', '<a href="javascript:alert(1)">test</a>',
            '<style>@import "https://example.test/font";</style>',
            '<meta http-equiv="refresh" content="0;url=https://example.test">',
        ]
        for snippet in snippets:
            with self.subTest(snippet=snippet):
                self.assertTrue(validator.html_report_errors(self.populated_html().replace("</body>", snippet + "</body>")))

    def test_unrepresented_target(self) -> None:
        self.assessment["options"][0]["briefOptionIds"] = ["unknown"]
        self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))

    def test_review_history_cannot_be_silently_edited(self) -> None:
        self.assessment["reviews"][0]["suggestedResolution"] = "Changed silently"
        self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))

    def test_unknown_points_are_not_zero(self) -> None:
        self.assessment["changeAreas"][0]["pointsLow"] = 0
        self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))

    def test_estimated_null_bounds_are_rejected_without_crashing(self) -> None:
        self.assessment["changeAreas"][1]["pointsLow"] = None
        self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))

    def test_wrong_anchor(self) -> None:
        self.assessment["changeAreas"][1]["pointsHigh"] = 7
        self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))

    def test_valid_complete_estimate(self) -> None:
        self.assessment["options"][0]["changeAreaIds"] = ["a2"]
        self.assessment["changeAreas"] = [self.assessment["changeAreas"][1]]
        self.assessment["optionSummaries"][0].update(estimateKind="complete", excludedChangeAreaIds=[])
        self.assertEqual([], validator.validate(self.assessment, self.evidence, self.brief))

    def test_valid_not_estimable_summary(self) -> None:
        for area in self.assessment["changeAreas"]:
            area.update(status="not-estimable", pointsLow=None, pointsHigh=None)
        self.assessment["optionSummaries"][0].update(
            estimateKind="not-estimable", indicativePointsLow=None, indicativePointsHigh=None,
            includedChangeAreaIds=[], excludedChangeAreaIds=["a1", "a2"],
        )
        self.assertEqual([], validator.validate(self.assessment, self.evidence, self.brief))

    def test_missing_source_withholds_estimates(self) -> None:
        self.evidence["sources"][0]["access"] = "unavailable"
        self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))

    def test_material_conflict_withholds_estimate(self) -> None:
        area = self.assessment["changeAreas"][0]
        area.update(status="estimated", pointsLow=1, pointsHigh=2)
        self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))

    def test_wrong_total(self) -> None:
        self.assessment["optionSummaries"][0]["indicativePointsLow"] = 8
        self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))

    def test_duplicate_shared_area_is_rejected(self) -> None:
        self.assessment["optionSummaries"][0]["includedChangeAreaIds"] = ["a2", "a2"]
        self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))

    def test_subtotal_cannot_be_presented_as_complete(self) -> None:
        self.assessment["optionSummaries"][0]["estimateKind"] = "complete"
        self.assertTrue(validator.validate(self.assessment, self.evidence, self.brief))

    def test_template_matches_schema(self) -> None:
        template = SCRIPT.parent.parent / "assets" / "assessment-brief.template.json"
        self.assertEqual([], validator.schema_errors(validator.read_json(template)))

    def test_workspace_paths_reject_escape(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            for path in ["..\\outside.json", "/absolute.json", "C:\\outside.json"]:
                with self.subTest(path=path), self.assertRaises(ValueError):
                    validator.workspace_path(Path(directory), path)

    def test_duplicate_json_properties_rejected(self) -> None:
        with self.assertRaises(ValueError):
            json.loads('{"status": "draft", "status": "confirmed"}', object_pairs_hook=validator.unique_object)

    def test_non_finite_json_numbers_rejected(self) -> None:
        with self.assertRaises(ValueError):
            json.loads('{"pointsLow": NaN}', parse_constant=validator.reject_constant)

    def test_cli_digest_matches_approved_payload(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "brief.json"
            path.write_text(json.dumps(self.brief), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), str(path), "--brief-digest"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(self.brief["confirmation"]["contentSha256"], result.stdout.strip())

    def test_cli_validates_persisted_bundle_and_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            evidence_path = root / self.brief["inputPackage"]["path"]
            brief_path = root / self.assessment["confirmedBrief"]["path"]
            assessment_path = root / self.assessment["artifacts"]["assessmentJson"]
            for package in [self.evidence, self.assessment]:
                for relative in package["artifacts"].values():
                    if relative:
                        path = root / relative
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_text("Synthetic placeholder", encoding="utf-8")
            for path, package in [(evidence_path, self.evidence), (brief_path, self.brief), (assessment_path, self.assessment)]:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(package), encoding="utf-8")
            (root / self.assessment["artifacts"]["assessmentHtml"]).write_text(self.populated_html(), encoding="utf-8")
            command = [
                sys.executable, "-B", str(SCRIPT), str(assessment_path),
                "--evidence", str(evidence_path), "--brief", str(brief_path), "--workspace", str(root),
            ]
            result = subprocess.run(command, capture_output=True, text=True, check=False)
            self.assertEqual(0, result.returncode, result.stderr)
            (root / self.assessment["artifacts"]["assessmentMarkdown"]).unlink()
            result = subprocess.run(command, capture_output=True, text=True, check=False)
            self.assertEqual(1, result.returncode, result.stderr)
            self.assertIn("Missing artifact", result.stderr)

    def test_cli_receipt_is_portable_and_detects_tampering(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            evidence_path = root / self.brief["inputPackage"]["path"]
            for relative in self.evidence["artifacts"].values():
                if relative:
                    path = root / relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text("Synthetic placeholder", encoding="utf-8")
            evidence_path.write_text(json.dumps(self.evidence), encoding="utf-8")
            receipt_path = root / "receipts" / "evidence-receipt.json"
            command = [sys.executable, "-B", str(SCRIPT), str(evidence_path), "--workspace", str(root),
                       "--receipt", str(receipt_path)]
            result = subprocess.run(command, capture_output=True, text=True, check=False)
            self.assertEqual(0, result.returncode, result.stderr)
            receipt = validator.read_json(receipt_path)
            self.assertEqual([], validator.validate(receipt))
            self.assertEqual("passed", receipt["result"])
            self.assertEqual(".", receipt["workspace"]["root"])
            self.assertNotIn(str(root), receipt_path.read_text(encoding="utf-8"))
            self.assertIn("--workspace", receipt["arguments"])
            verify = [sys.executable, "-B", str(SCRIPT), str(receipt_path), "--workspace", str(root)]
            self.assertEqual(0, subprocess.run(verify, capture_output=True, text=True, check=False).returncode)
            again = subprocess.run(command, capture_output=True, text=True, check=False)
            self.assertEqual(2, again.returncode)
            self.assertIn("Refusing to overwrite", again.stderr)
            evidence_path.write_text(json.dumps(self.evidence) + " ", encoding="utf-8")
            tampered = subprocess.run(verify, capture_output=True, text=True, check=False)
            self.assertEqual(1, tampered.returncode)
            self.assertIn("hash mismatch", tampered.stderr)

    def test_receipt_rejects_absolute_and_escaping_paths(self) -> None:
        receipt = {
            "schemaVersion": "1.2", "packageType": "validation-receipt", "validatedAt": "2026-10-19T10:00:00Z",
            "validator": {"path": "scripts/validate.py", "sha256": "0" * 64},
            "workspace": {"root": ".", "commit": None, "uncommittedChanges": None},
            "artifact": {"path": "/Users/someone/evidence.json", "sha256": "0" * 64,
                         "packageType": "reconciled-assessment", "runId": "run"},
            "inputs": [], "artifactFiles": [], "arguments": ["evidence.json", "--workspace", "."],
            "result": "passed", "exitCode": 0, "checksPerformed": ["contract schema"], "errors": [],
            "limitations": ["Synthetic fixture"],
        }
        self.assertTrue(validator.validate(receipt))
        receipt["artifact"]["path"] = "../outside/evidence.json"
        self.assertTrue(validator.validate(receipt))
        receipt["artifact"]["path"] = "compiled/evidence.json"
        self.assertEqual([], validator.validate(receipt))
        receipt["result"] = "failed"
        self.assertTrue(validator.validate(receipt))

    def test_cli_receipt_requires_workspace(self) -> None:
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), str(SCRIPT.parent.parent / "assets" / "assessment-brief.template.json"),
             "--receipt", "receipt.json"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(2, result.returncode)
        self.assertIn("--receipt requires --workspace", result.stderr)

    def test_valid_ai_usage_ledger(self) -> None:
        self.assertEqual([], validator.validate(ai_usage_fixture()))

    def test_ai_usage_rejects_price_fields(self) -> None:
        ledger = ai_usage_fixture()
        ledger["totals"]["costUsd"] = 1.0
        self.assertTrue(validator.validate(ledger))

    def test_ai_usage_session_totals_must_match_models(self) -> None:
        ledger = ai_usage_fixture()
        ledger["sessions"][0]["totals"]["aiCredits"] = 9.0
        self.assertIn("Session session-a totals do not equal its model rows", validator.validate(ledger))

    def test_ai_usage_ledger_totals_must_match_sessions(self) -> None:
        ledger = ai_usage_fixture()
        ledger["totals"]["inputTokens"] = 1
        self.assertIn("Ledger totals do not equal measured session totals", validator.validate(ledger))

    def test_ai_usage_unrecorded_session_needs_reason_and_no_figures(self) -> None:
        ledger = ai_usage_fixture()
        ledger["sessions"][1]["reason"] = None
        ledger["sessions"][1]["models"] = [dict(ledger["sessions"][0]["models"][0])]
        errors = validator.validate(ledger)
        self.assertIn("Session session-b is not-recorded but carries usage figures", errors)
        self.assertIn("Session session-b needs a reason when usage is not recorded", errors)

    def test_ai_usage_partial_needs_limitations(self) -> None:
        ledger = ai_usage_fixture()
        ledger["limitations"] = []
        self.assertIn("Partial or unrecorded usage requires explicit limitations", validator.validate(ledger))

    def test_valid_executive_scorecard(self) -> None:
        self.assertEqual([], validator.validate(scorecard_fixture()))

    def test_scorecard_requires_every_dimension_once(self) -> None:
        scorecard = scorecard_fixture()
        scorecard["dimensions"][1]["id"] = "SC-INTEGRITY"
        self.assertIn("Scorecard must contain each rubric dimension exactly once", validator.validate(scorecard))

    def test_scorecard_gap_needs_action_and_blocks_ready(self) -> None:
        scorecard = scorecard_fixture()
        scorecard["dimensions"][0]["rating"] = "weak"
        errors = validator.validate(scorecard)
        self.assertIn("SC-INTEGRITY is weak and needs a next action", errors)
        self.assertIn("Decision readiness cannot be ready while any dimension is weak or not assessed", errors)

    def test_scorecard_rejects_numeric_score(self) -> None:
        scorecard = scorecard_fixture()
        scorecard["overall"]["score"] = 72
        self.assertTrue(validator.validate(scorecard))

    def test_scorecard_with_practice_alignment_is_valid(self) -> None:
        scorecard = scorecard_fixture()
        scorecard["practiceAlignment"] = alignment_fixture()
        self.assertEqual([], validator.validate(scorecard))

    def test_practice_alignment_rules(self) -> None:
        scorecard = scorecard_fixture()
        alignment = alignment_fixture()
        alignment["dimensions"][1]["id"] = "BP-SECURITY"
        alignment["dimensions"][2]["current"] = "not-aligned"
        alignment["dimensions"][3]["frameworkRefs"] = [{"framework": "ISO25010", "clause": "Maintainability"}]
        scorecard["practiceAlignment"] = alignment
        errors = validator.validate(scorecard)
        self.assertIn("Practice alignment must contain each alignment dimension exactly once", errors)
        self.assertIn("BP-MAINTAINABILITY is not-aligned today and needs a next action", errors)
        self.assertIn("BP-INTEGRATION cites undeclared framework ISO25010", errors)

    def test_practice_alignment_target_needs_option(self) -> None:
        scorecard = scorecard_fixture()
        alignment = alignment_fixture()
        alignment["targetOptionId"] = None
        scorecard["practiceAlignment"] = alignment
        self.assertIn("BP-SECURITY has a target rating but no target option is named", validator.validate(scorecard))
        scorecard["practiceAlignment"] = alignment_fixture()
        scorecard["inputs"]["assessment"] = None
        scorecard["dimensions"][7]["rating"] = "not-assessed"
        scorecard["dimensions"][7]["nextAction"] = "Run options"
        scorecard["overall"]["decisionReadiness"] = "not-ready"
        self.assertIn("Practice alignment target ratings need an options assessment input", validator.validate(scorecard))

    def test_practice_alignment_rejects_numeric_score(self) -> None:
        scorecard = scorecard_fixture()
        scorecard["practiceAlignment"] = alignment_fixture()
        scorecard["practiceAlignment"]["score"] = 6
        self.assertTrue(validator.validate(scorecard))

    def test_scorecard_aicost_requires_ledger(self) -> None:
        scorecard = scorecard_fixture()
        scorecard["inputs"]["aiUsage"] = None
        self.assertIn("SC-AICOST must be not-assessed without an AI-usage ledger input", validator.validate(scorecard))

    def test_executive_html_requires_sections(self) -> None:
        html = '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">'
        complete = html + "".join(f'<section id="{name}"></section>' for name in sorted(validator.EXECUTIVE_SECTIONS))
        self.assertEqual([], validator.html_report_errors(complete, validator.EXECUTIVE_SECTIONS))
        self.assertIn("HTML report is missing required sections", validator.html_report_errors(html, validator.EXECUTIVE_SECTIONS))
        self.assertTrue(validator.html_report_errors(complete + "<script></script>", validator.EXECUTIVE_SECTIONS))

    def test_valid_plan_on_a_page(self) -> None:
        self.assertEqual([], validator.validate(plan_fixture()))

    def test_plan_rejects_dates_durations_and_currency(self) -> None:
        for text in ("Deliver by 2027-03-01", "About 6 weeks", "Budget $250k", "Two FTE", "Start Q3 2027"):
            plan = plan_fixture()
            plan["phases"][0]["scope"] = text
            self.assertTrue(any("must not state" in error for error in validator.validate(plan)), text)

    def test_plan_rejects_extra_schedule_fields(self) -> None:
        plan = plan_fixture()
        plan["phases"][0]["start"] = "2027-01-01"
        self.assertTrue(validator.validate(plan))

    def test_valid_application_report(self) -> None:
        self.assertEqual([], validator.validate(report_fixture(), plan=plan_fixture()))

    def test_report_scorecard_checks_only_shared_declared_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            report = report_fixture()
            scorecard = scorecard_fixture()
            scorecard["inputs"]["evidence"] = report["inputs"]["evidence"].copy()

            self.assertEqual(
                [],
                validator.check_related_package_inputs(
                    report["inputs"], {"scorecard": scorecard}, workspace
                ),
            )

            scorecard["inputs"]["evidence"]["path"] = "out/other-evidence.json"
            self.assertEqual(
                ["Scorecard evidence input does not match the report input"],
                validator.check_related_package_inputs(
                    report["inputs"], {"scorecard": scorecard}, workspace
                ),
            )

            scorecard["inputs"]["evidence"] = report["inputs"]["evidence"].copy()
            scorecard["inputs"]["evidence"]["runId"] = "other-run"
            self.assertEqual(
                ["Scorecard evidence input does not match the report input"],
                validator.check_related_package_inputs(
                    report["inputs"], {"scorecard": scorecard}, workspace
                ),
            )

    def test_report_requires_plan(self) -> None:
        self.assertEqual(["Explicit plan-on-a-page is required"], validator.validate(report_fixture()))

    def test_report_band_must_match_points(self) -> None:
        report = report_fixture()
        report["effort"]["options"][0]["band"] = "S"
        errors = validator.validate(report, plan=plan_fixture())
        self.assertIn("Effort option o1 band S does not match points (expected M)", errors)

    def test_report_band_withheld_without_points(self) -> None:
        report = report_fixture()
        report["effort"]["options"][0].update({"pointsLow": None, "pointsHigh": None, "band": "withheld"})
        plan = plan_fixture()
        plan["effortBand"] = "withheld"
        self.assertEqual([], validator.validate(report, plan=plan))

    def test_report_inferred_fact_needs_agency_input(self) -> None:
        report = report_fixture()
        report["securityData"]["exposure"]["agencyInputId"] = None
        self.assertIn("exposure is inferred and needs an agency input to confirm it", validator.validate(report, plan=plan_fixture()))
        report["securityData"]["exposure"]["agencyInputId"] = "AGY-999"
        self.assertIn("exposure references missing agency input AGY-999", validator.validate(report, plan=plan_fixture()))

    def test_report_and_plan_must_agree(self) -> None:
        plan = plan_fixture()
        plan["pathway"]["optionId"] = "o2"
        plan["effortBand"] = "L"
        plan["keyRisks"][0]["riskId"] = "RISK-404"
        errors = validator.validate(report_fixture(), plan=plan)
        self.assertIn("Plan pathway does not match the report's preferred option", errors)
        self.assertIn("Plan effort band does not match the preferred option's band", errors)
        self.assertIn("Plan key risk RISK-404 is not in the report's inaction risks", errors)

    def test_report_effort_rejects_hours(self) -> None:
        report = report_fixture()
        report["effort"]["roles"][0]["focus"] = "Roughly 400 hours of upgrade work"
        self.assertTrue(any("must not state" in error for error in validator.validate(report, plan=plan_fixture())))

    def test_report_unrecorded_usage_must_be_disclosed(self) -> None:
        report = report_fixture()
        report["consumption"]["unrecordedSessions"] = 1
        self.assertIn("Unrecorded AI usage must be disclosed in report limitations", validator.validate(report, plan=plan_fixture()))

    def test_scorecard_accepts_process_stage(self) -> None:
        scorecard = scorecard_fixture()
        scorecard["processStage"] = "reviewed"
        scorecard["presentation"] = "application-report"
        self.assertEqual([], validator.validate(scorecard))
        scorecard["processStage"] = "delivered"
        self.assertTrue(validator.validate(scorecard))

    def test_effort_band_table(self) -> None:
        self.assertEqual(["withheld", "S", "S", "M", "M", "L", "L", "XL"],
                         [validator.effort_band(value) for value in (None, 1, 13, 14, 40, 41, 100, 101)])

    def plain_report(self) -> dict:
        report = report_fixture()
        report["glance"] = {
            "whatItDoes": "It keeps synthetic records for officers.",
            "whereItIsNow": "It runs on an old runtime.",
            "biggestRisks": ["The runtime gets no security fixes."],
            "whereItNeedsToGo": "A supported platform.",
            "theGap": "One runtime upgrade.",
            "nextStep": "Answer the agency inputs.",
        }
        report["inShort"] = {name: f"Short plain sentence about {name}." for name in sorted(validator.APPLICATION_REPORT_SECTIONS)}
        return report

    def test_report_glance_and_in_short_are_optional_and_valid(self) -> None:
        self.assertEqual([], validator.validate(report_fixture(), plan=plan_fixture()))
        self.assertEqual([], validator.validate(self.plain_report(), plan=plan_fixture()))

    def test_report_in_short_requires_every_section(self) -> None:
        report = self.plain_report()
        del report["inShort"]["effort"]
        self.assertTrue(validator.validate(report, plan=plan_fixture()))

    def test_report_glance_word_limit(self) -> None:
        report = self.plain_report()
        report["glance"]["theGap"] = " ".join(["word"] * 31) + "."
        self.assertTrue(any("has 31 words" in error for error in validator.validate(report, plan=plan_fixture())))

    def test_report_in_short_is_one_sentence(self) -> None:
        report = self.plain_report()
        report["inShort"]["pathway"] = "First sentence. Second sentence."
        self.assertIn("inShort.pathway must be exactly one sentence", validator.validate(report, plan=plan_fixture()))

    def test_report_average_sentence_length(self) -> None:
        report = self.plain_report()
        long_sentence = " ".join(["word"] * 25) + "."
        report["inShort"] = {name: long_sentence for name in report["inShort"]}
        report["glance"].update({key: long_sentence for key in ("whatItDoes", "whereItIsNow", "theGap")})
        self.assertTrue(any("average sentence length" in error for error in validator.validate(report, plan=plan_fixture())))

    def test_report_diagram_kinds_are_unique(self) -> None:
        report = self.plain_report()
        diagram = {"kind": "current", "title": "Today", "specPath": "out/d.json", "specSha256": "0" * 64,
                   "htmlPath": "out/d.html", "sha256": "0" * 64}
        report["diagrams"] = [diagram, dict(diagram)]
        self.assertIn("Report diagrams must have at most one current and one target diagram",
                      validator.validate(report, plan=plan_fixture()))
        report["diagrams"] = [dict(diagram, htmlPath="/abs/d.html")]
        self.assertTrue(validator.validate(report, plan=plan_fixture()))

    def test_report_diagram_files_are_hashed_and_offline(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            out = workspace / "out"
            out.mkdir()
            report, plan = self.plain_report(), plan_fixture()
            packages = {
                "evidence": {"packageType": "reconciled-assessment", "runId": "evidence-run",
                             "application": {"id": "app"}},
                "scorecard": {"packageType": "executive-scorecard", "runId": "exec-run",
                              "applicationId": "app", "inputs": {
                                  "evidence": report["inputs"]["evidence"].copy(),
                                  "brief": None, "assessment": None, "review": None, "aiUsage": None,
                              }},
                "planOnAPage": plan,
            }
            sections = "".join(f'<section id="{name}"></section>' for name in sorted(validator.APPLICATION_REPORT_SECTIONS))
            csp = '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">'
            for value in report["artifacts"].values():
                (workspace / value).write_text(csp + sections if value.endswith(".html") else "{}", encoding="utf-8")
            for name, package in packages.items():
                reference = report["inputs"][name]
                target = workspace / reference["path"]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps(package), encoding="utf-8")
            (out / "assessment-report.json").write_text(json.dumps(report), encoding="utf-8")
            spec, page = out / "d.json", out / "d.html"
            spec.write_text("{}", encoding="utf-8")
            page.write_text("<html><script>var a = 1;</script></html>", encoding="utf-8")
            digest = validator.sha256_file
            report["diagrams"] = [{"kind": "current", "title": "Today", "specPath": "out/d.json", "specSha256": digest(spec),
                                   "htmlPath": "out/d.html", "sha256": digest(page)}]
            artifact = out / "assessment-report.json"
            plan_path = workspace / report["inputs"]["planOnAPage"]["path"]
            self.assertEqual([], validator.disk_checks(report, workspace, artifact, None, None, plan_path))
            scorecard_path = workspace / report["inputs"]["scorecard"]["path"]
            packages["scorecard"]["inputs"]["evidence"]["runId"] = "other-run"
            scorecard_path.write_text(json.dumps(packages["scorecard"]), encoding="utf-8")
            self.assertTrue(any("Scorecard evidence input does not match" in error for error in
                                validator.disk_checks(report, workspace, artifact, None, None, plan_path)))
            packages["scorecard"]["inputs"]["evidence"]["runId"] = "evidence-run"
            scorecard_path.write_text(json.dumps(packages["scorecard"]), encoding="utf-8")
            report["inputs"]["planOnAPage"]["path"] = "out\\plan-on-a-page.json"
            self.assertEqual([], validator.disk_checks(report, workspace, artifact, None, None, plan_path))
            packages["evidence"]["application"]["id"] = "different-app"
            evidence_path = workspace / report["inputs"]["evidence"]["path"]
            evidence_path.write_text(json.dumps(packages["evidence"]), encoding="utf-8")
            self.assertTrue(any("evidence input application" in error for error in
                                validator.disk_checks(report, workspace, artifact, None, None, plan_path)))
            packages["evidence"]["application"]["id"] = "app"
            evidence_path.write_text(json.dumps(packages["evidence"]), encoding="utf-8")
            report["inputs"]["evidence"]["runId"] = "wrong-run"
            self.assertTrue(any("evidence input run identity" in error for error in
                                validator.disk_checks(report, workspace, artifact, None, None, plan_path)))
            report["inputs"]["evidence"]["runId"] = "evidence-run"
            report["diagrams"][0]["sha256"] = "0" * 64
            self.assertIn("current diagram hash mismatch: out/d.html",
                          validator.disk_checks(report, workspace, artifact, None, None, plan_path))
            page.write_text('<html><script src="https://example.test/x.js"></script></html>', encoding="utf-8")
            report["diagrams"][0]["sha256"] = digest(page)
            self.assertTrue(any("external resource" in error for error in
                                validator.disk_checks(report, workspace, artifact, None, None, plan_path)))

    def test_receipt_hashes_report_metadata_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            report = report_fixture()
            artifact = workspace / report["artifacts"]["reportJson"]
            artifact.parent.mkdir(parents=True)
            artifact.write_text(json.dumps(report), encoding="utf-8")
            for name, reference in report["inputs"].items():
                if reference is not None:
                    target = workspace / reference["path"]
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(json.dumps({"input": name}), encoding="utf-8")
            for value in (report["artifacts"]["reportMarkdown"], report["artifacts"]["reportHtml"]):
                target = workspace / value
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("synthetic artifact", encoding="utf-8")
            args = SimpleNamespace(workspace=workspace, artifact=artifact, evidence=None, brief=None, plan=None)
            receipt = validator.build_receipt(report, args, [], True)
            self.assertEqual([], validator.schema_errors(receipt))
            input_paths = {item["path"] for item in receipt["inputs"]}
            self.assertIn("out/evidence.json", input_paths)
            self.assertIn("out/scorecard.json", input_paths)
            (workspace / "out" / "evidence.json").write_text('{"tampered": true}', encoding="utf-8")
            self.assertTrue(any("hash mismatch" in error for error in validator.receipt_disk_checks(receipt, workspace)))

    def test_scorecard_input_package_identities_are_checked(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            scorecard = scorecard_fixture()
            packages = {
                "evidence": {"packageType": "reconciled-assessment", "runId": "evidence-run",
                             "application": {"id": "app"}},
                "assessment": {"packageType": "modernisation-options-assessment", "runId": "assessment-run",
                               "applicationId": "app",
                               "inputPackage": {"path": "out/evidence.json", "runId": "evidence-run"}},
                "aiUsage": {"packageType": "ai-usage-ledger", "runId": "usage-run", "applicationId": "app"},
            }
            sections = "".join(f'<section id="{name}"></section>' for name in sorted(validator.EXECUTIVE_SECTIONS))
            csp = '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">'
            for value in scorecard["artifacts"].values():
                target = workspace / value
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(csp + sections if value.endswith(".html") else "{}", encoding="utf-8")
            for name, package in packages.items():
                target = workspace / scorecard["inputs"][name]["path"]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps(package), encoding="utf-8")
            artifact = workspace / scorecard["artifacts"]["scorecardJson"]
            artifact.write_text(json.dumps(scorecard), encoding="utf-8")
            self.assertEqual([], validator.disk_checks(scorecard, workspace, artifact, None, None))
            packages["assessment"]["applicationId"] = "other-app"
            target = workspace / scorecard["inputs"]["assessment"]["path"]
            target.write_text(json.dumps(packages["assessment"]), encoding="utf-8")
            self.assertTrue(any("assessment input application" in error for error in
                                validator.disk_checks(scorecard, workspace, artifact, None, None)))

    def test_diagram_page_rejects_network_resources(self) -> None:
        self.assertEqual([], validator.diagram_page_errors('<svg xmlns="http://www.w3.org/2000/svg"></svg><script>let x=1;</script>'))
        for snippet in ('<img src="https://example.test/a.png">', '<link rel="stylesheet" href="x.css">',
                        '<style>@import "x.css";</style>', '<div style="background:url(https://example.test/a)">',
                        '<iframe></iframe>', '<a href="//example.test">x</a>'):
            with self.subTest(snippet=snippet):
                self.assertTrue(validator.diagram_page_errors(snippet))

    def test_html_allows_static_svg_and_details(self) -> None:
        figure = ('<figure><svg viewBox="0 0 10 10" role="img"><title>Chart</title><desc>Synthetic</desc>'
                  '<g><rect x="0" y="0" width="5" height="5" fill="#000"></rect><circle cx="5" cy="5" r="2"/>'
                  '<text x="1" y="9"><tspan>Weak</tspan></text><line x1="0" y1="0" x2="1" y2="1"/>'
                  '<polygon points="0,0 1,1 0,1"/><polyline points="0,0 1,1"/><path d="M0 0L1 1"/></g></svg>'
                  '<details><summary>Full detail</summary><p>Table</p></details></figure>')
        self.assertEqual([], validator.html_report_errors(self.populated_html().replace("</body>", figure + "</body>")))

    def test_html_svg_rejects_active_content(self) -> None:
        snippets = [
            '<svg><foreignObject><p>x</p></foreignObject></svg>', '<svg><script>alert(1)</script></svg>',
            '<svg><a href="https://example.test"><text>x</text></a></svg>', '<svg><image href="x.png"/></svg>',
            '<svg onload="alert(1)"></svg>', '<svg><use xlink:href="#a"/></svg>',
            '<svg><rect style="fill:url(https://example.test/a)"/></svg>', '<svg><animate attributeName="x"/></svg>',
        ]
        for snippet in snippets:
            with self.subTest(snippet=snippet):
                self.assertTrue(validator.html_report_errors(self.populated_html().replace("</body>", snippet + "</body>")))

    def test_cli_bad_configuration_exits_two(self) -> None:
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "not-present.json"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(2, result.returncode)


if __name__ == "__main__":
    unittest.main()
