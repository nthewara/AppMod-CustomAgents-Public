"""Grill-state script tests using synthetic trees and states; no workspace code executes."""

from __future__ import annotations

import ast
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from fixtures import COMPONENTS, TIMESTAMP, add_round, decide, node, park, recommend, revise, tree_fixture, tree_node

TESTS = Path(__file__).resolve().parent
SCRIPT = TESTS.parent / "scripts" / "grill_state.py"
TEMPLATE = TESTS.parent / "assets" / "grill-state.template.json"
SKILLS = TESTS.parents[1]
CONTRACT_VALIDATOR = SKILLS / "assessment-artifact-contracts" / "scripts" / "validate.py"
REAL_TREE = SKILLS / "azure-target-design-tree" / "assets" / "design-tree.json"
SPEC = importlib.util.spec_from_file_location("grill_state", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
grill = importlib.util.module_from_spec(SPEC)
sys.dont_write_bytecode = True
SPEC.loader.exec_module(grill)
NOW = datetime(2026, 10, 27, 9, 0, tzinfo=timezone.utc)
FRAMING = ["scope", "drivers", "constraints"]


def new_state() -> dict:
    return grill.build_state(tree_fixture(), "synthetic/design-tree.json", "synthetic-app", COMPONENTS, now=NOW)


def frontier_ids(state: dict, limit: int | None = None) -> list[str]:
    return [item["id"] for item in grill.compute_frontier(state, limit)["frontier"]]


def run_cli(*args: object, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPT), *map(str, args)], capture_output=True, text=True, check=False, cwd=cwd,
    )


def scratch() -> tempfile.TemporaryDirectory[str]:
    # Scratch space stays inside the skill folder and is removed after each test.
    return tempfile.TemporaryDirectory(prefix=".scratch-", dir=TESTS)


