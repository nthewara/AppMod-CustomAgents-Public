"""Read-only structural and cross-record checks for compiled assessment packages."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
import logging
from pathlib import Path, PureWindowsPath
import re
import subprocess
import sys
from typing import Any
from urllib.parse import urlsplit

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ModuleNotFoundError as error:
    if error.name != "jsonschema":
        raise
    print("Missing jsonschema. Install this skill's requirements in an approved environment.", file=sys.stderr)
    sys.exit(2)

LOGGER = logging.getLogger(__name__)
SCHEMA_PATH = Path(__file__).resolve().parent.parent / "assets" / "contracts.schema.json"
PACKAGE_DEFS = {
    "reconciled-assessment": "reconciled",
    "assessment-brief": "brief",
    "modernisation-options-assessment": "assessment",
    "validation-receipt": "receipt",
    "ai-usage-ledger": "aiUsageLedger",
    "executive-scorecard": "executiveScorecard",
    "application-assessment-report": "applicationReport",
    "plan-on-a-page": "planOnAPage",
}
RECEIPT_LIMITATIONS = [
    "Structural acceptance is not claim truth, security assurance, source/report revision equivalence, genuine consent or complete parity.",
    "The validator did not execute application code, scanners, builds or browsers.",
]
Record = dict[str, Any]
REPORT_SECTIONS = {
    "current-state", "drivers", "findings", "options", "recommendation",
    "risks", "scope", "success", "evidence",
}
EXECUTIVE_SECTIONS = {
    "business-view", "scorecard", "direction", "risks", "decisions",
    "unknowns", "ai-usage", "evidence",
}
SCORECARD_DIMENSIONS = {
    "SC-INTEGRITY", "SC-TRACEABILITY", "SC-COMPLETENESS", "SC-ACCURACY", "SC-COVERAGE",
    "SC-SECURITY", "SC-TARGET", "SC-SIZING", "SC-REVIEWS", "SC-AICOST",
}
ALIGNMENT_DIMENSIONS = {
    "BP-SECURITY", "BP-CURRENCY", "BP-MAINTAINABILITY", "BP-INTEGRATION", "BP-RELIABILITY",
    "BP-OPERATIONS", "BP-PERFORMANCE", "BP-COST", "BP-DATA", "BP-EXPERIENCE",
}
CREDIT_TOLERANCE = 1e-6
APPLICATION_REPORT_SECTIONS = {
    "executive-summary", "current-state", "target-gap", "pathway", "inaction-risk",
    "security-data", "scorecard", "effort", "consumption", "next-step",
}
PLAN_SECTIONS = {"objective", "pathway", "phases", "agency-inputs", "entry-criteria", "effort", "risks"}
# Static inline SVG charts are allowed in offline reports; only these drawing elements may appear inside <svg>.
SVG_ELEMENTS = {
    "svg", "g", "path", "rect", "circle", "ellipse", "line", "polyline", "polygon", "text", "tspan", "title", "desc",
}
# Plain-language limits for the "At a glance" cards and per-section "In short" sentences.
PLAIN_MAX_WORDS = 30
PLAIN_MAX_AVERAGE_SENTENCE = 20
# Provisional band table (complexity-rubric.md): upper bound of an option's total points.
EFFORT_BANDS = (("S", 13), ("M", 40), ("L", 100), ("XL", None))
TIME_OR_MONEY = re.compile(
    r"(\$\s?\d|\bAUD\b|\bUSD\b|\b\d+(\.\d+)?\s*(hours?|hrs?|days?|weeks?|months?|years?|person[- ]\w+|FTE)\b|\b\d{4}-\d{2}-\d{2}\b|\bQ[1-4]\s?\d{2,4}\b|\bFTE\b|\bperson[- ](hours?|days?|weeks?|months?|years?)\b)",
    re.IGNORECASE,
)


class ReportParser(HTMLParser):
    """Check the local offline template boundary, not arbitrary HTML correctness."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.sections: list[str] = []
        self.errors: list[str] = []
        self.has_csp = False
        self.svg_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._start(tag, attrs)
        if self.svg_depth or tag == "svg":
            self.svg_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if self.svg_depth:
            self.svg_depth -= 1

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._start(tag, attrs)

    def _start(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "section" and attributes.get("id"):
            self.sections.append(attributes["id"])
        if tag in {"script", "iframe", "object", "embed", "link", "img", "video", "audio", "source", "form", "base"}:
            self.errors.append(f"Offline report disallows active/external element: {tag}")
        if (self.svg_depth or tag == "svg") and tag not in SVG_ELEMENTS:
            self.errors.append(f"Offline report allows only static SVG drawing elements, not: {tag}")
        if self.svg_depth and tag == "svg":
            self.errors.append("Offline report disallows nested SVG")
        if any(key.startswith("on") or key in {"src", "srcdoc", "srcset", "action", "formaction"} for key in attributes):
            self.errors.append("Offline report disallows event handlers and resource attributes")
        if (self.svg_depth or tag == "svg") and any(key in {"href", "xlink:href"} for key in attributes):
            self.errors.append("Offline report SVG must not link or reference resources")
        href = attributes.get("href")
        if href:
            parsed = urlsplit(href)
            if parsed.scheme not in {"", "https"} or href.startswith(("//", "\\\\")):
                self.errors.append("Report links must be relative, fragments or reviewed https URLs")
        if tag == "meta":
            if (attributes.get("http-equiv") or "").lower() == "refresh":
                self.errors.append("Offline report disallows meta refresh")
            if (attributes.get("http-equiv") or "").lower() == "content-security-policy":
                directives = {
                    item.strip().split()[0]: item.strip().split()[1:]
                    for item in (attributes.get("content") or "").split(";") if item.strip()
                }
                required = {
                    "default-src": ["'none'"], "style-src": ["'unsafe-inline'"],
                    "base-uri": ["'none'"], "form-action": ["'none'"],
                }
                self.has_csp = directives == required


def html_report_errors(text: str, required_sections: set[str] = REPORT_SECTIONS) -> list[str]:
    parser = ReportParser()
    parser.feed(text)
    parser.close()
    errors = parser.errors
    if "{{" in text or "}}" in text:
        errors.append("HTML report contains unresolved template placeholders")
    if not required_sections <= set(parser.sections):
        errors.append("HTML report is missing required sections")
    if len(parser.sections) != len(set(parser.sections)):
        errors.append("HTML report has duplicate section IDs")
    if not parser.has_csp:
        errors.append("HTML report requires the local template's restrictive content-security policy")
    if re.search(r"@import|url\s*\(", text, re.IGNORECASE):
        errors.append("Offline report disallows CSS imports/resource URLs")
    return errors


EXTERNAL_RESOURCE = re.compile(
    r"""(\b(src|href|xlink:href|action|poster|data)\s*=\s*["']?\s*(https?:|//|\\\\|ftp:|file:))"""
    r"""|@import|url\s*\(\s*["']?\s*(https?:|//|ftp:|file:)"""
    r"""|<\s*(iframe|object|embed|base|link|form|meta\s+http-equiv\s*=\s*["']?refresh)\b""",
    re.IGNORECASE,
)


def diagram_page_errors(text: str) -> list[str]:
    """Interactive diagram pages may run inline script but must load nothing from the network."""
    return [f"Diagram page loads or embeds an external resource: {match.group(0)[:60]}"
            for match in EXTERNAL_RESOURCE.finditer(text)]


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


def brief_digest(brief: Record) -> str:
    payload = {key: value for key, value in brief.items() if key not in {"status", "confirmation"}}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def schema_errors(document: Record) -> list[str]:
    schema = read_json(SCHEMA_PATH)
    Draft202012Validator.check_schema(schema)
    package_type = document.get("packageType")
    definition = PACKAGE_DEFS.get(package_type) if isinstance(package_type, str) else None
    if definition is None:
        return ["Unknown packageType"]
    validator = Draft202012Validator(
        {"$ref": f"#/$defs/{definition}", "$defs": schema["$defs"]},
        format_checker=FormatChecker(),
    )
    return [
        f"{'/'.join(map(str, error.absolute_path)) or '<root>'}: {error.message}"
        for error in validator.iter_errors(document)
    ]


def index_records(records: list[Record], label: str, errors: list[str]) -> dict[str, Record]:
    indexed: dict[str, Record] = {}
    for record in records:
        key = record["id"]
        if key in indexed:
            errors.append(f"{label}: duplicate ID {key}")
        indexed[key] = record
    return indexed


def check_refs(values: list[str], allowed: dict[str, Record] | set[str], label: str, errors: list[str]) -> None:
    for value in values:
        if value not in allowed:
            errors.append(f"{label}: unknown reference {value}")


def review_checks(document: Record, components: dict[str, Record], evidence: dict[str, Record],
                  findings: dict[str, Record], errors: list[str]) -> None:
    reviews = document["reviews"]
    for review in reviews:
        check_refs(review["componentIds"], components, "review components", errors)
        check_refs(review["resolutionEvidenceIds"], evidence, "review resolution evidence", errors)
        for claim in review["claims"]:
            check_refs(claim["evidenceIds"], evidence, "review evidence", errors)
            check_refs(claim["findingIds"], findings, "review findings", errors)
    outstanding = any(review["status"] != "resolved" for review in reviews)
    if document["status"] != "in-progress":
        expected = "completed-with-review" if outstanding else "completed"
        if document["status"] != expected:
            errors.append(f"status must be {expected} for the recorded reviews")
        if outstanding and document["artifacts"]["toBeReviewed"] is None:
            errors.append("Outstanding reviews require a To Be Reviewed artifact")


def cell(record: Record) -> tuple[str, str | None, str]:
    return record["componentId"], record["language"], record["dimension"]


def evidence_checks(document: Record, errors: list[str]) -> None:
    collections = {
        key: index_records(document[key], key, errors)
        for key in ("sources", "inputs", "components", "evidence", "findings", "inputCoverage", "reviews", "manualChecks")
    }
    for name, records in collections.items():
        if any("::" in key for key in records):
            errors.append(f"{name}: local IDs must not contain ::")
    sources, inputs, components = (collections[key] for key in ("sources", "inputs", "components"))
    evidence, findings = collections["evidence"], collections["findings"]
    for record in inputs.values():
        check_refs(record["sourceIds"], sources, "input sources", errors)
        revisions = [sources[key]["revision"] for key in record["sourceIds"] if key in sources]
        if record["revisionMatch"] == "matched" and (
            not revisions or record["assessedRevision"] is None
            or any(revision != record["assessedRevision"] for revision in revisions)
        ):
            errors.append(f"input {record['id']}: matched revision lacks matching metadata")
    for record in components.values():
        check_refs(record["sourceIds"], sources, "component sources", errors)
        check_refs(record["evidenceIds"], evidence, "component evidence", errors)
    for record in evidence.values():
        check_refs([record["inputId"]] if record["inputId"] else [], inputs, "evidence input", errors)
        check_refs([record["sourceId"]] if record["sourceId"] else [], sources, "evidence source", errors)
    for record in findings.values():
        check_refs(record["inputIds"], inputs, "finding inputs", errors)
        check_refs(record["componentIds"], components, "finding components", errors)
        check_refs(record["evidenceIds"], evidence, "finding evidence", errors)
        if not record["evidenceIds"]:
            errors.append(f"finding {record['id']}: evidence is required")

    dimensions = read_json(SCHEMA_PATH)["$defs"]["dimension"]["enum"]
    expected = {
        (component["id"], language, dimension)
        for component in components.values()
        for language in (component["languages"] or [None])
        for dimension in dimensions
    }
    actual_cells = [cell(record) for record in document["coverage"]]
    if set(actual_cells) != expected or len(actual_cells) != len(set(actual_cells)):
        errors.append("Consolidated coverage must contain each component/language/dimension exactly once")
    input_cells = [(record["inputId"], *cell(record)) for record in document["inputCoverage"]]
    expected_input = {(input_id, *item) for input_id in inputs for item in expected}
    if set(input_cells) != expected_input or len(input_cells) != len(set(input_cells)):
        errors.append("Per-input coverage must contain each input/component/language/dimension exactly once")
    for record in document["inputCoverage"]:
        check_refs([record["inputId"]], inputs, "coverage input", errors)
        check_refs(record["evidenceIds"], evidence, "input coverage evidence", errors)
        check_refs(record["findingIds"], findings, "input coverage findings", errors)
        if record["status"] in {"assessed", "partial", "conflicting"} and not record["evidenceIds"]:
            errors.append(f"input coverage {record['id']}: assessed scope needs evidence")
        if record["scope"] in {"excluded", "unsupported", "unknown"} and record["status"] == "assessed":
            errors.append(f"input coverage {record['id']}: excluded/unknown scope cannot be assessed")
    for record in document["coverage"]:
        check_refs(record["inputCoverageIds"], collections["inputCoverage"], "contributing coverage", errors)
        check_refs(record["evidenceIds"], evidence, "coverage evidence", errors)
        check_refs(record["findingIds"], findings, "coverage findings", errors)
        for reference in record["inputCoverageIds"]:
            contributor = collections["inputCoverage"].get(reference)
            if contributor and cell(contributor) != cell(record):
                errors.append(f"Contributing coverage {reference} belongs to a different cell")
        required_contributors = {
            contributor["id"] for contributor in document["inputCoverage"] if cell(contributor) == cell(record)
        }
        if set(record["inputCoverageIds"]) != required_contributors:
            errors.append(f"coverage {cell(record)}: all input-coverage cells must be represented")
        if record["status"] in {"assessed", "partial", "conflicting"} and not record["evidenceIds"]:
            errors.append(f"coverage {cell(record)}: assessed scope needs evidence")
    for record in document["manualChecks"]:
        check_refs([record["componentId"]], components, "manual check component", errors)
        check_refs(record["evidenceIds"], evidence, "manual check evidence", errors)
    review_checks(document, components, evidence, findings, errors)


def brief_checks(document: Record, evidence: Record, errors: list[str]) -> None:
    if document["applicationId"] != evidence["application"]["id"]:
        errors.append("Brief application does not match evidence package")
    if document["inputPackage"]["runId"] != evidence["runId"]:
        errors.append("Brief input run does not match evidence package")
    if evidence["status"] == "in-progress":
        errors.append("Brief requires a final evidence package")
    sources = {record["id"]: record["revision"] for record in evidence["sources"]}
    brief_sources = {record["sourceId"]: record["revision"] for record in document["sources"]}
    if sources != brief_sources or len(brief_sources) != len(document["sources"]):
        errors.append("Brief source revisions must exactly match evidence sources")
    options = index_records(document["targetAlternatives"], "brief options", errors)
    check_refs([document["idealTargetId"]], options, "ideal target", errors)
    components = {record["id"] for record in evidence["components"]}
    for option in options.values():
        check_refs(option["componentIds"], components, "brief option components", errors)
    anchors = [anchor["points"] for anchor in document["rubric"]["anchors"]]
    if len(anchors) != len(set(anchors)):
        errors.append("Rubric anchors must be unique")
    if document["rubric"]["basis"] == "provisional" and sorted(anchors) != [1, 2, 3, 5, 8, 13]:
        errors.append("Provisional rubric must use Fibonacci anchors 1,2,3,5,8,13")
    if document["status"] == "confirmed" and document["confirmation"]["contentSha256"] != brief_digest(document):
        errors.append("Confirmed brief content digest mismatch; re-confirm changed content")


def assessment_checks(document: Record, evidence: Record, brief: Record, errors: list[str]) -> None:
    if brief["status"] != "confirmed":
        errors.append("Architect requires a confirmed brief")
        return
    if document["applicationId"] != evidence["application"]["id"]:
        errors.append("Assessment application does not match evidence")
    if document["inputPackage"] != brief["inputPackage"]:
        errors.append("Assessment input package does not match confirmed brief")
    confirmation = document["confirmedBrief"]
    if confirmation["id"] != brief["id"] or confirmation["contentSha256"] != brief_digest(brief):
        errors.append("Assessment confirmed brief identity/digest mismatch")
    prefix = evidence["runId"] + "::"
    inherited = {
        name: {prefix + record["id"]: record for record in evidence[name]}
        for name in ("evidence", "findings", "reviews")
    }
    components = {record["id"]: record for record in evidence["components"]}
    local_evidence = index_records(document["evidence"], "assessment evidence", errors)
    if any("::" in key for key in local_evidence):
        errors.append("Local evidence IDs must not contain ::")
    all_evidence = inherited["evidence"] | local_evidence
    reviews = index_records(document["reviews"], "assessment reviews", errors)
    for original in evidence["reviews"]:
        carried = reviews.get(prefix + original["id"])
        expected = dict(original, id=prefix + original["id"])
        expected["claims"] = [
            dict(claim, findingIds=[prefix + key for key in claim["findingIds"]],
                 evidenceIds=[prefix + key for key in claim["evidenceIds"]])
            for claim in original["claims"]
        ]
        expected["resolutionEvidenceIds"] = [prefix + key for key in original["resolutionEvidenceIds"]]
        if carried != expected:
            errors.append(f"Inherited review history must be preserved: {expected['id']}")
    for key in reviews:
        if "::" in key and key not in inherited["reviews"]:
            errors.append(f"Unknown inherited review: {key}")
    review_checks(document, components, all_evidence, inherited["findings"], errors)
    sources = {record["id"] for record in evidence["sources"]}
    inputs = {record["id"] for record in evidence["inputs"]}
    for record in local_evidence.values():
        check_refs([record["sourceId"]] if record["sourceId"] else [], sources, "local evidence source", errors)
        check_refs([record["inputId"]] if record["inputId"] else [], inputs, "local evidence input", errors)
    for mapping in document["labelMappings"]:
        check_refs(mapping["evidenceIds"], all_evidence, "label mapping evidence", errors)

    def source_ready(component_ids: list[str], evidence_ids: list[str]) -> bool:
        source_records = {record["id"]: record for record in evidence["sources"]}
        linked_sources = {
            all_evidence[key]["sourceId"] for key in evidence_ids if key in all_evidence
            and all_evidence[key]["kind"] in {"source", "manual-review"}
        }
        for component_id in component_ids:
            component = components.get(component_id)
            if not component or not component["sourceIds"]:
                return False
            for source_id in component["sourceIds"]:
                source = source_records.get(source_id)
                if not source or source["access"] != "available" or source["revision"] is None or source_id not in linked_sources:
                    return False
        return True

    options = index_records(document["options"], "options", errors)
    areas = index_records(document["changeAreas"], "change areas", errors)
    criteria = index_records(document["successCriteria"], "success criteria", errors)
    if not criteria and not document["limitations"]:
        errors.append("Empty success criteria require an explicit assessment limitation")
    for criterion in criteria.values():
        check_refs(criterion["componentIds"], components, "success criterion components", errors)
        check_refs(criterion["optionIds"], options, "success criterion options", errors)
        check_refs(criterion["evidenceIds"], all_evidence, "success criterion evidence", errors)
        for option_id in criterion["optionIds"]:
            if option_id in options:
                option_components = {item["componentId"] for item in options[option_id]["componentDispositions"]}
                if not set(criterion["componentIds"]) <= option_components:
                    errors.append(f"Criterion {criterion['id']}: component falls outside option scope")
    targets = {record["id"]: record for record in brief["targetAlternatives"]}
    represented: list[str] = []
    for option in options.values():
        represented.extend(option["briefOptionIds"])
        check_refs(option["briefOptionIds"], targets, "option brief references", errors)
        required_components = {
            component for key in option["briefOptionIds"] if key in targets
            for component in targets[key]["componentIds"]
        }
        actual_components = [item["componentId"] for item in option["componentDispositions"]]
        if set(actual_components) != required_components or len(actual_components) != len(set(actual_components)):
            errors.append(f"Option {option['id']}: missing/duplicate component dispositions")
        check_refs(option["evidenceIds"], all_evidence, "option evidence", errors)
        check_refs(option["findingIds"], inherited["findings"], "option findings", errors)
        check_refs(option["reviewIds"], reviews, "option reviews", errors)
        check_refs(option["changeAreaIds"], areas, "option change areas", errors)
        unresolved = [reviews[key] for key in option["reviewIds"] if key in reviews
                      and reviews[key]["material"] and reviews[key]["status"] != "resolved"]
        if unresolved and option["conclusionStatus"] == "supported":
            errors.append(f"Option {option['id']}: material review requires partial/withheld conclusion")
        if option["conclusionStatus"] in {"partial", "withheld"} and not option["withheldReasons"]:
            errors.append(f"Option {option['id']}: explain withheld conclusions")
        if option["conclusionStatus"] == "supported" and not source_ready(actual_components, option["evidenceIds"]):
            errors.append(f"Option {option['id']}: supported recommendation requires corresponding source evidence")
    if set(represented) != set(targets) or len(represented) != len(set(represented)):
        errors.append("Each confirmed target must be represented exactly once, including merged options")
    anchors = {anchor["points"] for anchor in brief["rubric"]["anchors"]}
    for area in areas.values():
        check_refs(area["optionIds"], options, "change area options", errors)
        check_refs(area["componentIds"], components, "change area components", errors)
        check_refs(area["evidenceIds"], all_evidence, "change area evidence", errors)
        check_refs(area["reviewIds"], reviews, "change area reviews", errors)
        if area["rubricId"] != brief["rubric"]["id"]:
            errors.append(f"Area {area['id']}: rubric mismatch")
        low, high = area["pointsLow"], area["pointsHigh"]
        if area["status"] == "estimated":
            if low not in anchors or high not in anchors or low > high:
                errors.append(f"Area {area['id']}: invalid anchored point range")
            if not source_ready(area["componentIds"], area["evidenceIds"]):
                errors.append(f"Area {area['id']}: estimates require corresponding source evidence")
            for key in area["reviewIds"]:
                if key in reviews and reviews[key]["material"] and reviews[key]["status"] != "resolved":
                    errors.append(f"Area {area['id']}: material review must withhold estimate")
        elif low is not None or high is not None:
            errors.append(f"Area {area['id']}: unestimated/withheld bounds must be null")
        for key in area["optionIds"]:
            if key in options and area["id"] not in options[key]["changeAreaIds"]:
                errors.append(f"Area {area['id']}: option linkage is not reciprocal")
            if key in options:
                scoped_components = {item["componentId"] for item in options[key]["componentDispositions"]}
                if not set(area["componentIds"]) <= scoped_components:
                    errors.append(f"Area {area['id']}: component falls outside option scope")
    for option in options.values():
        for key in option["changeAreaIds"]:
            if key in areas and option["id"] not in areas[key]["optionIds"]:
                errors.append(f"Option {option['id']}: area linkage is not reciprocal")
    summaries = document["optionSummaries"]
    if {item["optionId"] for item in summaries} != set(options) or len(summaries) != len(options):
        errors.append("Each option needs exactly one summary")
    for summary in summaries:
        option = options.get(summary["optionId"])
        included, excluded = summary["includedChangeAreaIds"], summary["excludedChangeAreaIds"]
        check_refs(included + excluded, areas, "summary change areas", errors)
        if option and (set(included) & set(excluded) or set(included + excluded) != set(option["changeAreaIds"])):
            errors.append("Summary must partition option change areas without overlap")
        selected = [areas[key] for key in included if key in areas]
        if summary["estimateKind"] == "not-estimable":
            if included or summary["indicativePointsLow"] is not None or summary["indicativePointsHigh"] is not None:
                errors.append("Not-estimable summary must have no included estimates and null bounds")
        else:
            if not selected or any(
                item["status"] != "estimated" or item["pointsLow"] not in anchors or item["pointsHigh"] not in anchors
                for item in selected
            ):
                errors.append("Summary totals require estimated included areas")
            else:
                if (summary["indicativePointsLow"] != sum(item["pointsLow"] for item in selected)
                        or summary["indicativePointsHigh"] != sum(item["pointsHigh"] for item in selected)):
                    errors.append("Summary arithmetic does not match included change areas")
            if summary["estimateKind"] == "complete" and excluded:
                errors.append("Complete total cannot exclude scope")
            if summary["estimateKind"] == "subtotal" and (not excluded or not summary["limitations"]):
                errors.append("Subtotal must declare excluded scope and limitations")


def receipt_checks(document: Record, errors: list[str]) -> None:
    paths = [document["validator"]["path"], document["artifact"]["path"]]
    paths += [item["path"] for item in document["inputs"] + document.get("artifactFiles", [])]
    for value in paths:
        if ".." in Path(value.replace("\\", "/")).parts:
            errors.append(f"Receipt path must stay within the workspace: {value}")
    roles = [item["role"] for item in document["inputs"]]
    if len(roles) != len(set(roles)):
        errors.append("Receipt input roles must be unique")


USAGE_FIELDS = ("calls", "inputTokens", "outputTokens", "cacheReadTokens", "reasoningTokens", "aiCredits")


def sum_usage(records: list[Record]) -> Record:
    totals: Record = {}
    for field in USAGE_FIELDS:
        values = [record[field] for record in records if record[field] is not None]
        nullable = field in {"cacheReadTokens", "reasoningTokens"}
        totals[field] = (sum(values) if values else None) if nullable else sum(values)
    return totals


def usage_matches(actual: Record, expected: Record) -> bool:
    for field in USAGE_FIELDS:
        if field == "aiCredits":
            if abs(actual[field] - expected[field]) > CREDIT_TOLERANCE:
                return False
        elif actual[field] != expected[field]:
            return False
    return True


def usage_checks(document: Record, errors: list[str]) -> None:
    seen: set[str] = set()
    for session in document["sessions"]:
        label = session["sessionId"]
        if label in seen:
            errors.append(f"Duplicate usage session: {label}")
        seen.add(label)
        models = [model["model"] for model in session["models"]]
        if len(models) != len(set(models)):
            errors.append(f"Session {label} repeats a model row")
        if session["status"] == "not-recorded":
            if session["models"] or session["totals"] is not None:
                errors.append(f"Session {label} is not-recorded but carries usage figures")
            if session["reason"] is None:
                errors.append(f"Session {label} needs a reason when usage is not recorded")
            continue
        if not session["models"] or session["totals"] is None:
            errors.append(f"Session {label} needs per-model rows and totals")
            continue
        if session["status"] == "recorded" and session["reason"] is not None:
            errors.append(f"Recorded session {label} must not carry a reason")
        if session["status"] == "in-progress" and session["reason"] is None:
            errors.append(f"In-progress session {label} must explain the snapshot")
        if not usage_matches(session["totals"], sum_usage(session["models"])):
            errors.append(f"Session {label} totals do not equal its model rows")
    measured = [session["totals"] for session in document["sessions"] if session["totals"] is not None]
    if measured and not usage_matches(document["totals"], sum_usage(measured)):
        errors.append("Ledger totals do not equal measured session totals")
    if not measured and any(document["totals"][field] for field in USAGE_FIELDS):
        errors.append("Ledger totals must be zero when no session usage is measured")
    if any(session["status"] != "recorded" for session in document["sessions"]) and not document["limitations"]:
        errors.append("Partial or unrecorded usage requires explicit limitations")


def scorecard_checks(document: Record, errors: list[str]) -> None:
    ids = [dimension["id"] for dimension in document["dimensions"]]
    if set(ids) != SCORECARD_DIMENSIONS or len(ids) != len(set(ids)):
        errors.append("Scorecard must contain each rubric dimension exactly once")
    gaps = [dimension for dimension in document["dimensions"] if dimension["rating"] in {"weak", "not-assessed"}]
    for dimension in gaps:
        if dimension["nextAction"] is None:
            errors.append(f"{dimension['id']} is {dimension['rating']} and needs a next action")
    if document["overall"]["decisionReadiness"] == "ready" and gaps:
        errors.append("Decision readiness cannot be ready while any dimension is weak or not assessed")
    aicost = next((dimension for dimension in document["dimensions"] if dimension["id"] == "SC-AICOST"), None)
    if aicost and document["inputs"]["aiUsage"] is None and aicost["rating"] != "not-assessed":
        errors.append("SC-AICOST must be not-assessed without an AI-usage ledger input")
    sizing = next((dimension for dimension in document["dimensions"] if dimension["id"] == "SC-SIZING"), None)
    if sizing and document["inputs"]["assessment"] is None and sizing["rating"] != "not-assessed":
        errors.append("SC-SIZING must be not-assessed without an options assessment input")
    if document.get("practiceAlignment"):
        alignment_checks(document["practiceAlignment"], document["inputs"]["assessment"] is not None, errors)


def alignment_checks(alignment: Record, has_assessment: bool, errors: list[str]) -> None:
    """Best-practice alignment: fixed dimensions, declared frameworks, actions for gaps, no target without an option."""
    ids = [dimension["id"] for dimension in alignment["dimensions"]]
    if set(ids) != ALIGNMENT_DIMENSIONS or len(ids) != len(set(ids)):
        errors.append("Practice alignment must contain each alignment dimension exactly once")
    frameworks = [framework["id"] for framework in alignment["frameworks"]]
    if len(frameworks) != len(set(frameworks)):
        errors.append("Practice alignment framework IDs must be unique")
    used: set[str] = set()
    for dimension in alignment["dimensions"]:
        for ref in dimension["frameworkRefs"]:
            used.add(ref["framework"])
            if ref["framework"] not in frameworks:
                errors.append(f"{dimension['id']} cites undeclared framework {ref['framework']}")
        if dimension["current"] in {"not-aligned", "not-assessed"} and dimension["nextAction"] is None:
            errors.append(f"{dimension['id']} is {dimension['current']} today and needs a next action")
        if alignment["targetOptionId"] is None and dimension["target"] != "not-assessed":
            errors.append(f"{dimension['id']} has a target rating but no target option is named")
    for framework in frameworks:
        if framework not in used:
            errors.append(f"Practice alignment framework {framework} is declared but never cited")
    if alignment["targetOptionId"] is not None and not has_assessment:
        errors.append("Practice alignment target ratings need an options assessment input")


def effort_band(points_high: int | None) -> str:
    if points_high is None:
        return "withheld"
    for band, ceiling in EFFORT_BANDS:
        if ceiling is None or points_high <= ceiling:
            return band
    return "XL"


def unique_ids(records: list[Record], label: str, errors: list[str], key: str = "id") -> set[str]:
    seen: set[str] = set()
    for record in records:
        if record[key] in seen:
            errors.append(f"Duplicate {label} ID: {record[key]}")
        seen.add(record[key])
    return seen


def no_time_or_money(texts: list[str], label: str, errors: list[str]) -> None:
    for text in texts:
        if TIME_OR_MONEY.search(text):
            errors.append(f"{label} must not state hours, durations, dates or currency: {text[:80]}")


def plan_checks(document: Record, errors: list[str]) -> None:
    unique_ids(document["phases"], "phase", errors)
    unique_ids(document["agencyInputs"], "agency input", errors)
    phase_text = [document["objective"]] + document["entryCriteria"]
    for phase in document["phases"]:
        phase_text += [phase["name"], phase["scope"], *phase["exitCriteria"]]
    no_time_or_money(phase_text, "Plan on a page", errors)
    if document["pathway"]["optionId"] is None and not document["pathway"]["conditional"]:
        errors.append("A plan without a preferred option must be marked conditional")


def sentences(text: str) -> list[str]:
    return [part for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part]


def plain_language_checks(document: Record, errors: list[str]) -> None:
    """Keep the executive-facing summary layer short: capped items and short average sentences."""
    texts: list[tuple[str, str]] = []
    glance = document.get("glance")
    if glance:
        for key in ("whatItDoes", "whereItIsNow", "whereItNeedsToGo", "theGap", "nextStep"):
            texts.append((f"glance.{key}", glance[key]))
        texts += [(f"glance.biggestRisks[{index}]", text) for index, text in enumerate(glance["biggestRisks"])]
    for key, text in (document.get("inShort") or {}).items():
        texts.append((f"inShort.{key}", text))
        if len(sentences(text)) != 1:
            errors.append(f"inShort.{key} must be exactly one sentence")
    all_sentences: list[str] = []
    for label, text in texts:
        words = len(text.split())
        if words > PLAIN_MAX_WORDS:
            errors.append(f"{label} has {words} words; keep it to {PLAIN_MAX_WORDS} or fewer")
        all_sentences += sentences(text)
    if all_sentences:
        average = sum(len(item.split()) for item in all_sentences) / len(all_sentences)
        if average > PLAIN_MAX_AVERAGE_SENTENCE:
            errors.append(f"Glance and In-short average sentence length is {average:.1f} words; keep it to {PLAIN_MAX_AVERAGE_SENTENCE} or fewer")


def report_checks(document: Record, plan: Record, errors: list[str]) -> None:
    plain_language_checks(document, errors)
    kinds = [diagram["kind"] for diagram in document.get("diagrams", [])]
    if len(kinds) != len(set(kinds)):
        errors.append("Report diagrams must have at most one current and one target diagram")
    unique_ids(document["targetGap"], "gap", errors)
    risk_ids = unique_ids(document["inactionRisks"], "risk", errors)
    unique_ids(document["securityData"]["considerations"], "security consideration", errors)
    options = document["effort"]["options"]
    unique_ids(options, "effort option", errors, "optionId")
    for option in options:
        low, high = option["pointsLow"], option["pointsHigh"]
        if (low is None) != (high is None) or (low is not None and low > high):
            errors.append(f"Effort option {option['optionId']} has inconsistent points bounds")
        if option["band"] != effort_band(high):
            errors.append(f"Effort option {option['optionId']} band {option['band']} does not match points (expected {effort_band(high)})")
    effort_text = [document["effort"]["bandBasis"]] + [option["basis"] for option in options]
    effort_text += [profile["why"] for profile in document["effort"]["skillProfiles"]]
    effort_text += [role["focus"] for role in document["effort"]["roles"]]
    no_time_or_money(effort_text, "Effort indication", errors)
    inferred: list[tuple[str, str | None]] = []
    facts = document["securityData"]
    for name in ("exposure", "personalData", "dataClassification", "criticality"):
        if facts[name]["provenance"] == "inferred-agency-to-confirm":
            inferred.append((name, facts[name]["agencyInputId"]))
    for record in document["inactionRisks"] + facts["considerations"]:
        if record["provenance"] == "inferred-agency-to-confirm":
            inferred.append((record["id"], record["agencyInputId"]))
    for profile in document["effort"]["skillProfiles"]:
        if profile["provenance"] == "inferred-agency-to-confirm" and profile["availability"] == "scarce":
            if not any(record["category"] == "skills" for record in document["inactionRisks"]):
                errors.append("Scarce inferred skills need a skills inaction risk for agency confirmation")
    agency = {item["id"]: item for item in plan["agencyInputs"]}
    for label, agency_id in inferred:
        if agency_id is None:
            errors.append(f"{label} is inferred and needs an agency input to confirm it")
        elif agency_id not in agency:
            errors.append(f"{label} references missing agency input {agency_id}")
    for name in ("exposure", "personalData", "dataClassification", "criticality"):
        agency_id = facts[name]["agencyInputId"]
        if agency_id is not None and agency_id not in agency:
            errors.append(f"{name} references missing agency input {agency_id}")
    if plan["applicationId"] != document["applicationId"] or plan["reportRunId"] != document["runId"]:
        errors.append("Plan on a page does not belong to this report")
    if plan["pathway"]["optionId"] != document["pathway"]["preferredOptionId"]:
        errors.append("Plan pathway does not match the report's preferred option")
    if plan["pathway"]["conditional"] != document["pathway"]["conditional"]:
        errors.append("Plan and report disagree on whether the pathway is conditional")
    preferred = next((option for option in options if option["optionId"] == document["pathway"]["preferredOptionId"]), None)
    if preferred is not None and plan["effortBand"] != preferred["band"]:
        errors.append("Plan effort band does not match the preferred option's band")
    for risk in plan["keyRisks"]:
        if risk["riskId"] not in risk_ids:
            errors.append(f"Plan key risk {risk['riskId']} is not in the report's inaction risks")
    if document["consumption"]["unrecordedSessions"] and not any("not recorded" in text.lower() or "unrecorded" in text.lower() for text in document["limitations"]):
        errors.append("Unrecorded AI usage must be disclosed in report limitations")


def validate(document: Record, evidence: Record | None = None, brief: Record | None = None,
             plan: Record | None = None) -> list[str]:
    errors = schema_errors(document)
    if errors:
        return errors
    kind = document["packageType"]
    if kind == "validation-receipt":
        receipt_checks(document, errors)
        return errors
    if kind == "ai-usage-ledger":
        usage_checks(document, errors)
        return errors
    if kind == "executive-scorecard":
        scorecard_checks(document, errors)
        return errors
    if kind == "plan-on-a-page":
        plan_checks(document, errors)
        return errors
    if kind == "application-assessment-report":
        if plan is None:
            return ["Explicit plan-on-a-page is required"]
        prerequisite_errors = validate(plan) if plan.get("packageType") == "plan-on-a-page" else ["Wrong plan packageType"]
        if prerequisite_errors:
            return [f"Plan prerequisite: {message}" for message in prerequisite_errors]
        report_checks(document, plan, errors)
        return errors
    if kind == "reconciled-assessment":
        evidence_checks(document, errors)
        return errors
    if evidence is None:
        return ["Explicit evidence package is required"]
    prerequisite_errors = validate(evidence) if evidence.get("packageType") == "reconciled-assessment" else ["Wrong evidence packageType"]
    if prerequisite_errors:
        return [f"Evidence prerequisite: {message}" for message in prerequisite_errors]
    if kind == "assessment-brief":
        brief_checks(document, evidence, errors)
        return errors
    if brief is None:
        return ["Explicit confirmed brief is required"]
    prerequisite_errors = validate(brief, evidence) if brief.get("packageType") == "assessment-brief" else ["Wrong brief packageType"]
    if prerequisite_errors:
        return [f"Brief prerequisite: {message}" for message in prerequisite_errors]
    assessment_checks(document, evidence, brief, errors)
    return errors


def workspace_path(workspace: Path, value: str) -> Path:
    if Path(value).is_absolute() or PureWindowsPath(value).is_absolute():
        raise ValueError(f"Expected workspace-relative path: {value}")
    path = (workspace / value.replace("\\", "/")).resolve()
    if not path.is_relative_to(workspace.resolve()):
        raise ValueError(f"Path escapes workspace: {value}")
    return path


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def receipt_disk_checks(document: Record, workspace: Path) -> list[str]:
    errors: list[str] = []
    hashed = [document["artifact"]] + document["inputs"] + document.get("artifactFiles", [])
    for item in hashed:
        path = workspace_path(workspace, item["path"])
        if not path.is_file():
            errors.append(f"Receipt file missing: {item['path']}")
        elif sha256_file(path) != item["sha256"]:
            errors.append(f"Receipt hash mismatch (file changed since validation): {item['path']}")
    validator_path = workspace_path(workspace, document["validator"]["path"])
    if not validator_path.is_file() or sha256_file(validator_path) != document["validator"]["sha256"]:
        LOGGER.warning("Validator differs from the version recorded in the receipt; re-validate if behaviour changed.")
    return errors


def disk_checks(document: Record, workspace: Path, artifact: Path,
                evidence_path: Path | None, brief_path: Path | None,
                plan_path: Path | None = None) -> list[str]:
    if document["packageType"] == "validation-receipt":
        return receipt_disk_checks(document, workspace)
    errors: list[str] = []
    for value in document.get("artifacts", {}).values():
        if value is not None and not workspace_path(workspace, value).is_file():
            errors.append(f"Missing artifact: {value}")
    self_key = {
        "reconciled-assessment": "evidence",
        "modernisation-options-assessment": "assessmentJson",
        "executive-scorecard": "scorecardJson",
        "application-assessment-report": "reportJson",
        "plan-on-a-page": "planJson",
    }.get(document["packageType"])
    if self_key and workspace_path(workspace, document["artifacts"][self_key]) != artifact.resolve():
        errors.append("Artifact self-path does not match file being validated")
    if "inputPackage" in document:
        if evidence_path is None or workspace_path(workspace, document["inputPackage"]["path"]) != evidence_path.resolve():
            errors.append("Referenced evidence path does not match explicit evidence file")
    if "confirmedBrief" in document:
        if brief_path is None or workspace_path(workspace, document["confirmedBrief"]["path"]) != brief_path.resolve():
            errors.append("Referenced brief path does not match explicit brief file")
    if document["packageType"] == "modernisation-options-assessment":
        html_path = workspace_path(workspace, document["artifacts"]["assessmentHtml"])
        if html_path.is_file():
            errors.extend(html_report_errors(html_path.read_text(encoding="utf-8")))
    if document["packageType"] == "executive-scorecard":
        for name, reference in document["inputs"].items():
            if reference is not None and not workspace_path(workspace, reference["path"]).is_file():
                errors.append(f"Missing scorecard input {name}: {reference['path']}")
        html_path = workspace_path(workspace, document["artifacts"]["executiveHtml"])
        sections = APPLICATION_REPORT_SECTIONS if document.get("presentation") == "application-report" else EXECUTIVE_SECTIONS
        if html_path.is_file():
            errors.extend(html_report_errors(html_path.read_text(encoding="utf-8"), sections))
    if document["packageType"] == "application-assessment-report":
        for name, reference in document["inputs"].items():
            if reference is not None and not workspace_path(workspace, reference["path"]).is_file():
                errors.append(f"Missing report input {name}: {reference['path']}")
        report_inputs = document["inputs"]
        loaded: dict[str, Record] = {}
        expected_types = {
            "evidence": "reconciled-assessment",
            "brief": "assessment-brief",
            "assessment": "modernisation-options-assessment",
            "scorecard": "executive-scorecard",
            "aiUsage": "ai-usage-ledger",
            "planOnAPage": "plan-on-a-page",
        }
        for name, expected_type in expected_types.items():
            reference = report_inputs.get(name)
            if reference is not None:
                package = referenced_package(workspace, reference, name, errors)
                if package is not None:
                    loaded[name] = package
                    check_package_identity(package, reference, name, expected_type,
                                           document["applicationId"], errors)
        review_reference = report_inputs.get("review")
        if review_reference is not None:
            review = referenced_package(workspace, review_reference, "review", errors)
            if review is not None:
                loaded["review"] = review
                check_package_identity(review, review_reference, "review", None,
                                       document["applicationId"], errors)
        errors.extend(check_related_package_inputs(report_inputs, loaded, workspace))
        if plan_path is not None and workspace_path(
            workspace, report_inputs["planOnAPage"]["path"]
        ) != plan_path.resolve():
            errors.append("Report planOnAPage input path does not match the explicit plan")
        html_path = workspace_path(workspace, document["artifacts"]["reportHtml"])
        if html_path.is_file():
            errors.extend(html_report_errors(html_path.read_text(encoding="utf-8"), APPLICATION_REPORT_SECTIONS))
    if document["packageType"] == "executive-scorecard":
        loaded = {}
        expected_types = {
            "evidence": "reconciled-assessment",
            "brief": "assessment-brief",
            "assessment": "modernisation-options-assessment",
            "aiUsage": "ai-usage-ledger",
        }
        for name, expected_type in expected_types.items():
            reference = document["inputs"].get(name)
            if reference is not None:
                package = referenced_package(workspace, reference, name, errors)
                if package is not None:
                    loaded[name] = package
                    check_package_identity(package, reference, name, expected_type,
                                           document["applicationId"], errors)
        review_reference = document["inputs"].get("review")
        if review_reference is not None:
            review = referenced_package(workspace, review_reference, "review", errors)
            if review is not None:
                check_package_identity(review, review_reference, "review", None,
                                       document["applicationId"], errors)
        errors.extend(check_related_package_inputs(document["inputs"], loaded, workspace))
    if document["packageType"] == "application-assessment-report":
        for diagram in document.get("diagrams", []):
            for key, digest in (("specPath", "specSha256"), ("htmlPath", "sha256")):
                path = workspace_path(workspace, diagram[key])
                if not path.is_file():
                    errors.append(f"Missing {diagram['kind']} diagram file: {diagram[key]}")
                elif sha256_file(path) != diagram[digest]:
                    errors.append(f"{diagram['kind']} diagram hash mismatch: {diagram[key]}")
                elif key == "htmlPath":
                    errors.extend(diagram_page_errors(path.read_text(encoding="utf-8")))
    if document["packageType"] == "plan-on-a-page":
        html_path = workspace_path(workspace, document["artifacts"]["planHtml"])
        if html_path.is_file():
            errors.extend(html_report_errors(html_path.read_text(encoding="utf-8"), PLAN_SECTIONS))
    return errors


def referenced_package(workspace: Path, reference: Record, label: str, errors: list[str]) -> Record | None:
    path = workspace_path(workspace, reference["path"])
    if not path.is_file():
        return None
    try:
        value = read_json(path)
    except (OSError, ValueError) as error:
        errors.append(f"Invalid {label} input JSON at {reference['path']}: {error}")
        return None
    if not isinstance(value, dict):
        errors.append(f"{label} input must be a JSON object: {reference['path']}")
        return None
    return value


def check_package_identity(package: Record, reference: Record, label: str, expected_type: str | None,
                           application_id: str, errors: list[str]) -> None:
    if expected_type and package.get("packageType") != expected_type:
        errors.append(f"{label} input has packageType {package.get('packageType')!r}; expected {expected_type}")
    application = package.get("application")
    package_application = package.get("applicationId") or (
        application.get("id") if isinstance(application, dict) else None
    )
    if package_application != application_id:
        errors.append(f"{label} input application does not match the containing package")
    package_run = package.get("runId", package.get("id"))
    if reference.get("runId") is None or reference.get("runId") != package_run:
        errors.append(f"{label} input run identity does not match its referenced runId")


def check_related_package_inputs(inputs: Record, loaded: dict[str, Record], workspace: Path) -> list[str]:
    errors: list[str] = []
    evidence_ref = inputs.get("evidence")
    evidence = loaded.get("evidence")
    if evidence_ref and evidence:
        expected = evidence_ref
        assessment = loaded.get("assessment")
        if assessment and not same_package_ref(assessment.get("inputPackage"), expected, workspace):
            errors.append("Assessment input package does not match the referenced evidence package")
        brief = loaded.get("brief")
        if brief and not same_package_ref(brief.get("inputPackage"), expected, workspace):
            errors.append("Brief input package does not match the referenced evidence package")
    brief = loaded.get("brief")
    assessment = loaded.get("assessment")
    if brief and assessment:
        confirmation = assessment.get("confirmedBrief") or {}
        if confirmation.get("id") != brief.get("id"):
            errors.append("Assessment confirmed brief does not match the referenced brief package")
        if not same_package_ref(assessment.get("inputPackage"), brief.get("inputPackage"), workspace):
            errors.append("Assessment and confirmed brief reference different input packages")
    scorecard = loaded.get("scorecard")
    scorecard_inputs = scorecard.get("inputs") if scorecard else None
    if isinstance(scorecard_inputs, dict):
        for name, scorecard_ref in scorecard_inputs.items():
            report_ref = inputs.get(name)
            if report_ref is not None and scorecard_ref is not None and not same_package_ref(
                scorecard_ref, report_ref, workspace
            ):
                errors.append(f"Scorecard {name} input does not match the report input")
    return errors


def same_package_ref(left: Record | None, right: Record | None, workspace: Path) -> bool:
    if not isinstance(left, dict) or not isinstance(right, dict):
        return False
    try:
        return left.get("runId") == right.get("runId") and (
            workspace_path(workspace, left["path"]) == workspace_path(workspace, right["path"])
        )
    except (KeyError, ValueError):
        return False


def relative_to_workspace(workspace: Path, path: Path) -> str:
    resolved = path.resolve()
    if not resolved.is_relative_to(workspace.resolve()):
        raise ValueError(f"Receipt requires paths inside the workspace: {path}")
    return resolved.relative_to(workspace.resolve()).as_posix()


def git_state(workspace: Path) -> tuple[str | None, bool | None]:
    """Read-only workspace revision capture; returns nulls when Git is unavailable."""
    try:
        commit = subprocess.run(["git", "-C", str(workspace), "rev-parse", "HEAD"], capture_output=True,
                                text=True, check=True, timeout=30).stdout.strip()
        status = subprocess.run(["git", "-C", str(workspace), "status", "--porcelain", "--untracked-files=no"],
                                capture_output=True, text=True, check=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return None, None
    return (commit if re.fullmatch(r"[a-f0-9]{40}", commit) else None), bool(status.strip())


def build_receipt(document: Record, args: argparse.Namespace, errors: list[str], disk_checked: bool) -> Record:
    workspace = args.workspace
    commit, dirty = git_state(workspace)
    input_paths: dict[str, Path] = {}
    declared_inputs = document.get("inputs", {})
    if isinstance(declared_inputs, dict):
        for role, reference in declared_inputs.items():
            if isinstance(reference, dict) and reference.get("path"):
                input_paths[role] = workspace_path(workspace, reference["path"])
    for role, path in (("evidence", args.evidence), ("brief", args.brief), ("plan", args.plan)):
        if path is not None:
            input_paths[role] = path.resolve()
    package_input = document.get("inputPackage")
    if isinstance(package_input, dict) and package_input.get("path"):
        input_paths.setdefault("inputPackage", workspace_path(workspace, package_input["path"]))
    inputs = [
        {"role": role, "path": relative_to_workspace(workspace, path), "sha256": sha256_file(path)}
        for role, path in sorted(input_paths.items()) if path.is_file()
    ]
    artifact_files = []
    referenced = {item for item in document.get("artifacts", {}).values() if item}
    for diagram in document.get("diagrams", []) if document.get("packageType") == "application-assessment-report" else []:
        referenced |= {diagram["specPath"], diagram["htmlPath"]}
    for value in sorted(referenced):
        path = workspace_path(workspace, value)
        if path.is_file() and path.resolve() != args.artifact.resolve():
            artifact_files.append({"path": value.replace("\\", "/"), "sha256": sha256_file(path)})
    arguments = [relative_to_workspace(workspace, args.artifact)]
    for flag, path in (("--evidence", args.evidence), ("--brief", args.brief), ("--plan", args.plan)):
        if path is not None:
            arguments += [flag, relative_to_workspace(workspace, path)]
    arguments += ["--workspace", "."]
    checks = ["contract schema", "cross-record references and package-specific semantics"]
    if disk_checked:
        checks.append("workspace artifact existence and referenced-path identity")
        if document.get("packageType") in {"modernisation-options-assessment", "executive-scorecard",
                                           "application-assessment-report", "plan-on-a-page"}:
            checks.append("offline HTML sections, placeholders, CSP and active-content restrictions")
        if document.get("packageType") == "application-assessment-report" and document.get("diagrams"):
            checks.append("interactive diagram file hashes and no external resources")
    limitations = list(RECEIPT_LIMITATIONS)
    script = Path(__file__).resolve()
    if script.is_relative_to(workspace.resolve()):
        validator_path = script.relative_to(workspace.resolve()).as_posix()
    else:
        validator_path = script.relative_to(script.parents[2]).as_posix()
        limitations.append("Validator ran from outside the workspace; its path is skill-relative.")
    if not disk_checked:
        limitations.append("Workspace disk checks were skipped because structural validation failed first.")
    if commit is None:
        limitations.append("Workspace Git revision could not be captured.")
    elif dirty:
        limitations.append("Workspace had uncommitted tracked changes when validated; the commit alone does not identify the validated content.")
    return {
        "schemaVersion": "1.2",
        "packageType": "validation-receipt",
        "validatedAt": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "validator": {"path": validator_path, "sha256": sha256_file(Path(__file__))},
        "workspace": {"root": ".", "commit": commit, "uncommittedChanges": dirty},
        "artifact": {
            "path": arguments[0], "sha256": sha256_file(args.artifact),
            "packageType": document["packageType"], "runId": document.get("runId", document.get("id")),
        },
        "inputs": inputs,
        "artifactFiles": artifact_files,
        "arguments": arguments,
        "result": "failed" if errors else "passed",
        "exitCode": 1 if errors else 0,
        "checksPerformed": checks,
        "errors": errors,
        "limitations": limitations,
    }


def write_receipt(path: Path, receipt: Record) -> None:
    if path.exists():
        raise ValueError(f"Refusing to overwrite existing receipt: {path}")
    problems = schema_errors(receipt)
    if problems:
        raise ValueError(f"Generated receipt failed its own contract: {problems}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    LOGGER.info("Validation receipt written: %s", path)


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--brief", type=Path)
    parser.add_argument("--plan", type=Path, help="Plan on a page required when validating an application assessment report")
    parser.add_argument("--workspace", type=Path)
    parser.add_argument("--brief-digest", action="store_true", help="Print canonical brief content digest; does not confer approval")
    parser.add_argument("--receipt", type=Path, help="Write a portable validation-receipt JSON (requires --workspace; never overwrites)")
    return parser


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = create_parser().parse_args()
    try:
        document = read_json(args.artifact)
        if args.brief_digest:
            if document.get("packageType") != "assessment-brief":
                raise ValueError("--brief-digest requires an assessment brief")
            print(brief_digest(document))
            return 0
        if args.receipt and not args.workspace:
            raise ValueError("--receipt requires --workspace so recorded paths are workspace-relative")
        if args.receipt and document.get("packageType") == "validation-receipt":
            raise ValueError("--receipt cannot be used when validating a receipt")
        evidence = read_json(args.evidence) if args.evidence else None
        brief = read_json(args.brief) if args.brief else None
        plan = read_json(args.plan) if args.plan else None
        errors = validate(document, evidence, brief, plan)
        disk_checked = not errors and args.workspace is not None
        if disk_checked:
            errors.extend(disk_checks(document, args.workspace, args.artifact, args.evidence, args.brief, args.plan))
        for error in errors:
            LOGGER.error("%s", error)
        if args.receipt:
            write_receipt(args.receipt, build_receipt(document, args, errors, disk_checked))
        if errors:
            return 1
        LOGGER.info("Structural and semantic checks passed.")
        for label, path in [("artifact", args.artifact), ("evidence", args.evidence), ("brief", args.brief), ("plan", args.plan)]:
            if path is not None:
                LOGGER.info("%s SHA-256: %s", label, hashlib.sha256(path.read_bytes()).hexdigest())
        if not args.workspace:
            LOGGER.warning("Disk artifact existence/path checks not performed; supply --workspace.")
        LOGGER.info("Claim truth, genuine consent, source equivalence, work overlap and Markdown agreement require manual review.")
        return 0
    except (OSError, ValueError) as error:
        LOGGER.error("%s", error)
        return 2
    except KeyboardInterrupt:
        LOGGER.error("Validation interrupted")
        return 130


if __name__ == "__main__":
    sys.exit(main())
