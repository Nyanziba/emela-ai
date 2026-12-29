"""Selection uses public examples before any model response or held-out grading."""

import copy
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import catalog
import evaluate
import grade
import progress
import proofdocs
import split_plan


class ExamplePlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.types = catalog.read_json(catalog.ROOT / "bench/updates/v0.29.3-typed.json")["header"][
            "types"
        ]
        cls.tasks = grade.load("updates")
        cls.by_id = {t["id"]: t for t in cls.tasks}
        cls.unique = cls.by_id["cut_reverse_args"]
        cls.tie = cls.by_id["cut_points"]
        cls.outside = cls.by_id["pack"]
        cls.manifest = "b" * 64
        cls.choices = {
            "cut_reverse_args": {
                "choices": ["Data.split_at_cuts(size, marks)"],
                "candidate": "Data.split_at_cuts(size, marks)",
                "tested": 3,
            },
            "cut_points": {
                "choices": ["Data.split_at_cuts(n, points)", "Data.chunk_ranges(n, List.length(points))"],
                "candidate": None,
                "tested": 3,
            },
        }

    def run_pair(self, unique_outcome="pass", choices=None):
        tasks = [self.tie, self.unique, self.outside]
        replies = []

        def chat(_args, dialog, task, types):
            self.assertEqual(types, evaluate.relevant_types(tasks, {"types": self.types}))
            replies.append((task["id"], dialog))
            return {"raw": '{"expr":"x"}', "stop": "stop", "input": 40, "output": 10}

        def score(task, expr, _emela):
            if expr == self.choices["cut_reverse_args"]["candidate"]:
                return {"outcome": unique_outcome, "feedback": "do not retry"}
            return {"outcome": "pass"}

        with (
            TemporaryDirectory() as tmp,
            patch.object(evaluate, "materials", return_value=("emela unit", {"types": self.types})),
            patch.object(split_plan, "verified", return_value=self.manifest),
            patch.object(split_plan, "decisions", return_value=copy.deepcopy(choices or self.choices)),
            patch.object(grade, "references", return_value=12),
            patch.object(grade, "grade", side_effect=score),
            patch.object(evaluate, "local_model", return_value={"name": "local"}),
            patch.object(evaluate, "chat", side_effect=chat),
        ):
            args = SimpleNamespace(
                model="local",
                port=12485,
                modes=["plan", "example-plan"],
                attempts=2,
                seed=42,
                typed=True,
                structured=True,
                guided=True,
                concise=True,
                stop=None,
                suite="updates",
                resume=False,
                output=Path(tmp) / "answers.json",
            )
            report = evaluate.run(args, "emela", tasks)
            self.assertEqual(catalog.read_json(args.output), report)
            args.resume = True
            self.assertEqual(evaluate.run(args, "emela", tasks), report)
        return report, replies, tasks

    def test_direct_route_never_contacts_chat_or_retries_using_a_hidden_answer(self):
        for outcome in ("pass", "hidden", "example"):
            with self.subTest(outcome=outcome):
                report, replies, _ = self.run_pair(outcome)
                self.assertEqual(len(replies), 5)
                scores = evaluate.metrics(report)
                self.assertEqual(scores["plan"]["calls"], 3)
                self.assertEqual(scores["example-plan"]["calls"], 2)
                self.assertEqual(scores["example-plan"]["total"], 100)
                self.assertEqual(scores["example-plan"]["passed"], 2 + (outcome == "pass"))
                for task in (self.tie, self.outside):
                    first, second = [d for name, d in replies if name == task["id"]]
                    self.assertEqual(first, second)

    def test_zero_matches_uses_the_unmodified_fallback(self):
        choices = copy.deepcopy(self.choices)
        choices["cut_reverse_args"].update(choices=[], candidate=None)
        report, replies, _ = self.run_pair(choices=choices)
        self.assertEqual(replies[2], replies[3])
        self.assertEqual(evaluate.metrics(report)["example-plan"]["calls"], 3)

    def test_saved_decisions_and_direct_tokens_are_checked(self):
        report, _, tasks = self.run_pair()
        missing = copy.deepcopy(report)
        generated = next(a for r in missing["runs"] for a in r["attempts"] if a["stop"] != "direct")
        del generated["stop"]
        with self.assertRaisesRegex(ValueError, "Invalid token counts"):
            evaluate.validate(missing, tasks)
        changed = copy.deepcopy(report)
        changed["runs"][0]["attempts"][0]["prompt_hash"] = "other"
        with self.assertRaisesRegex(ValueError, "prompts differ"):
            evaluate.validate(changed, tasks)
        for key, value in [("choices", []), ("choices", ["wrong"]), ("tested", 2), ("candidate", None)]:
            changed = copy.deepcopy(report)
            changed["header"]["selection"]["decisions"]["cut_reverse_args"][key] = value
            with self.assertRaisesRegex(ValueError, "example decision"):
                evaluate.validate(changed, tasks)
        for key, value in [("raw", "other"), ("input", 1), ("output", False), ("stop", "stop")]:
            changed = copy.deepcopy(report)
            entry = next(a for r in changed["runs"] for a in r["attempts"] if a["stop"] == "direct")
            entry[key] = value
            with self.assertRaisesRegex(ValueError, "Automatic candidate"):
                evaluate.validate(changed, tasks)
        with (
            patch.object(catalog, "output", return_value="emela unit"),
            patch.object(split_plan, "verified", return_value=self.manifest),
            patch.object(split_plan, "decisions", return_value={}),
            patch.object(grade, "grade") as grade_answer,
            self.assertRaisesRegex(ValueError, "Different public example"),
        ):
            evaluate.replay(report, tasks, "emela")
        grade_answer.assert_not_called()

    def test_gate_precedes_model_access(self):
        with (
            patch.object(evaluate, "materials", return_value=("emela unit", {})),
            patch.object(split_plan, "verified", side_effect=ValueError("missing proof")),
            patch.object(evaluate, "request") as request,
            self.assertRaisesRegex(ValueError, "missing proof"),
        ):
            evaluate.run(SimpleNamespace(modes=["example-plan"]), "emela", [self.unique])
        request.assert_not_called()

    def test_stale_or_unverified_inputs_fail_closed(self):
        with (
            patch.object(split_plan.certificate, "checked_manifest", return_value=self.manifest),
            patch.object(split_plan.proofdocs, "verified", return_value=({"theorems": {}}, ["old"])),
        ):
            for version in ("old", "new"):
                with self.assertRaisesRegex(ValueError, "Unverified"):
                    split_plan.verified(version)

    def test_full_run_requires_real_test_counts_for_each_target(self):
        project = catalog.Pome.open(catalog.ROOT / "examples")
        fault = {
            "target": "js",
            "input": "read_row 1 2 0 2",
            "before": "Grid.row_range(rows, cols, row)",
            "after": "Grid.row_range(cols, rows, row)",
            "expected": "[0,1]",
            "actual": "[0]",
        }
        counts = {"js": 9, "native": 9, "wasm": 9}
        valid = {
            "targets": list(counts),
            "tests": counts,
            "fresh": True,
            "counterexamples": {"read_row": [fault]},
        }
        state = {"fingerprint": "fixed", "cases": {"read_row": 1}, "runs": {"ok": valid}}
        with (
            patch.object(catalog, "read_json", return_value=state),
            patch.object(proofdocs.evidence, "bound", return_value=True),
            patch.object(proofdocs.evidence, "snapshot", return_value="fixed"),
            patch.object(proofdocs.evidence, "contract", return_value={"cases": {"read_row": 1}}),
        ):
            for change in (
                {"tests": {"js": 9, "native": 9}},
                {"tests": dict(counts, wasm=0)},
                {"tests": dict(counts, native=True)},
                {"tests": dict(counts, extra=9)},
                {"targets": [*counts, "js"]},
                {"fresh": 1},
                {"counterexamples": {"read_row": []}},
                {"counterexamples": {"read_row": [dict(fault, actual=fault["expected"])]}},
            ):
                with self.subTest(change=change):
                    state["runs"]["partial"] = {**valid, **change}
                    self.assertEqual(proofdocs.verified(project)[1], ["ok"])
            state["cases"] = {}
            with self.assertRaisesRegex(ValueError, "coverage"):
                proofdocs.verified(project)

    def test_each_injected_fault_needs_its_own_counterexample(self):
        data = catalog.Pome.open(catalog.ROOT / "data")
        cases = proofdocs.evidence.contract(data)["cases"]
        faults = {name: [] for name in cases}
        for name, before, after in proofdocs.verify.FAULTS["data"]:
            faults[name].append(
                {
                    "target": "js",
                    "input": "example",
                    "before": before,
                    "after": after,
                    "expected": "a",
                    "actual": "b",
                }
            )
        self.assertTrue(proofdocs.recorded_faults(data, faults, cases))
        group = next(rows for rows in faults.values() if len(rows) > 1)
        group.pop()
        self.assertFalse(proofdocs.recorded_faults(data, faults, cases))
        group.append(group[0])
        self.assertFalse(proofdocs.recorded_faults(data, faults, cases))

    def test_only_the_first_example_is_given_to_the_selector(self):
        task = copy.deepcopy(self.unique)
        task["reference"] = "secret"
        task["cases"][1:] = [["secret", "secret"]]
        self.assertEqual(split_plan.public_example(task), split_plan.public_example(self.unique))
        self.assertIsNone(split_plan.public_example(self.outside))

    def test_measured_routes_stay_separate_from_projections(self):
        report, _, _ = self.run_pair("hidden")
        log = {
            "metrics": evaluate.metrics(report),
            "file": "bench/updates/example.json",
            "generated_with": "emela unit",
            "constraint": "typed",
            "model": {"name": "local"},
        }
        plan = {
            "eligible": ["cut_points", "cut_reverse_args"],
            "ambiguous": {"cut_points": ["a", "b"]},
            "no_match": [],
            "passed": [],
            "failed": ["cut_reverse_args"],
        }
        with patch.object(catalog, "read_json", return_value=report):
            measured = "\n".join(progress.choices([log]))
            projected = "\n".join(progress.projections({"id": (log, plan)}))
        self.assertIn("合格 → 不合格 | 1 → 0 | 50 → 0", measured)
        self.assertIn("保留 | 合格 → 合格 | 1 → 1 | 50 → 50", measured)
        self.assertNotIn("example-plan", projected)

    def test_interactive_tie_breaker_only_returns_tested_choices(self):
        args = SimpleNamespace(
            example=[split_plan.public_example(self.tie)],
            ask_local="return the cut ranges",
            port=12485,
            model="local",
        )
        rows = [{"kind": "fn", "name": k, "signature": v} for k, v in self.types.items()]
        with (
            patch.object(catalog, "catalog", return_value=("emela unit", rows, {})),
            patch.object(evaluate, "local_model") as model,
            patch.object(evaluate, "chat") as chat,
        ):
            for choices in ([], ["single"]):
                result = {"choices": choices}
                split_plan.ask_local("emela", args, result)
                self.assertEqual(result["calls"], 0)
            model.assert_not_called()
            chat.assert_not_called()
            for expr in ("Data.split_at_cuts(n, points)", "Data.chunk_ranges(List.length(points), n)"):
                result = copy.deepcopy(self.choices["cut_points"])
                chat.return_value = {"raw": json.dumps({"expr": expr}), "input": 10, "output": 3}
                split_plan.ask_local("emela", args, result)
                self.assertEqual(result["candidate"], expr if expr in result["choices"] else None)
                self.assertEqual(result["calls"], 1)
            self.assertEqual(chat.call_count, 2)