class InitTests(unittest.TestCase):
    def test_per_component_templates_expand_in_tree_order(self) -> None:
        self.assertEqual([
            "scope", "drivers", "constraints", "iac", "disposition@web", "disposition@db",
            "component-runtime@web", "component-runtime@db", "landing-zone", "architecture-style",
            "database-target", "compute", "cost-posture", "alternatives",
        ], [item["id"] for item in new_state()["nodes"]])

    def test_dependencies_rewrite_per_component_and_fan_in(self) -> None:
        state = new_state()
        self.assertEqual(["scope", "drivers", "constraints"], node(state, "disposition@web")["dependsOn"])
        self.assertEqual(["disposition@db"], node(state, "component-runtime@db")["dependsOn"])
        self.assertEqual(["disposition@web", "disposition@db", "drivers"], node(state, "architecture-style")["dependsOn"])
        self.assertEqual(
            ["architecture-style", "component-runtime@web", "component-runtime@db", "landing-zone"],
            node(state, "compute")["dependsOn"],
        )

    def test_initialised_state_is_open_and_valid(self) -> None:
        state = new_state()
        self.assertEqual([], grill.check_state(state, tree_fixture()))
        self.assertEqual({"open"}, {item["status"] for item in state["nodes"]})
        self.assertEqual("synthetic/design-tree.json", state["tree"]["path"])
        self.assertEqual("grill-synthetic-app-20261027T090000Z", state["id"])
        self.assertEqual("targetAlternatives", node(state, "disposition@db")["briefField"])

    def test_init_copies_produces_azure_services_to_every_instance(self) -> None:
        state = new_state()
        self.assertTrue(node(state, "compute")["producesAzureServices"])
        self.assertFalse(node(state, "scope")["producesAzureServices"])
        tree = tree_fixture()
        tree["nodes"][4]["producesAzureServices"] = True
        state = grill.build_state(tree, "tree.json", "synthetic-app", COMPONENTS, now=NOW)
        self.assertEqual([True, True], [node(state, f"disposition@{item}")["producesAzureServices"] for item in ("web", "db")])

    def test_per_component_tree_requires_components(self) -> None:
        with self.assertRaises(grill.StateError):
            grill.build_state(tree_fixture(), "tree.json", "synthetic-app", [], now=NOW)

    def test_invalid_trees_are_rejected(self) -> None:
        mutations = {
            "cycle": lambda tree: tree["nodes"][0]["dependsOn"].append("alternatives"),
            "unknown dependency": lambda tree: tree["nodes"][0]["dependsOn"].append("missing"),
            "duplicate": lambda tree: tree["nodes"].append(dict(tree["nodes"][0])),
            "id pattern": lambda tree: tree["nodes"][0].update(id="Bad_Id"),
            "version": lambda tree: tree.update(schemaVersion="0.9"),
        }
        for label, mutate in mutations.items():
            with self.subTest(label):
                tree = tree_fixture()
                mutate(tree)
                self.assertTrue(grill.tree_errors(tree))
        tree = tree_fixture()
        tree["nodes"][0]["dependsOn"].append("alternatives")
        self.assertTrue(any("cycle" in error for error in grill.tree_errors(tree)))

    def test_component_arguments_are_validated(self) -> None:
        self.assertEqual(("web", "Web front end"), grill.parse_component("web=Web front end"))
        for value in ["web", "bad id=Name", "web=", "../x=Name"]:
            with self.subTest(value), self.assertRaises(grill.StateError):
                grill.parse_component(value)

    def test_cli_init_writes_state_and_refuses_overwrite(self) -> None:
        with scratch() as directory:
            tree_path = Path(directory) / "tree.json"
            out = Path(directory) / "run" / "grill-state.json"
            tree_path.write_text(json.dumps(tree_fixture()), encoding="utf-8")
            arguments = ["init", "--tree", tree_path, "--app", "synthetic-app",
                         "--component", "web=Web front end", "--component", "db=Database", "--out", out]
            result = run_cli(*arguments)
            self.assertEqual(0, result.returncode, result.stderr)
            written = out.read_text(encoding="utf-8")
            self.assertEqual(str(tree_path), json.loads(written)["tree"]["path"])
            self.assertEqual(0, run_cli("check", out).returncode)
            result = run_cli(*arguments)
            self.assertEqual(1, result.returncode)
            self.assertIn("Refusing to overwrite", result.stderr)
            self.assertEqual(written, out.read_text(encoding="utf-8"))


