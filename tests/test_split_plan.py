import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import catalog
import split_plan


class SplitPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.emela = catalog.compiler()
        cls.sigs = split_plan.signatures(cls.emela)

    def select(self, *examples):
        return split_plan.select(self.emela, self.sigs, [json.dumps(x) for x in examples])

    def test_compiler_from_version_build_has_the_same_signatures_as_the_cli(self):
        self.assertEqual(split_plan.signatures(Path(self.emela)), self.sigs)

    def test_witness_keeps_the_two_real_interpretations_separate(self):
        public = {"n": 9, "points": [6, 3, 6], "expect": [[0, 3], [3, 6], [6, 9]]}
        first = self.select(public)
        self.assertIsNone(first["candidate"])
        self.assertEqual(first["tested"], 3)
        self.assertEqual(
            set(first["choices"]),
            {"Data.split_at_cuts(n, points)", "Data.chunk_ranges(n, List.length(points))"},
        )
        witnesses = split_plan.probe(self.emela, self.sigs, json.dumps(public), first["choices"])
        self.assertEqual(len(witnesses), 2)
        for row in witnesses:
            second = row["example"]
            self.assertEqual((second["n"], second["points"]), (3, [2]))
            self.assertEqual(self.select(public, second)["candidate"], row["expr"])

    def test_minimum_int_in_unsorted_cut_positions(self):
        public = {"n": 2, "points": [2147483647, -2147483648, 1], "expect": [[0, 1], [1, 2]]}
        self.assertEqual(self.select(public)["candidate"], "Data.split_at_cuts(n, points)")

    def test_count_is_not_the_length_of_chunks(self):
        examples = [{"marks": [2], "size": 3, "expect": value} for value in (2, 1, 0)]
        self.assertEqual(
            [self.select(ex)["candidate"] for ex in examples],
            [
                "List.length(Data.split_at_cuts(size, marks))",
                "List.length(Data.chunks(marks, size))",
                "List.length(Data.windows(marks, size))",
            ],
        )

    def test_no_match_is_not_a_default_choice(self):
        self.assertEqual(self.select({"x": 3, "ys": [1], "expect": [[9, 12]]})["choices"], [])

    def test_held_out_examples_never_resolve_an_ambiguity(self):
        task = {
            "id": "unseen",
            "parameters": "n: Int, points: List[Int]",
            "type": "List[(Int, Int)]",
            "groups": ["segments", "cuts"],
            "cases": [["9, [6,3,6]", "[(0,3),(3,6),(6,9)]"], ["3, [2]", "[(0,2),(2,3)]"]],
        }
        result = split_plan.assess(self.emela, [task])
        self.assertEqual(result["passed"], [])
        self.assertEqual(len(result["ambiguous"]["unseen"]), 2)

    def test_unique_public_choice_can_fail_when_the_intent_is_outside_the_family(self):
        # Counting repeated markers plus one is different from counting nonempty intervals.
        task = {
            "id": "with_empty",
            "parameters": "n: Int, xs: List[Int]",
            "type": "Int",
            "groups": ["segments", "cuts"],
            "cases": [["3, [2]", "2"], ["3, [1,1]", "3"]],
        }
        actual = split_plan.assess(self.emela, [task])
        self.assertEqual(actual["failed"], ["with_empty"])
        self.assertEqual(actual["passed"], [])
        self.assertEqual(actual["no_match"], [])
        result = self.select({"n": 3, "xs": [2], "expect": 2}, {"n": 3, "xs": [1, 1], "expect": 3})
        self.assertEqual(result["choices"], [])

    def test_batch_keeps_task_boundaries_and_one_result_per_expression(self):
        batches = [
            [json.dumps({"x": 3, "ys": [2], "expect": value})] for value in (2, [[0, 2], [2, 3]], 9)
        ]
        with patch.object(split_plan.subprocess, "run", wraps=subprocess.run) as run:
            results = split_plan.select_many(self.emela, self.sigs, batches)
        calls = [args[0][0] for args in run.call_args_list if "test" in args[0][0]]
        self.assertEqual(len(calls), 1)
        self.assertEqual(
            [r["candidate"] for r in results],
            [
                "List.length(Data.split_at_cuts(x, ys))",
                "Data.split_at_cuts(x, ys)",
                None,
            ],
        )
        self.assertEqual([r["tested"] for r in results], [3, 3, 3])

    def test_incomplete_test_output_is_not_an_empty_selection(self):
        lines = (
            "test Answer.grade_1 ... FAILED\ntest Answer.grade_0 ... ok\n"
            "test result: FAILED. 1 passed; 1 failed; 0 filtered out\n"
        )
        result = subprocess.CompletedProcess([], 1, lines)
        self.assertEqual(split_plan.outcomes(result, 2), {0})
        for code, text in [
            (0, lines),
            (1, ""),
            (1, lines.replace("_1", "_0")),
            (1, lines.replace("_1", "_2")),
            (1, lines.replace("1 failed", "0 failed")),
            (1, lines + lines),
            (1, "error[E3001]"),
        ]:
            with self.subTest(code=code, text=text), self.assertRaises(RuntimeError):
                split_plan.outcomes(subprocess.CompletedProcess([], code, text), 2)

    def test_validate_examples_before_running_the_compiler(self):
        for raw in (
            '{"n":2,"n":3,"xs":[],"expect":[]}',
            '{"n":false,"xs":[],"expect":[]}',
            '{"n":1,"x);":[],"expect":[]}',
            '{"n":1025,"xs":[],"expect":[]}',
            '{"n":2,"xs":[-2147483649],"expect":2}',
            '{"n":2,"xs":[2147483648],"expect":2}',
            '{"n":1,"xs":["text"],"expect":[]}',
            '{"n":1,"xs":[],"expect":[[0,true]]}',
            '{"n":1,"xs":[],"expect":"Data.chunks(xs, n)"}',
        ):
            with self.subTest(raw=raw), patch.object(split_plan.subprocess, "run") as run:
                with self.assertRaises(ValueError):
                    split_plan.select(self.emela, self.sigs, [raw])
                run.assert_not_called()
        with self.assertRaises(ValueError):
            self.select({"n": 2, "xs": [2], "expect": []}, {"n": 2, "ys": [2], "expect": []})
