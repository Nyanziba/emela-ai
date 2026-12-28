import copy
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import catalog
import evaluate
import grade


class ExpressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = grade.load()
        cls.by_id = {t["id"]: t for t in cls.tasks}
        cls.emela = catalog.compiler()

    def test_vocabulary_is_independent_of_expected_values(self):
        for t in self.tasks:
            schema = evaluate.guided_schema(t)
            pattern = schema["properties"]["expr"]["pattern"]
            self.assertTrue(re.fullmatch(pattern, t["reference"]), t["id"])
            fake = {**t, "reference": "secret", "cases": []}
            self.assertEqual(evaluate.guided_schema(fake), schema)

    def test_reference_vocabulary(self):
        self.assertEqual(30, len(self.tasks))
        self.assertEqual(105, sum(len(t["cases"]) for t in self.tasks))
        for t in self.tasks:
            self.assertEqual(grade.expression(t, t["reference"]), t["reference"])

    def test_only_expression_extracted(self):
        task = self.by_id["pack"]
        expr = "Data.chunks(items, width)"
        for raw in [
            expr,
            "```python\n" + expr + "\n```",
            "fn answer(items: List[Int], width: Int) -> List[List[Int]] {\n" + expr + "\n}",
        ]:
            self.assertEqual(grade.expression(task, raw), expr)
        self.assertEqual(evaluate.extract_answer('{"expr":"answer"}', True), "answer")
        self.assertEqual(evaluate.extract_answer('{"expr":42}', True), "")
        self.assertEqual(evaluate.extract_answer('{"expr":"x","other":"y"}', True), "")
        self.assertEqual(evaluate.extract_answer("broken", True), "")

    def test_reject_nonexpressions_and_unknown_calls(self):
        bad = [
            'panic("stop")',
            "answer(items, width)",
            "Data.chunks(items, width)\\nfn main() {}",
            "Data.chunks(items, width) # comment",
            "SystemConsole.print_line(items)",
            "items.__class__",
            "items[0]",
            "true",
            "Data.chunks(items, 100000000)",
            "Data.chunks(items, width)\\nData.unique(items)",
            "Grid.size(width, width)",
            "List.length(" * 6 + "items" + ")" * 6,
            "```python\nitems\n```\nextra",
            "fn answer(x: Int) { items }",
            "items or width",
            "Data.chunks(items, **width)",
        ]
        with patch.object(grade, "execute", side_effect=AssertionError("not safe to execute")):
            for raw in bad:
                with self.subTest(raw=raw):
                    self.assertEqual(
                        grade.grade(self.tasks[0], raw, self.emela)["outcome"], "format"
                    )

    def test_type_and_value_failures(self):
        for code, expected in [
            ("Data.chunks(items, width)", "pass"),
            ("Data.windows(items, width)", "example"),
            ("Data.chunks(width, items)", "compile"),
            ("Data.chunks(items)", "compile"),
        ]:
            self.assertEqual(grade.grade(self.tasks[0], code, self.emela)["outcome"], expected)

    def test_runtime_error_is_a_failed_example(self):
        bad = grade.grade(self.by_id["pixel"], "Grid.offset(width, height, y, x)", self.emela)
        self.assertEqual(bad["outcome"], "example")
        self.assertIn("InvalidCell", bad["feedback"])
        generic = grade.grade(self.by_id["dynamic_text"], "JsonLines.encode(values)", self.emela)
        self.assertEqual(generic["outcome"], "compile")

    def test_public_success_does_not_reveal_hidden_result(self):
        result = grade.grade(self.by_id["transpose_twice"], "i", self.emela)
        self.assertEqual(result, {"outcome": "hidden", "code": "i"})

    def test_context_never_reads_reference_or_private_tests(self):
        task = self.by_id["ints"]
        changed = copy.deepcopy(task)
        changed["reference"] = "should never be included"
        changed["cases"][1:] = [["SECRET", "FAIL"]]
        _, material = evaluate.materials(self.emela, catalog.select())
        for mode in evaluate.MODES:
            self.assertEqual(
                evaluate.messages(task, mode, material), evaluate.messages(changed, mode, material)
            )

    def test_all_conditions_get_the_same_instruction_and_example(self):
        task = self.by_id["pixel"]
        _, material = evaluate.materials(self.emela, catalog.select())
        for mode in evaluate.MODES:
            dialog = evaluate.messages(task, mode, material)
            self.assertEqual(dialog[0]["content"], evaluate.SYSTEM)
            self.assertIn("answer(5, 2, 3, 1) == 8", dialog[1]["content"])
            self.assertNotIn("answer(1, 4, 0, 3)", dialog[1]["content"])
        for name in grade.pool(task):
            self.assertIn(name, material["hint"])
            self.assertIn(name, material["brief"])

    def test_concise_hides_reference_and_private_cases(self):
        task = self.by_id["pixel"]
        _, material = evaluate.materials(self.emela, catalog.select())
        for mode in ("hint", "brief"):
            dialog = evaluate.messages(task, mode, material, True, True)
            self.assertEqual(dialog[0]["content"], evaluate.SHORT_SYSTEM)
            self.assertIn("answer(5, 2, 3, 1) == 8", dialog[1]["content"])
            self.assertNotIn("answer(1, 4, 0, 3)", dialog[1]["content"])
            self.assertNotIn(task["reference"], dialog[1]["content"])
            verbose = evaluate.messages(task, mode, material, True)
            self.assertLess(len(str(dialog)), len(str(verbose)))
        with self.assertRaises(ValueError):
            evaluate.messages(task, "brief", material, False, True)

    def test_deterministic_paired_order(self):
        plan = list(evaluate.schedule(self.tasks, evaluate.MODES, 42))
        self.assertEqual(plan, list(evaluate.schedule(self.tasks, evaluate.MODES, 42)))
        self.assertEqual(
            len({(t["id"], m) for t, m in plan}), len(self.tasks) * len(evaluate.MODES)
        )


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.tasks = grade.load()[:2]
        self.report = {
            "header": {
                "schema": 1,
                "task_digest": evaluate.digest(grade.TASKS.read_text()),
                "tasks": [t["id"] for t in self.tasks],
                "modes": ["hint"],
                "seed": 1,
                "attempts": 2,
            },
            "runs": [
                {
                    "task": "pack",
                    "mode": "hint",
                    "attempts": [self.item("compile"), self.item("pass")],
                },
                {"task": "frames", "mode": "hint", "attempts": [self.item("hidden")]},
            ],
        }

    def item(self, outcome):
        return {
            "outcome": outcome,
            "input": 10,
            "output": 2,
            "prompt_hash": "example",
            "raw": "answer",
        }

    def test_cost_of_failed_trials_included(self):
        evaluate.validate(self.report, self.tasks)
        stats = evaluate.metrics(self.report)["hint"]
        self.assertEqual((stats["first"], stats["passed"], stats["retries"]), (0, 1, 1))
        self.assertEqual((stats["input"], stats["output"], stats["per_success"]), (30, 6, 36))
        self.report["runs"][0]["attempts"][-1] = self.item("example")
        self.assertIsNone(evaluate.metrics(self.report)["hint"]["per_success"])

    def test_missing_and_repeated_rows_rejected(self):
        for rows in [[], self.report["runs"][:1], self.report["runs"] * 2]:
            with self.assertRaises(ValueError):
                evaluate.validate({**self.report, "runs": rows}, self.tasks)

    def test_no_feedback_on_hidden_or_pass(self):
        for status in ("pass", "hidden"):
            self.report["runs"][0]["attempts"][0] = self.item(status)
            with self.assertRaises(ValueError):
                evaluate.validate(self.report, self.tasks)

    def test_missing_token_usage_rejected(self):
        self.report["runs"][0]["attempts"][0]["input"] = 0
        with self.assertRaises(ValueError):
            evaluate.validate(self.report, self.tasks)

    def test_prompt_digest_checks_retries(self):
        dialogs = [
            [{"role": "user", "content": "question"}],
            [{"role": "user", "content": "another"}],
        ]
        h = self.report["header"]
        h["prompts"] = evaluate.digest("".join(evaluate.message_hash(d) for d in dialogs))
        for r, d in zip(self.report["runs"], dialogs):
            for a in r["attempts"]:
                a["prompt_hash"] = evaluate.message_hash(d)
                a["feedback"] = "type mismatch"
                d = evaluate.repair(d, a)
        evaluate.check_dialogs(self.report, dialogs)
        self.report["runs"][0]["attempts"][0]["feedback"] = "hidden data"
        with self.assertRaises(ValueError):
            evaluate.check_dialogs(self.report, dialogs)

    def test_local_only(self):
        with (
            patch.object(evaluate, "request", side_effect=AssertionError("network request")),
            self.assertRaises(ValueError),
        ):
            evaluate.local_model(11434, "example:cloud")
        with (
            patch.object(
                evaluate,
                "request",
                side_effect=[{"models": [{"name": "x", "digest": "a"}]}, {"remote_host": "remote"}],
            ),
            self.assertRaises(ValueError),
        ):
            evaluate.local_model(11434, "x")