class FrontierTests(unittest.TestCase):
    def setUp(self) -> None:
        self.state = new_state()

    def test_initial_frontier_is_every_ready_node(self) -> None:
        result = grill.compute_frontier(self.state)
        self.assertEqual(FRAMING, [item["id"] for item in result["frontier"]])
        self.assertFalse(result["done"])

    def test_orders_by_layer_then_state_order(self) -> None:
        decide(self.state, FRAMING)
        self.assertEqual(["disposition@web", "disposition@db", "landing-zone", "iac"], frontier_ids(self.state))

    def test_pending_fact_blocks_only_its_dependants(self) -> None:
        decide(self.state, FRAMING)
        self.state["facts"].append({"id": "FACT-001", "statement": "Synthetic lookup", "evidence": [],
                                    "status": "pending", "source": "subagent"})
        node(self.state, "disposition@web")["needsFacts"] = ["FACT-001"]
        result = grill.compute_frontier(self.state)
        self.assertEqual(["disposition@db", "landing-zone", "iac"], [item["id"] for item in result["frontier"]])
        self.assertEqual([{"id": "disposition@web", "facts": ["FACT-001"]}], result["waitingOnFacts"])
        self.state["facts"][0].update(status="found", evidence=["source/synthetic.txt:1"])
        self.assertIn("disposition@web", frontier_ids(self.state))

    def test_deferred_prerequisite_blocks_dependants_transitively(self) -> None:
        decide(self.state, ["scope", "drivers"])
        park(self.state, "constraints")
        result = grill.compute_frontier(self.state)
        self.assertEqual([], result["frontier"])
        blocked = {item["id"]: item["deferred"] for item in result["blockedByDeferral"]}
        self.assertEqual(["constraints"], blocked["disposition@web"])
        self.assertEqual(["constraints"], blocked["architecture-style"])
        self.assertFalse(result["done"])

    def test_closing_layer_proceeds_past_a_deferred_prerequisite(self) -> None:
        decide(self.state, FRAMING + ["disposition@web", "disposition@db", "component-runtime@web",
                                      "component-runtime@db", "landing-zone", "architecture-style", "database-target"])
        park(self.state, "compute")
        result = grill.compute_frontier(self.state)
        self.assertEqual(["iac", "alternatives"], [item["id"] for item in result["frontier"]])
        self.assertEqual([{"id": "cost-posture", "deferred": ["compute"]}], result["blockedByDeferral"])

    def test_closing_layer_is_blocked_through_an_unanswered_prerequisite(self) -> None:
        decide(self.state, FRAMING + ["disposition@web", "disposition@db", "component-runtime@web",
                                      "component-runtime@db", "architecture-style"])
        park(self.state, "landing-zone")
        result = grill.compute_frontier(self.state)
        blocked = {item["id"]: item["deferred"] for item in result["blockedByDeferral"]}
        self.assertEqual(["landing-zone"], blocked["compute"])
        self.assertEqual(["landing-zone"], blocked["alternatives"])
        self.assertNotIn("alternatives", frontier_ids(self.state))

    def test_not_applicable_prerequisite_counts_as_resolved(self) -> None:
        decide(self.state, ["scope", "drivers"])
        park(self.state, "constraints", "not-applicable")
        self.assertIn("disposition@web", frontier_ids(self.state))

    def test_max_and_preference_cap_the_round(self) -> None:
        result = grill.compute_frontier(self.state, 2)
        self.assertEqual(["scope", "drivers"], [item["id"] for item in result["frontier"]])
        self.assertEqual(3, result["frontierTotal"])
        self.state["preferences"]["maxQuestionsPerRound"] = 1
        self.assertEqual(["scope"], frontier_ids(self.state))

    def test_done_when_nothing_open_or_asked(self) -> None:
        decide(self.state, [item["id"] for item in self.state["nodes"]])
        result = grill.compute_frontier(self.state)
        self.assertTrue(result["done"])
        self.assertEqual([], result["frontier"])


class CheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self.state = new_state()
        decide(self.state, ["scope"])

    def assert_error(self, fragment: str, tree: dict | None = None) -> None:
        errors = grill.check_state(self.state, tree)
        self.assertTrue(any(fragment in error for error in errors), errors)

    def test_valid_state_passes(self) -> None:
        self.assertEqual([], grill.check_state(self.state, tree_fixture()))

    def test_unknown_dependency(self) -> None:
        node(self.state, "compute")["dependsOn"].append("missing")
        self.assert_error("unknown dependency missing")

    def test_cycle(self) -> None:
        node(self.state, "scope")["dependsOn"].append("alternatives")
        self.assert_error("dependency cycle")

    def test_status_specific_fields(self) -> None:
        cases = {
            "settled without provenance": ("scope", lambda item: item["decision"].update(provenance=""), "provenance"),
            "assumed without owner": ("drivers", lambda item: item.update(status="assumed", decision=dict(
                node(self.state, "scope")["decision"]), reason="Synthetic"), "require a non-empty owner"),
            "not-applicable without reason": ("iac", lambda item: item.update(status="not-applicable"), "require a non-empty reason"),
            "deferred without owner": ("iac", lambda item: item.update(status="deferred", reason="Synthetic"),
                                       "require a non-empty owner"),
        }
        for label, (node_id, mutate, fragment) in cases.items():
            with self.subTest(label):
                self.setUp()
                mutate(node(self.state, node_id))
                self.assert_error(fragment)

    def test_azure_services_only_on_settled_or_assumed(self) -> None:
        node(self.state, "compute")["azureServices"] = ["Synthetic service"]
        self.assert_error("azureServices are only allowed")

    def test_open_node_cannot_keep_a_decision(self) -> None:
        node(self.state, "drivers")["decision"] = dict(node(self.state, "scope")["decision"])
        self.assert_error("move prior decisions to history")

    def test_asked_nodes_belong_to_the_latest_unanswered_round(self) -> None:
        node(self.state, "drivers")["status"] = "asked"
        recommend(node(self.state, "drivers"))
        self.assert_error("latest round")
        add_round(self.state, ["drivers"], answered=False)
        self.assertEqual([], grill.check_state(self.state))

    def test_unknown_fact_and_challenge_references(self) -> None:
        node(self.state, "drivers")["needsFacts"] = ["FACT-009"]
        self.state["challenges"].append({"id": "CH-001", "nodeIds": ["missing"], "issue": "Synthetic",
                                         "status": "open", "resolution": None})
        self.assert_error("unknown fact FACT-009")
        self.assert_error("challenge CH-001: unknown node missing")

    def test_confirmed_preconditions(self) -> None:
        def resolve_all() -> None:
            open_ids = [item["id"] for item in self.state["nodes"] if item["status"] == "open"]
            decide(self.state, open_ids)
            self.state.update(status="confirmed",
                              confirmation={"provenance": "Synthetic: I confirm", "confirmedAt": TIMESTAMP})

        resolve_all()
        self.assertEqual([], grill.check_state(self.state))
        cases = {
            "open node": (lambda: node(self.state, "iac").update(status="open", decision=None), "no open/asked nodes"),
            "open challenge": (lambda: self.state["challenges"].append({
                "id": "CH-001", "nodeIds": ["compute"], "issue": "Synthetic", "status": "open", "resolution": None,
            }), "no open challenges"),
            "pending fact": (lambda: self.state["facts"].append({
                "id": "FACT-001", "statement": "Synthetic", "evidence": [], "status": "pending", "source": None,
            }), "no pending facts"),
            "missing confirmation": (lambda: self.state.update(confirmation=None), "requires a confirmation"),
        }
        for label, (mutate, fragment) in cases.items():
            with self.subTest(label):
                self.setUp()
                resolve_all()
                mutate()
                self.assert_error(fragment)

    def test_every_component_needs_every_per_component_template(self) -> None:
        self.state["components"].append({"id": "batch", "name": "Batch worker", "evidence": []})
        self.assert_error("disposition is not instantiated for component batch", tree_fixture())
        self.assertEqual([], grill.check_state(self.state))

    def test_state_nodes_must_come_from_the_tree(self) -> None:
        template = tree_node("mystery", "data", [])
        self.state["nodes"] += [grill.new_node(template, "mystery", []), grill.new_node(template, "mystery@web", [])]
        self.assert_error("node mystery: mystery is not a node of design tree synthetic-tree", tree_fixture())
        self.assert_error("node mystery@web: mystery is not a node of design tree synthetic-tree", tree_fixture())
        self.assertEqual([], grill.check_state(self.state))

    def test_shared_tree_nodes_are_pruned_not_removed(self) -> None:
        self.state["nodes"].remove(node(self.state, "iac"))
        warnings: list[str] = []
        self.assertEqual([], grill.check_state(self.state, tree_fixture(), warnings))
        self.assertIn("Tree nodes absent from state (prune with not-applicable rather than removing): iac", warnings)
        decide(self.state, [item["id"] for item in self.state["nodes"] if item["status"] == "open"])
        self.state["status"] = "awaiting-confirmation"
        self.assert_error("status awaiting-confirmation: tree nodes absent from state (prune with not-applicable "
                          "rather than removing): iac", tree_fixture())

    def test_prerequisites_must_be_resolved_before_asking_or_deciding(self) -> None:
        decide(self.state, ["compute"])
        self.assert_error("node compute: settled but prerequisite architecture-style is open")
        self.setUp()
        item = node(self.state, "landing-zone")
        item["status"] = "asked"
        recommend(item)
        add_round(self.state, ["landing-zone"], answered=False)
        self.assert_error("node landing-zone: asked but prerequisite constraints is open")

    def test_dependants_must_be_reopened_with_their_prerequisite(self) -> None:
        decide(self.state, ["drivers", "constraints"])
        decide(self.state, ["disposition@web", "disposition@db"])
        self.assertEqual([], grill.check_state(self.state))
        scope = node(self.state, "scope")
        scope["history"].append(dict(scope["decision"], supersededAt=TIMESTAMP, supersededReason="Synthetic"))
        scope.update(status="open", decision=None)
        self.assert_error("node disposition@web: settled but prerequisite scope is open")

    def test_only_the_closing_layer_may_be_decided_past_a_deferral(self) -> None:
        decide(self.state, ["drivers", "constraints", "disposition@web", "disposition@db", "database-target"])
        park(self.state, "compute")
        decide(self.state, ["alternatives"])
        self.assertEqual([], grill.check_state(self.state))
        decide(self.state, ["cost-posture"])
        self.assert_error("node cost-posture: settled but prerequisite compute is deferred")

    def test_warns_when_a_prerequisite_was_revised_after_its_dependant(self) -> None:
        decide(self.state, ["drivers", "constraints"])
        decide(self.state, ["disposition@web", "disposition@db"])
        revise(self.state, "scope", "2026-10-27T08:30:00-01:00")  # 09:30Z: later, though it sorts earlier as text
        warnings: list[str] = []
        self.assertEqual([], grill.check_state(self.state, warnings=warnings))
        self.assertIn("scope was revised after disposition@web was decided; confirm disposition@web was reviewed "
                      "(run dependants)", warnings)
        decide(self.state, ["disposition@web", "disposition@db"], decided_at="2026-10-27T10:00:00Z")
        warnings.clear()
        self.assertEqual([], grill.check_state(self.state, warnings=warnings))
        self.assertEqual([], warnings)

    def test_azure_services_only_on_nodes_that_produce_them(self) -> None:
        scope = node(self.state, "scope")
        scope["azureServices"] = ["Synthetic service"]
        fragment = "node scope: azureServices recorded but the node does not produce Azure services"
        self.assert_error(fragment)
        del scope["producesAzureServices"]
        self.assertEqual([], grill.check_state(self.state))
        scope["producesAzureServices"] = True
        self.assert_error(fragment, tree_fixture())
        tree = tree_fixture()
        tree["nodes"][0]["producesAzureServices"] = True
        scope["producesAzureServices"] = False
        self.assertEqual([], grill.check_state(self.state, tree))

    def test_asked_and_decided_nodes_carry_a_recommendation(self) -> None:
        node(self.state, "scope")["recommendation"] = None
        self.assert_error("node scope: settled nodes require a recommendation")
        node(self.state, "drivers")["status"] = "asked"
        add_round(self.state, ["drivers"], answered=False)
        self.assert_error("node drivers: asked nodes require a recommendation")

    def test_decisions_belong_to_an_answered_round_that_asked_them(self) -> None:
        self.state["rounds"][0]["answeredAt"] = None
        self.assert_error("node scope: decision.round 1 has no answeredAt")
        self.setUp()
        decide(self.state, ["drivers"])
        node(self.state, "drivers")["decision"]["round"] = 1
        self.assert_error("node drivers: decision.round 1 did not ask this node")

    def test_challenge_only_round_can_revise_a_decision(self) -> None:
        self.state["challenges"].append({
            "id": "CH-001", "nodeIds": ["scope"], "issue": "Synthetic contradiction", "status": "resolved",
            "resolution": "Synthetic: user narrowed the scope", "raisedRound": 1, "resolvedRound": 2,
        })
        number = add_round(self.state, [], challenge_ids=["CH-001"])
        scope = node(self.state, "scope")
        scope["history"].append(dict(scope["decision"], supersededAt=TIMESTAMP, supersededReason="CH-001"))
        scope["decision"] = dict(scope["decision"], round=number)
        self.assertEqual([], grill.check_state(self.state, tree_fixture()))

    def test_round_and_challenge_references(self) -> None:
        challenge = {"id": "CH-001", "nodeIds": ["scope"], "issue": "Synthetic", "status": "open", "resolution": None}
        cases = {
            "empty round": (lambda: add_round(self.state, [], challenge_ids=[]), "round 2: needs a non-empty nodeIds"),
            "unknown challenge": (lambda: add_round(self.state, [], challenge_ids=["CH-009"]),
                                  "round 2: unknown challenge CH-009"),
            "unknown raised round": (lambda: self.state["challenges"].append(dict(challenge, raisedRound=9)),
                                     "CH-001: raisedRound must reference a recorded round"),
            "non-integer resolved round": (lambda: self.state["challenges"].append(dict(challenge, resolvedRound="1")),
                                           "CH-001: resolvedRound must reference a recorded round"),
        }
        for label, (mutate, fragment) in cases.items():
            with self.subTest(label):
                self.setUp()
                mutate()
                self.assert_error(fragment)

    def test_tree_lookup_uses_cwd_and_skills_root_never_state_ancestors(self) -> None:
        self.state["components"].append({"id": "batch", "name": "Batch worker", "evidence": []})
        with scratch() as directory:
            root = Path(directory)
            (root / "synthetic-design-tree.json").write_text(json.dumps(tree_fixture()), encoding="utf-8")
            run = root / "run"
            run.mkdir()

            def check(recorded: str, cwd: Path) -> subprocess.CompletedProcess[str]:
                self.state["tree"]["path"] = recorded
                (run / "state.json").write_text(json.dumps(self.state), encoding="utf-8")
                return run_cli("check", run / "state.json", cwd=cwd)

            tail = f"{root.relative_to(SKILLS).as_posix()}/synthetic-design-tree.json"
            cases = {
                "state ancestors are not probed": ("synthetic-design-tree.json", run, 0, "Design tree not found"),
                "cwd-relative": ("synthetic-design-tree.json", root, 1, "not instantiated for component batch"),
                "skills-root tail": (f"elsewhere/.github/skills/{tail}", run, 1, "not instantiated for component batch"),
                "no escape from skills root": (f".github/skills/../skills/{tail}", run, 0, "Design tree not found"),
            }
            for label, (recorded, cwd, code, fragment) in cases.items():
                with self.subTest(label):
                    result = check(recorded, cwd)
                    self.assertEqual(code, result.returncode, result.stderr)
                    self.assertIn(fragment, result.stderr)

    def test_template_asset_passes(self) -> None:
        self.assertEqual([], grill.check_state(grill.read_json(TEMPLATE)))
        result = run_cli("check", TEMPLATE, cwd=TESTS)
        self.assertEqual(0, result.returncode, result.stderr)
        if REAL_TREE.is_file():
            self.assertNotIn("Design tree not found", result.stderr)

    def test_cli_exit_codes(self) -> None:
        with scratch() as directory:
            malformed = Path(directory) / "malformed.json"
            malformed.write_text("{not json", encoding="utf-8")
            self.assertEqual(2, run_cli("check", malformed).returncode)
            invalid = Path(directory) / "invalid.json"
            node(self.state, "compute")["dependsOn"].append("missing")
            invalid.write_text(json.dumps(self.state), encoding="utf-8")
            result = run_cli("check", invalid)
            self.assertEqual(1, result.returncode)
            self.assertIn("unknown dependency", result.stderr)


class QueryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.state = new_state()

    def test_dependants_are_transitive_in_layer_order(self) -> None:
        self.assertEqual([
            "disposition@web", "disposition@db", "landing-zone", "component-runtime@web", "component-runtime@db",
            "architecture-style", "database-target", "compute", "iac", "cost-posture", "alternatives",
        ], grill.transitive_dependants(self.state, "constraints"))
        self.assertEqual(["cost-posture", "alternatives"], grill.transitive_dependants(self.state, "compute"))

    def test_dependants_of_unknown_node(self) -> None:
        with self.assertRaises(grill.StateError):
            grill.transitive_dependants(self.state, "missing")
        with scratch() as directory:
            path = Path(directory) / "state.json"
            path.write_text(json.dumps(self.state), encoding="utf-8")
            self.assertEqual(1, run_cli("dependants", path, "missing").returncode)

    def test_services_aggregate_settled_and_assumed_nodes(self) -> None:
        decide(self.state, ["compute"], services=["Synthetic Hosting", "Synthetic Edge"])
        decide(self.state, ["landing-zone"], status="assumed", services=["Synthetic Edge"])
        decide(self.state, ["database-target"], services=["Synthetic Database"])
        node(self.state, "iac")["azureServices"] = ["Ignored because open"]
        self.assertEqual({
            "Synthetic Database": ["database-target"],
            "Synthetic Edge": ["compute", "landing-zone"],
            "Synthetic Hosting": ["compute"],
        }, grill.aggregate_services(self.state))

    def test_services_skip_nodes_that_do_not_produce_them(self) -> None:
        decide(self.state, ["scope"], services=["Synthetic Misplaced"])
        decide(self.state, ["compute"], services=["Synthetic Hosting"])
        skipped: list[str] = []
        self.assertEqual({"Synthetic Hosting": ["compute"]}, grill.aggregate_services(self.state, skipped))
        self.assertEqual(["scope"], skipped)
        with scratch() as directory:
            path = Path(directory) / "state.json"
            path.write_text(json.dumps(self.state), encoding="utf-8")
            result = run_cli("services", path)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertNotIn("Synthetic Misplaced", result.stdout)
            self.assertIn("do not produce Azure services: scope", result.stderr)
        del node(self.state, "scope")["producesAzureServices"]
        self.assertIn("Synthetic Misplaced", grill.aggregate_services(self.state))


class DigestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.brief = {
            "schemaVersion": "1.2", "packageType": "assessment-brief", "id": "synthetic-brief", "status": "draft",
            "applicationId": "synthetic-app", "targetAlternatives": [{"id": "t1", "name": "Synthétique — cible"}],
            "constraints": ["Synthetic constraint"], "confirmation": None,
        }

    def expected(self, brief: dict) -> str:
        payload = {key: value for key, value in brief.items() if key not in {"status", "confirmation"}}
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def test_digest_matches_contract_algorithm(self) -> None:
        digest = grill.brief_digest(self.brief)
        self.assertEqual(self.expected(self.brief), digest)
        confirmed = dict(self.brief, status="confirmed",
                         confirmation={"provenance": "Synthetic", "confirmedAt": TIMESTAMP, "contentSha256": digest})
        self.assertEqual(digest, grill.brief_digest(confirmed))
        self.assertNotEqual(digest, grill.brief_digest(dict(self.brief, constraints=["Changed"])))

    def test_digest_source_matches_contract_validator(self) -> None:
        if not CONTRACT_VALIDATOR.is_file():
            self.skipTest("contracts validator not present")

        def body(path: Path) -> str:
            source = path.read_text(encoding="utf-8")
            function = next(item for item in ast.parse(source).body
                            if isinstance(item, ast.FunctionDef) and item.name == "brief_digest")
            return ast.dump(function)

        self.assertEqual(body(CONTRACT_VALIDATOR), body(SCRIPT))

    def test_cli_digest(self) -> None:
        with scratch() as directory:
            path = Path(directory) / "assessment-brief.json"
            path.write_text(json.dumps(self.brief, ensure_ascii=False), encoding="utf-8")
            result = run_cli("digest", path)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(self.expected(self.brief), result.stdout.strip())
            path.write_text(json.dumps(dict(self.brief, packageType="other")), encoding="utf-8")
            self.assertEqual(2, run_cli("digest", path).returncode)


if __name__ == "__main__":
    unittest.main()
