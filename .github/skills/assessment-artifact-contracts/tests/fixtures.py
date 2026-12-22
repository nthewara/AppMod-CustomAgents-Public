"""Synthetic handoff fixtures; these are not real scanner or source findings."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

DIMENSIONS = [
    "runtime-support", "dependency-vulnerabilities", "code-security",
    "maintainability-modernisation", "architecture-integrations", "deployment-cloud-readiness",
]


def evidence_fixture() -> dict[str, Any]:
    package: dict[str, Any] = {
        "schemaVersion": "1.2", "packageType": "reconciled-assessment",
        "runId": "evidence-run", "status": "completed-with-review",
        "application": {"id": "app", "name": "Synthetic app", "scopeDescription": "Two synthetic components", "exclusions": []},
        "sources": [{
            "id": "s1", "root": "source", "repository": None, "revision": "synthetic-rev",
            "revisionBasis": "Synthetic fixture identity", "access": "available",
        }],
        "inputs": [
            {
                "id": key, "path": f"inputs/{key}.md", "format": "markdown",
                "tool": tool, "toolVersion": None, "assessedAt": None, "rules": [],
                "declaredScope": "Synthetic declared scope", "sourceIds": ["s1"],
                "assessedRevision": "synthetic-rev", "revisionMatch": "matched",
                "readability": "readable", "limitations": ["Synthetic, not an actual export"],
            }
            for key, tool in [("i1", "CAST"), ("i2", "Modernise CLI")]
        ],
        "components": [
            {"id": key, "name": key, "kind": "service", "sourceIds": ["s1"],
             "paths": [f"source/{key}"], "languages": [language], "evidenceIds": ["e-source"]}
            for key, language in [("c1", "C#"), ("c2", "CFML")]
        ],
        "evidence": [
            {"id": "e-source", "kind": "source", "inputId": None, "sourceId": "s1",
             "locator": "source/c1/example.cs:1; source/c2/example.cfm:1",
             "claim": "Synthetic source inventory", "confidence": "low", "limitations": ["Fixture only"]},
            *[
                {"id": f"e-{key}", "kind": "scanner", "inputId": key, "sourceId": "s1",
                 "locator": f"inputs/{key}.md#scope", "claim": "Synthetic scope statement",
                 "confidence": "low", "limitations": ["Fixture only"]}
                for key in ["i1", "i2"]
            ],
        ],
        "findings": [
            {"id": key, "originalFindingIds": [key], "inputIds": [input_id], "componentIds": ["c1"],
             "dimension": "code-security", "originalLabels": ["synthetic"],
             "claim": claim, "basis": "reported", "evidenceIds": [f"e-{input_id}"],
             "confidence": "low", "limitations": ["Fixture only"]}
            for key, input_id, claim in [("f1", "i1", "Synthetic claim A"), ("f2", "i2", "Synthetic conflicting claim B")]
        ],
        "inputCoverage": [], "coverage": [],
        "reviews": [{
            "id": "r1", "category": "discrepancy", "componentIds": ["c1"],
            "dimension": "code-security", "material": True,
            "claims": [
                {"text": "Synthetic claim A", "findingIds": ["f1"], "evidenceIds": ["e-i1"]},
                {"text": "Synthetic claim B", "findingIds": ["f2"], "evidenceIds": ["e-i2"]},
            ],
            "impact": "Withhold affected security conclusion", "suggestedResolution": None,
            "confidence": "low", "status": "open", "decision": None, "decisionProvenance": None,
            "resolutionEvidenceIds": [], "withheldConclusions": ["c1 security conclusion"],
            "evidenceNeeded": ["Matching-rule source check"],
        }],
        "manualChecks": [], "limitations": ["Synthetic fixture"],
        "validation": {"method": "manual", "limitations": ["Fixture only"]},
        "artifacts": {
            "evidence": "compiled-assessment/app/evidence-run/evidence.json",
            "reconciliation": "compiled-assessment/app/evidence-run/reconciliation.md",
            "toBeReviewed": "compiled-assessment/app/evidence-run/to-be-reviewed.md",
            "brief": "compiled-assessment/app/evidence-run/assessment-brief.json",
        },
    }
    for component in package["components"]:
        for dimension in DIMENSIONS:
            references = []
            for input_record in package["inputs"]:
                key = f"{input_record['id']}-{component['id']}-{dimension}"
                references.append(key)
                unsupported = component["id"] == "c2"
                package["inputCoverage"].append({
                    "id": key, "inputId": input_record["id"], "componentId": component["id"],
                    "language": component["languages"][0], "dimension": dimension,
                    "scope": "unsupported" if unsupported else "included",
                    "status": "unassessed" if unsupported else "partial", "method": "Synthetic inspection",
                    "findingIds": [], "evidenceIds": [f"e-{input_record['id']}"],
                    "reason": "Synthetic declared tool scope", "limitations": ["Fixture only"],
                })
            package["coverage"].append({
                "componentId": component["id"], "language": component["languages"][0],
                "dimension": dimension, "status": "unassessed" if component["id"] == "c2" else "partial",
                "findingIds": [], "evidenceIds": ["e-source"], "reason": "Synthetic aggregate",
                "residualUnknowns": ["Not a real assessment"], "inputCoverageIds": references,
            })
    next(row for row in package["coverage"] if row["componentId"] == "c1" and row["dimension"] == "code-security").update(
        status="conflicting", findingIds=["f1", "f2"], evidenceIds=["e-i1", "e-i2"]
    )
    return package


def brief_fixture() -> dict[str, Any]:
    return {
        "schemaVersion": "1.2", "packageType": "assessment-brief", "id": "brief-1",
        "status": "draft", "applicationId": "app",
        "inputPackage": {"path": "compiled-assessment/app/evidence-run/evidence.json", "runId": "evidence-run"},
        "sources": [{"sourceId": "s1", "revision": "synthetic-rev"}],
        "targetAlternatives": [{
            "id": "target-1", "name": "Hybrid hypothesis",
            "description": "Synthetic replatform c1; rebuild c2", "componentIds": ["c1", "c2"],
        }],
        "idealTargetId": "target-1", "constraints": [], "unknowns": ["Synthetic limitations"],
        "priorities": ["Risk reduction"],
        "rubric": {
            "id": "provisional", "basis": "provisional",
            "anchors": [{"points": value, "description": f"Synthetic anchor {value}"} for value in [1, 2, 3, 5, 8, 13]],
            "limitations": ["Not time"],
        },
        "confirmation": None,
    }


def assessment_fixture(evidence: dict[str, Any], brief: dict[str, Any]) -> dict[str, Any]:
    prefix = evidence["runId"] + "::"
    reviews = deepcopy(evidence["reviews"])
    for review in reviews:
        review["id"] = prefix + review["id"]
        review["resolutionEvidenceIds"] = [prefix + key for key in review["resolutionEvidenceIds"]]
        for claim in review["claims"]:
            for field in ("evidenceIds", "findingIds"):
                claim[field] = [prefix + key for key in claim[field]]
    return {
        "schemaVersion": "1.2", "packageType": "modernisation-options-assessment",
        "runId": "architect-run", "status": "completed-with-review", "applicationId": "app",
        "inputPackage": deepcopy(brief["inputPackage"]),
        "confirmedBrief": {
            "path": "compiled-assessment/app/confirmed-run/assessment-brief.json",
            "id": brief["id"], "contentSha256": brief["confirmation"]["contentSha256"],
        },
        "evidence": [], "labelMappings": [],
        "options": [{
            "id": "o1", "name": "Hybrid", "briefOptionIds": ["target-1"],
            "componentDispositions": [
                {"componentId": "c1", "disposition": "Replatform", "rationale": "Synthetic minimal change"},
                {"componentId": "c2", "disposition": "Rebuild", "rationale": "Synthetic redesign"},
            ],
            "architecturalChange": "Synthetic hybrid redesign", "targetDescription": "Confirmed synthetic target",
            "applicability": "Synthetic assessment comparison",
            "benefits": ["Synthetic structural simplification"],
            "migrationRisks": ["Synthetic transition risk"], "limitations": ["Fixture only"],
            "evidenceIds": [prefix + "e-source"], "findingIds": [prefix + "f1", prefix + "f2"],
            "reviewIds": [prefix + "r1"], "implications": [], "tradeOffs": [],
            "riskReduction": [], "residualRisks": ["Unknown CFML coverage"],
            "operationalAndCostImplications": [], "assumptions": [], "dependencies": [],
            "confidence": "low", "conclusionStatus": "partial",
            "withheldReasons": ["Security conflict unresolved"], "changeAreaIds": ["a1", "a2"],
        }],
        "changeAreas": [
            {
                "id": "a1", "optionIds": ["o1"], "componentIds": ["c1"], "description": "Affected security change",
                "evidenceIds": [prefix + "e-source"], "reviewIds": [prefix + "r1"], "status": "withheld",
                "pointsLow": None, "pointsHigh": None, "rubricId": brief["rubric"]["id"],
                "drivers": ["Unresolved security evidence"], "assumptions": [], "dependencies": [],
                "confidence": "low", "furtherAssessmentNeeded": ["Resolve contradiction"],
            },
            {
                "id": "a2", "optionIds": ["o1"], "componentIds": ["c2"], "description": "Synthetic source-informed area",
                "evidenceIds": [prefix + "e-source"], "reviewIds": [], "status": "estimated",
                "pointsLow": 3, "pointsHigh": 5, "rubricId": brief["rubric"]["id"],
                "drivers": ["Synthetic known scope"], "assumptions": ["Fixture only"], "dependencies": [],
                "confidence": "low", "furtherAssessmentNeeded": [],
            },
        ],
        "optionSummaries": [{
            "optionId": "o1", "conclusion": "Partial only", "estimateKind": "subtotal",
            "indicativePointsLow": 3, "indicativePointsHigh": 5, "includedChangeAreaIds": ["a2"],
            "excludedChangeAreaIds": ["a1"], "limitations": ["Security scope excluded"],
        }],
        "successCriteria": [{
            "id": "sc1", "componentIds": ["c1"], "optionIds": ["o1"],
            "baseline": None, "target": "All in-scope runtimes supported at the agreed completion date",
            "verificationMethod": "Compare runtime inventory against vendor lifecycle references",
            "evidenceIds": [prefix + "e-source"], "status": "proposed",
            "confirmationProvenance": None, "limitations": ["Completion date not yet agreed"],
        }],
        "reviews": reviews, "limitations": ["Synthetic only"],
        "validation": {"method": "manual", "limitations": ["Not a real assessment"]},
        "policyView": {"status": "deferred", "reason": "Optional future extension"},
        "artifacts": {
            "assessmentJson": "compiled-assessment/app/architect-run/assessment.json",
            "assessmentMarkdown": "compiled-assessment/app/architect-run/assessment.md",
            "assessmentHtml": "compiled-assessment/app/architect-run/assessment.html",
            "toBeReviewed": "compiled-assessment/app/architect-run/to-be-reviewed.md",
        },
    }


def ai_usage_fixture() -> dict[str, Any]:
    """Synthetic AI-usage ledger; figures are fabricated for validation only."""
    model = {
        "model": "synthetic-model", "calls": 2, "inputTokens": 100, "outputTokens": 20,
        "cacheReadTokens": 50, "reasoningTokens": None, "aiCredits": 1.5,
    }
    totals = {key: model[key] for key in ("calls", "inputTokens", "outputTokens", "cacheReadTokens", "reasoningTokens", "aiCredits")}
    return {
        "schemaVersion": "1.2", "packageType": "ai-usage-ledger", "applicationId": "app",
        "runId": "usage-run", "capturedAt": "2026-10-19T10:00:00Z",
        "source": "copilot-session-store", "unit": "ai-credits",
        "sessions": [
            {"sessionId": "session-a", "role": "assessment", "relatedRunIds": ["evidence-run"],
             "status": "recorded", "reason": None, "models": [deepcopy(model)], "totals": deepcopy(totals)},
            {"sessionId": "session-b", "role": "original run", "relatedRunIds": [],
             "status": "not-recorded", "reason": "Usage held on another workstation", "models": [], "totals": None},
        ],
        "totals": deepcopy(totals),
        "limitations": ["Synthetic ledger; one session not recorded"],
    }


def scorecard_fixture() -> dict[str, Any]:
    """Synthetic executive scorecard with every rubric dimension."""
    ids = [
        "SC-INTEGRITY", "SC-TRACEABILITY", "SC-COMPLETENESS", "SC-ACCURACY", "SC-COVERAGE",
        "SC-SECURITY", "SC-TARGET", "SC-SIZING", "SC-REVIEWS", "SC-AICOST",
    ]
    dimensions = [
        {"id": key, "name": key.title(), "rating": "adequate", "rule": "Synthetic rule",
         "finding": "Synthetic finding", "businessImpact": "Synthetic impact",
         "evidence": ["inputs/evidence.json"], "nextAction": None}
        for key in ids
    ]
    return {
        "schemaVersion": "1.2", "packageType": "executive-scorecard", "applicationId": "app",
        "runId": "exec-run", "generatedAt": "2026-10-19T10:00:00Z",
        "inputs": {
            "evidence": {"path": "out/evidence.json", "runId": "evidence-run"},
            "brief": None, "assessment": {"path": "out/assessment.json", "runId": "assessment-run"},
            "review": None, "aiUsage": {"path": "out/ai-usage.json", "runId": "usage-run"},
        },
        "dimensions": dimensions,
        "overall": {"decisionReadiness": "ready", "rationale": "Synthetic rationale"},
        "limitations": [],
        "artifacts": {
            "scorecardJson": "out/scorecard.json",
            "executiveMarkdown": "out/executive-summary.md",
            "executiveHtml": "out/executive-summary.html",
        },
    }


def alignment_fixture() -> dict[str, Any]:
    """Synthetic best-practice alignment block with every alignment dimension."""
    ids = ["BP-SECURITY", "BP-CURRENCY", "BP-MAINTAINABILITY", "BP-INTEGRATION", "BP-RELIABILITY",
           "BP-OPERATIONS", "BP-PERFORMANCE", "BP-COST", "BP-DATA", "BP-EXPERIENCE"]
    return {
        "targetOptionId": "o1", "targetConditional": True,
        "frameworks": [{"id": "WAF", "name": "Synthetic framework", "version": "current",
                        "reference": "https://example.test/waf", "covers": "Synthetic scope"}],
        "dimensions": [
            {"id": key, "name": key.title(), "frameworkRefs": [{"framework": "WAF", "clause": "Synthetic pillar"}],
             "current": "partly-aligned", "target": "aligned", "finding": "Synthetic finding",
             "targetBasis": "Synthetic basis", "businessImpact": "Synthetic impact",
             "evidence": ["inputs/evidence.json"], "confidence": "medium", "nextAction": None}
            for key in ids
        ],
        "limitations": [],
    }


def plan_fixture() -> dict[str, Any]:
    """Synthetic plan on a page; no dates, durations or currency."""
    return {
        "schemaVersion": "1.2", "packageType": "plan-on-a-page", "applicationId": "app",
        "runId": "report-run", "reportRunId": "report-run",
        "objective": "Move the synthetic app to a supported platform without losing behaviour",
        "pathway": {"optionId": "o1", "label": "Synthetic option", "conditional": True},
        "phases": [
            {"id": "PH-1", "name": "Confirm", "scope": "Close evidence gaps", "exitCriteria": ["Brief re-confirmed"]},
            {"id": "PH-2", "name": "Modernise", "scope": "Change the first component", "exitCriteria": ["Parity tests pass"]},
        ],
        "agencyInputs": [
            {"id": "AGY-001", "type": "confirmation", "item": "Confirm exposure", "why": "Inferred from config",
             "linkedIds": ["exposure"], "owner": None},
        ],
        "entryCriteria": ["Agency inputs answered"],
        "effortBand": "M",
        "keyRisks": [{"riskId": "RISK-001", "response": "Upgrade runtime first"}],
        "limitations": [],
        "artifacts": {"planJson": "out/plan-on-a-page.json", "planMarkdown": "out/plan-on-a-page.md", "planHtml": "out/plan-on-a-page.html"},
    }


def report_fixture() -> dict[str, Any]:
    """Synthetic application assessment report consistent with plan_fixture()."""
    def fact(value: str, provenance: str = "observed", agency: str | None = None) -> dict[str, Any]:
        return {"value": value, "detail": "Synthetic detail", "provenance": provenance, "confidence": "medium",
                "evidence": ["source/config.xml:1"], "agencyInputId": agency}
    return {
        "schemaVersion": "1.2", "packageType": "application-assessment-report", "applicationId": "app",
        "applicationName": "Synthetic app", "runId": "report-run", "generatedAt": "2026-10-19T10:00:00Z",
        "status": "completed-with-review",
        "inputs": {
            "evidence": {"path": "out/evidence.json", "runId": "evidence-run"}, "brief": None, "assessment": None,
            "review": None, "scorecard": {"path": "out/scorecard.json", "runId": "exec-run"}, "aiUsage": None,
            "planOnAPage": {"path": "out/plan-on-a-page.json", "runId": "report-run"},
        },
        "summary": {
            "headline": "Synthetic headline", "description": "Synthetic description", "users": ["Officers"],
            "functions": [{"name": "Search", "description": "Find records", "featureIds": ["FEAT-001"]}],
            "informationAssets": [{"name": "Person records", "description": "Names", "evidence": ["db/person.sql"]}],
        },
        "currentState": {"overview": "Synthetic", "characteristics": [{"area": "Runtime", "description": "Old runtime", "evidence": ["app.csproj:1"]}], "technicalReport": None},
        "targetGap": [{"id": "GAP-001", "area": "Runtime", "current": "Old", "target": "Supported", "gap": "Upgrade",
                       "size": "medium", "changeAreaIds": [], "evidence": ["app.csproj:1"]}],
        "pathway": {"preferredOptionId": "o1", "preferredLabel": "Synthetic option", "conditional": True, "rationale": "Synthetic",
                    "alternatives": [], "componentDispositions": [{"component": "web", "disposition": "Refactor", "note": "Synthetic"}]},
        "inactionRisks": [{"id": "RISK-001", "category": "unsupported-technology", "title": "Old runtime", "consequence": "No patches",
                           "supportEnd": "2022-04-26", "references": ["https://learn.microsoft.com/lifecycle"], "provenance": "observed",
                           "evidence": ["app.csproj:1"], "agencyInputId": None}],
        "securityData": {
            "exposure": fact("internal", "inferred-agency-to-confirm", "AGY-001"),
            "personalData": fact("names"), "dataClassification": fact("unknown"), "criticality": fact("unknown"),
            "considerations": [],
        },
        "effort": {
            "bandBasis": "Provisional band table on option total points",
            "options": [{"optionId": "o1", "band": "M", "pointsLow": 13, "pointsHigh": 21, "basis": "Synthetic"}],
            "skillProfiles": [{"name": ".NET", "why": "Runtime upgrade", "components": ["web"], "availability": "common", "provenance": "observed"}],
            "roles": [{"role": "Developer", "focus": "Upgrade"}],
        },
        "consumption": {"aiCredits": None, "measuredSessions": 0, "unrecordedSessions": 0, "normalisers": []},
        "nextStep": {"summary": "Answer agency inputs", "planOnAPage": "out/plan-on-a-page.md"},
        "supersedes": [], "limitations": [],
        "artifacts": {"reportJson": "out/assessment-report.json", "reportMarkdown": "out/assessment-report.md", "reportHtml": "out/assessment-report.html"},
    }
