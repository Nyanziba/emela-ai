import contextlib
import io
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import catalog
import eval_ab
import search


def _completed(returncode=0, stdout="", stderr=""):
    return subprocess.CompletedProcess(
        args=["emela"],
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
    )


class EvalAbTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.emela = catalog.compiler()
        cls.projects = catalog.select()
        cls.version, cls.rows, cls.cards = catalog.catalog(cls.emela, cls.projects)
        cls.catalog_names = {row["name"] for row in cls.rows}
        cls.tasks = eval_ab.load_tasks()
        cls.by_id = {task["id"]: task for task in cls.tasks}

    def test_reference_solutions_and_fmt_on_all_ten_tasks(self):
        expected_ids = [
            "split_at_cuts",
            "split_by_weight",
            "equal_splits",
            "run_ranges",
            "partition_sums",
            "jsonl_chunk_totals",
            "grid_row_sums",
            "grid_transpose_flat",
            "jsonl_unique_counts",
            "partition_by_breaks",
        ]
        self.assertEqual([task["id"] for task in self.tasks], expected_ids)

        snippet_count = 0
        catalog.TARGET.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=catalog.TARGET, prefix="fmt-check-") as tmp:
            folder = Path(tmp)
            catalog.prepare_consumer(folder, self.projects)
            (folder / "test").mkdir(exist_ok=True)
            for task in self.tasks:
                for api_name in task["brief_apis"]:
                    self.assertIn(
                        api_name,
                        self.catalog_names,
                        f"brief_api {api_name!r} in {task['id']} is not an exact catalog name",
                    )
                    matches = search.rank(api_name, self.rows, self.cards)
                    self.assertIn(
                        api_name,
                        [m["name"] for m in matches],
                        f"search.rank did not return exact qualified match {api_name!r} in {task['id']}",
                    )
                for field in (
                    "reference_solution",
                    "public_test_baseline",
                    "public_test_enhanced",
                    "hidden_test",
                ):
                    snippet_count += 1
                    rel = (
                        "src/lib.emel"
                        if field == "reference_solution"
                        else "test/check_test.emel"
                    )
                    snippet = folder / rel
                    snippet.write_text(task[field], encoding="utf-8")
                    fmt = subprocess.run(
                        [self.emela, "fmt", "--check", str(snippet)],
                        cwd=folder,
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(
                        fmt.returncode,
                        0,
                        f"emela fmt --check failed on {task['id']}.{field}:\n{fmt.stderr}{fmt.stdout}",
                    )
                    snippet.unlink(missing_ok=True)
        self.assertEqual(snippet_count, 40)

        ok, results = eval_ab.verify_reference_solutions(
            self.emela, self.tasks, projects=self.projects
        )
        self.assertTrue(ok, results)
        self.assertEqual(len(results), 20)
        for item in results:
            self.assertEqual(item["stage"], "pass", item)
            self.assertTrue(item["compile_ok"], item)
            self.assertTrue(item["public_ok"], item)
            self.assertTrue(item["hidden_ok"], item)
            self.assertFalse(item["timed_out"], item)
            self.assertFalse(item["infra_error"], item)
            self.assertEqual(item["feedback"], "", item)
            self.assertEqual(item["error_codes"], [], item)

    def test_e1109_generic_call_diagnostic_surfacing_in_enhanced(self):
        task = self.by_id["jsonl_unique_counts"]
        explicit_generic = (
            "import Data\n"
            "import Data.JsonLines.{LineDecode, LineSyntax}\n"
            "import Std.Map\n\n"
            "pub fn jsonl_unique_counts(text: String) -> List[(String, Int)]\n"
            "  fails LineSyntax | LineDecode {\n"
            "  xs = JsonLines.decode[String](text)\n"
            "  freq = Data.counts(xs)\n"
            "  List.map(Data.unique(xs), |s| (s, Option.or(Map.get(freq, s), 0)))\n"
            "}\n"
        )
        base = eval_ab.grade_solution(
            self.emela, task, explicit_generic, "baseline", projects=self.projects
        )
        enh = eval_ab.grade_solution(
            self.emela, task, explicit_generic, "enhanced", projects=self.projects
        )
        for res in (base, enh):
            self.assertEqual(res["stage"], "compile")
            self.assertFalse(res["compile_ok"])
            self.assertIn("E1109", res["error_codes"])
            self.assertEqual(res["error_codes"][0], "E1109")
            self.assertTrue(res["explicit_type_args"])
        self.assertNotIn("fix:", base["feedback"])
        self.assertIn("fix:", enh["feedback"])
        self.assertIn(
            "Emela infers generic type arguments; omit `[String]` in `JsonLines.decode(...)`",
            enh["feedback"],
        )

        # Non-type-arg E1109 sets explicit_type_args=False in both baseline and enhanced.
        non_type_arg = (
            "import Data.JsonLines.{LineDecode, LineSyntax}\n\n"
            "pub fn jsonl_unique_counts(text: String) -> List[(String, Int)]\n"
            "  fails LineSyntax | LineDecode {\n"
            "  xs = [text]\n"
            "  _ = xs[0](1)\n"
            "  []\n"
            "}\n"
        )
        for mode in ("baseline", "enhanced"):
            res = eval_ab.grade_solution(
                self.emela, task, non_type_arg, mode, projects=self.projects
            )
            self.assertEqual(res["stage"], "compile")
            self.assertIn("E1109", res["error_codes"])
            self.assertFalse(res["explicit_type_args"])
            self.assertNotIn("fix:", res["feedback"])

    def test_exact_fails_signature_enforcement_on_all_ten_tasks(self):
        for task in self.tasks:
            tid = task["id"]
            ref = task["reference_solution"]
            lines = ref.splitlines()
            # Insert `pub error Extra(n: Int) derive Show` after imports and add `Extra` to `pub fn` fails + body.
            imp_end = 0
            while imp_end < len(lines) and (lines[imp_end].startswith("import ") or not lines[imp_end].strip()):
                imp_end += 1
            fn_start = next(i for i, ln in enumerate(lines) if ln.startswith(f"pub fn {tid}("))
            brace_idx = next(i for i in range(fn_start, len(lines)) if "{" in lines[i])
            header_slice = lines[fn_start : brace_idx + 1]
            header_text = "\n".join(header_slice)
            if "fails " in header_text:
                mutated_header = header_text.replace(" {", " | Extra {", 1)
            else:
                mutated_header = header_text.replace(" {", " fails Extra {", 1)
            mutated_lines = (
                lines[:imp_end]
                + ["pub error Extra(n: Int) derive Show", ""]
                + lines[imp_end:fn_start]
                + mutated_header.splitlines()
                + ["  if False { fail Extra(n: 1) }"]
                + lines[brace_idx + 1 :]
            )
            mutated = "\n".join(mutated_lines) + "\n"
            for mode in ("baseline", "enhanced"):
                with self.subTest(task=tid, mode=mode):
                    res = eval_ab.grade_solution(
                        self.emela, task, mutated, mode, projects=self.projects
                    )
                    self.assertTrue(res["compile_ok"], (tid, mode, res))
                    self.assertFalse(res["public_ok"], (tid, mode, res))
                    self.assertFalse(res["hidden_ok"], (tid, mode, res))
                    self.assertEqual(res["stage"], "public", (tid, mode, res))
                    self.assertIn("E3201", res["error_codes"], (tid, mode, res))

    def test_counterexample_surfacing_rangegap_and_emptyrange(self):
        # RangeGap on Task 2 (split_by_weight dropping open tail range).
        task2 = self.by_id["split_by_weight"]
        tail_gap_bug = task2["reference_solution"].replace(
            "Some((start, _)) -> List.reverse([(start, index), ..acc])",
            "Some((_, _))     -> List.reverse(acc)",
        )
        b2 = eval_ab.grade_solution(
            self.emela, task2, tail_gap_bug, "baseline", projects=self.projects
        )
        e2 = eval_ab.grade_solution(
            self.emela, task2, tail_gap_bug, "enhanced", projects=self.projects
        )
        self.assertFalse(b2["public_ok"])
        self.assertFalse(e2["public_ok"])
        self.assertNotIn("RangeGap(", b2["feedback"])
        self.assertIn("RangeGap(index: 1, from: 2, to: 4)", e2["feedback"])

        # EmptyRange on Task 10 (partition_by_breaks splitting at index 0 when xs[0] == marker).
        task10 = self.by_id["partition_by_breaks"]
        empty_range_bug = (
            "pub fn partition_by_breaks(xs: List[Int], marker: Int) -> List[(Int, Int)] {\n"
            "  xs match {\n"
            "    [] -> []\n"
            "    _  -> breaks_from_zero(xs, marker, 0, 0, [])\n"
            "  }\n"
            "}\n\n"
            "fn breaks_from_zero(\n"
            "  xs: List[Int],\n"
            "  marker: Int,\n"
            "  start: Int,\n"
            "  index: Int,\n"
            "  acc: List[(Int, Int)],\n"
            ") -> List[(Int, Int)] {\n"
            "  xs match {\n"
            "    [] -> List.reverse([(start, index), ..acc])\n"
            "    [x, ..rest] -> if x == marker {\n"
            "      breaks_from_zero(rest, marker, index, index + 1, [(start, index), ..acc])\n"
            "    } else {\n"
            "      breaks_from_zero(rest, marker, start, index + 1, acc)\n"
            "    }\n"
            "  }\n"
            "}\n"
        )
        b10 = eval_ab.grade_solution(
            self.emela, task10, empty_range_bug, "baseline", projects=self.projects
        )
        e10 = eval_ab.grade_solution(
            self.emela, task10, empty_range_bug, "enhanced", projects=self.projects
        )
        self.assertFalse(b10["public_ok"])
        self.assertFalse(e10["public_ok"])
        self.assertNotIn("EmptyRange(", b10["feedback"])
        self.assertIn("EmptyRange(index: 0, at: 0)", e10["feedback"])

    def test_public_test_parity_across_all_ten_tasks(self):
        mutations = {
            "split_at_cuts": self.by_id["split_at_cuts"]["reference_solution"].replace(
                "0 < c && c < length", "0 <= c && c < length"
            ),
            "split_by_weight": self.by_id["split_by_weight"]["reference_solution"].replace(
                "w <= limit - sum", "w < limit - sum"
            ),
            "equal_splits": self.by_id["equal_splits"]["reference_solution"].replace(
                "width = if index < extra { base + 1 } else { base }",
                "width = base",
            ),
            "run_ranges": self.by_id["run_ranges"]["reference_solution"].replace(
                "if x == current", "if x != current"
            ),
            "partition_sums": (
                "import Data.{EmptyRange, InvalidLength, InvalidRange, RangeGap, RangeOverlap}\n"
                "import Std.Array.{Array}\n\n"
                "pub fn partition_sums(a: Array[Int], spans: List[(Int, Int)]) -> List[Int]\n"
                "  fails InvalidLength | InvalidRange | EmptyRange | RangeGap | RangeOverlap {\n"
                "  Data.check_ranges(spans, Array.size(a)) escape {\n"
                "    RangeOverlap(index:, expected:, from:) -> fail RangeGap(index:, from:, to: expected)\n"
                "  }\n"
                "  List.map(spans, |(from, to)| Array.fold(Array.slice(a, from, to), 0, |sum, x| sum + x))\n"
                "}\n"
            ),
            "jsonl_chunk_totals": (
                "import Data.{InvalidSize}\n"
                "import Data.JsonLines.{LineDecode, LineSyntax}\n\n"
                "pub fn jsonl_chunk_totals(text: String, size: Int) -> List[Int]\n"
                "  fails LineSyntax | LineDecode | InvalidSize {\n"
                "  if text == \"\" {\n"
                "    []\n"
                "  } else {\n"
                "    rows: List[Int] = JsonLines.decode(text)\n"
                "    Data.chunks(rows, size) |> List.map(|chunk| List.fold(chunk, 0, |sum, x| sum + x))\n"
                "  }\n"
                "}\n"
            ),
            "grid_row_sums": self.by_id["grid_row_sums"]["reference_solution"].replace(
                "sum + x", "sum + x + 1"
            ),
            "grid_transpose_flat": self.by_id["grid_transpose_flat"]["reference_solution"].replace(
                "(col, row) = Grid.position(cols, rows, k)",
                "(row, col) = Grid.position(rows, cols, k)",
            ),
            "jsonl_unique_counts": (
                "import Data\n"
                "import Data.JsonLines.{LineDecode, LineSyntax}\n"
                "import Std.Map\n\n"
                "pub fn jsonl_unique_counts(text: String) -> List[(String, Int)]\n"
                "  fails LineSyntax | LineDecode {\n"
                "  xs: List[String] = JsonLines.decode(text)\n"
                "  Map.to_list(Data.counts(xs))\n"
                "}\n"
            ),
            "partition_by_breaks": self.by_id["partition_by_breaks"]["reference_solution"].replace(
                "breaks_loop(rest, marker, index, index + 1, [(start, index), ..acc])",
                "breaks_loop(rest, marker, index + 1, index + 1, [(start, index), ..acc])",
            ),
        }
        self.assertEqual(set(mutations), set(self.by_id))
        for task_id, mutant in mutations.items():
            with self.subTest(task=task_id):
                task = self.by_id[task_id]
                self.assertNotEqual(mutant, task["reference_solution"])
                base = eval_ab.grade_solution(
                    self.emela, task, mutant, "baseline", projects=self.projects
                )
                enh = eval_ab.grade_solution(
                    self.emela, task, mutant, "enhanced", projects=self.projects
                )
                self.assertTrue(base["compile_ok"], (task_id, base))
                self.assertTrue(enh["compile_ok"], (task_id, enh))
                self.assertFalse(base["public_ok"], (task_id, base))
                self.assertEqual(base["public_ok"], enh["public_ok"], (task_id, base, enh))
                self.assertEqual(base["stage"], "public")
                self.assertEqual(enh["stage"], "public")

    def test_silent_hidden_test_enforcement(self):
        # Real hidden-only bug on grid_row_sums: wrong error priority when rows < 0 and len != 0.
        task7 = self.by_id["grid_row_sums"]
        wrong_order = (
            "import Data.{InvalidRange}\n"
            "import Grid.{InvalidRow, InvalidShape, WrongLength}\n"
            "import Std.Array.{Array}\n\n"
            "pub fn grid_row_sums(cells: Array[Int], rows: Int, cols: Int) -> List[Int]\n"
            "  fails InvalidShape | WrongLength | InvalidRow | InvalidRange {\n"
            "  if cols == 0 && rows < 0 { fail WrongLength(expected: 0, actual: Array.size(cells)) }\n"
            "  expected = Grid.size(rows, cols)\n"
            "  actual = Array.size(cells)\n"
            "  if actual != expected { fail WrongLength(expected:, actual:) }\n"
            "  List.map(List.range(0, rows), |row| {\n"
            "    (from, to) = Grid.row_range(rows, cols, row)\n"
            "    slice = Data.slice_exact(cells, from, to)\n"
            "    Array.fold(slice, 0, |sum, x| sum + x)\n"
            "  })\n"
            "}\n"
        )
        for mode in ("baseline", "enhanced"):
            res = eval_ab.grade_solution(
                self.emela, task7, wrong_order, mode, projects=self.projects
            )
            self.assertEqual(res["stage"], "hidden", (mode, res))
            self.assertTrue(res["compile_ok"])
            self.assertTrue(res["public_ok"])
            self.assertFalse(res["hidden_ok"])
            self.assertEqual(res["feedback"], "")

        # Mock hidden failure markers must never leak into feedback or error_codes.
        markers = ("SECRET_HIDDEN_A", "SECRET_HIDDEN_B")
        fake_task = dict(self.by_id["run_ranges"])
        with mock.patch.object(
            subprocess,
            "run",
            side_effect=[
                _completed(0, "", ""),
                _completed(0, "test result: ok. 1 passed; 0 failed; 0 filtered out\n", ""),
                _completed(1, f"FAILED {markers[0]}\n", f"error[E9999]: {markers[1]}"),
            ],
        ):
            res_mock = eval_ab.grade_solution(
                self.emela,
                fake_task,
                fake_task["reference_solution"],
                "baseline",
                projects=self.projects,
            )
        self.assertEqual(res_mock["stage"], "hidden")
        self.assertEqual(res_mock["feedback"], "")
        self.assertEqual(res_mock["error_codes"], [])

    def test_policy_guard_timeouts_and_infra_errors(self):
        task = self.by_id["run_ranges"]
        for forbidden in [
            "import Std.FileSystem\npub fn run_ranges(xs: List[Int]) -> List[(Int, Int)] { [] }\n",
            "import Std.Http\npub fn run_ranges(xs: List[Int]) -> List[(Int, Int)] { [] }\n",
            "import Std.Process\npub fn run_ranges(xs: List[Int]) -> List[(Int, Int)] { [] }\n",
            "import Std.Env\npub fn run_ranges(xs: List[Int]) -> List[(Int, Int)] { [] }\n",
            "import Std.{Process}\npub fn run_ranges(xs: List[Int]) -> List[(Int, Int)] { [] }\n",
            "import Std . FileSystem\npub fn run_ranges(xs: List[Int]) -> List[(Int, Int)] { [] }\n",
            "import Std\n  .\n  Process\npub fn run_ranges(xs: List[Int]) -> List[(Int, Int)] { [] }\n",
            "import Std . { Env }\npub fn run_ranges(xs: List[Int]) -> List[(Int, Int)] { [] }\n",
            "@external(\"js\", \"eval\")\npub fn run_ranges(xs: List[Int]) -> List[(Int, Int)] { [] }\n",
            "@ external(\"js\", \"eval\")\npub fn run_ranges(xs: List[Int]) -> List[(Int, Int)] { [] }\n",
            "@intrinsic\npub fn run_ranges(xs: List[Int]) -> List[(Int, Int)] { [] }\n",
            "@\n  intrinsic\npub fn run_ranges(xs: List[Int]) -> List[(Int, Int)] { [] }\n",
            's = "#"\nimport Std . FileSystem\npub fn run_ranges(xs: List[Int]) -> List[(Int, Int)] { [] }\n',
        ]:
            with mock.patch.object(subprocess, "run") as mock_run:
                res = eval_ab.grade_solution(
                    self.emela, task, forbidden, "enhanced", projects=self.projects
                )
            mock_run.assert_not_called()
            self.assertEqual(res["error_codes"], ["POLICY"], forbidden)
            self.assertFalse(res["compile_ok"], forbidden)

        commented = "# Do not use Std.FileSystem or @external\n" + task["reference_solution"]
        self.assertEqual(eval_ab.check_code_policy(commented), [])
        spaced_benign = (
            "import Std . Map\n"
            "pub fn run_ranges(xs: List[Int]) -> List[(Int, Int)] {\n"
            '  _ = "ok # still string"\n'
            "  _ = xs\n    .length()\n"
            "  []\n}\n"
        )
        self.assertEqual(eval_ab.check_code_policy(spaced_benign), [])

        # Public timeout & infra signal exit.
        with mock.patch.object(
            subprocess,
            "run",
            side_effect=[
                _completed(0, "", ""),
                subprocess.TimeoutExpired(["emela"], 20, output="partial", stderr=""),
            ],
        ):
            res_to = eval_ab.grade_solution(
                self.emela,
                task,
                task["reference_solution"],
                "baseline",
                projects=self.projects,
            )
        self.assertEqual(res_to["stage"], "public")
        self.assertTrue(res_to["timed_out"])
        self.assertFalse(res_to["infra_error"])

        with mock.patch.object(
            subprocess,
            "run",
            side_effect=[
                _completed(0, "", ""),
                _completed(0, "test result: ok. 1 passed; 0 failed; 0 filtered out\n", ""),
                _completed(-9, "", "killed"),
            ],
        ):
            res_inf = eval_ab.grade_solution(
                self.emela,
                task,
                task["reference_solution"],
                "baseline",
                projects=self.projects,
            )
        self.assertEqual(res_inf["stage"], "infra")
        self.assertTrue(res_inf["infra_error"])
        self.assertEqual(res_inf["feedback"], "")

    def test_single_and_multi_model_report_and_e1109_count(self):
        model_a = {
            "model": "claude-sonnet-4-6",
            "runs": [
                {
                    "task": "jsonl_unique_counts",
                    "mode": "baseline",
                    "attempts": [
                        {
                            "attempt": 1,
                            "stage": "compile",
                            "compile_ok": False,
                            "public_ok": False,
                            "hidden_ok": False,
                            "explicit_type_args": True,
                            "error_codes": ["E1109"],
                        },
                        {
                            "attempt": 2,
                            "stage": "compile",
                            "compile_ok": False,
                            "public_ok": False,
                            "hidden_ok": False,
                            "explicit_type_args": False,
                            "error_codes": ["E1109"],
                        },
                    ],
                },
                {
                    "task": "partition_by_breaks",
                    "mode": "baseline",
                    "attempts": [
                        {
                            "attempt": 1,
                            "stage": "hidden",
                            "compile_ok": True,
                            "public_ok": True,
                            "hidden_ok": False,
                            "error_codes": [],
                        }
                    ],
                },
                {
                    "task": "jsonl_unique_counts",
                    "mode": "enhanced",
                    "attempts": [
                        {
                            "attempt": 1,
                            "stage": "pass",
                            "compile_ok": True,
                            "public_ok": True,
                            "hidden_ok": True,
                            "error_codes": [],
                        }
                    ],
                },
                {
                    "task": "partition_by_breaks",
                    "mode": "enhanced",
                    "attempts": [
                        {
                            "attempt": 1,
                            "stage": "public",
                            "compile_ok": True,
                            "public_ok": False,
                            "hidden_ok": False,
                            "error_codes": [],
                        },
                        {
                            "attempt": 2,
                            "stage": "pass",
                            "compile_ok": True,
                            "public_ok": True,
                            "hidden_ok": True,
                            "error_codes": [],
                        },
                    ],
                },
            ],
        }
        model_b = {
            "model": "gpt-5.4",
            "runs": [
                {
                    "task": "jsonl_unique_counts",
                    "mode": "baseline",
                    "attempts": [
                        {
                            "attempt": 1,
                            "stage": "compile",
                            "compile_ok": False,
                            "public_ok": False,
                            "hidden_ok": False,
                            "error_codes": ["E1109"],
                        },
                        {
                            "attempt": 2,
                            "stage": "pass",
                            "compile_ok": True,
                            "public_ok": True,
                            "hidden_ok": True,
                            "error_codes": [],
                        },
                    ],
                },
                {
                    "task": "partition_by_breaks",
                    "mode": "baseline",
                    "attempts": [
                        {
                            "attempt": 1,
                            "stage": "pass",
                            "compile_ok": True,
                            "public_ok": True,
                            "hidden_ok": True,
                            "error_codes": [],
                        }
                    ],
                },
                {
                    "task": "jsonl_unique_counts",
                    "mode": "enhanced",
                    "attempts": [
                        {
                            "attempt": 1,
                            "stage": "pass",
                            "compile_ok": True,
                            "public_ok": True,
                            "hidden_ok": True,
                            "error_codes": [],
                        }
                    ],
                },
                {
                    "task": "partition_by_breaks",
                    "mode": "enhanced",
                    "attempts": [
                        {
                            "attempt": 1,
                            "stage": "pass",
                            "compile_ok": True,
                            "public_ok": True,
                            "hidden_ok": True,
                            "error_codes": [],
                        }
                    ],
                },
            ],
        }

        single = eval_ab.compute_report(model_a)
        self.assertEqual(single["modes"]["baseline"]["e1109_count"], 2)
        self.assertEqual(single["modes"]["baseline"]["explicit_type_args_count"], 1)
        self.assertEqual(single["modes"]["enhanced"]["e1109_count"], 0)
        self.assertEqual(single["modes"]["enhanced"]["explicit_type_args_count"], 0)
        self.assertEqual(single["modes"]["baseline"]["final_pass"], 0)
        self.assertEqual(single["modes"]["enhanced"]["final_pass"], 2)
        single_md = eval_ab.render_markdown(single)
        self.assertIn("## A/B Benchmark Summary", single_md)
        self.assertIn("| E1109 |", single_md)
        self.assertIn("| Explicit Type Args |", single_md)

        multi = eval_ab.compute_report([model_a, model_b])
        self.assertEqual(set(multi["models"]), {"claude-sonnet-4-6", "gpt-5.4"})
        self.assertEqual(multi["combined"]["baseline"]["total"], 4)
        self.assertEqual(multi["combined"]["baseline"]["first_try_pass"], 1)
        self.assertEqual(multi["combined"]["baseline"]["final_pass"], 2)
        self.assertEqual(multi["combined"]["baseline"]["e1109_count"], 3)
        self.assertEqual(multi["combined"]["baseline"]["explicit_type_args_count"], 1)
        self.assertEqual(multi["combined"]["enhanced"]["total"], 4)
        self.assertEqual(multi["combined"]["enhanced"]["first_try_pass"], 3)
        self.assertEqual(multi["combined"]["enhanced"]["final_pass"], 4)
        self.assertEqual(multi["combined"]["enhanced"]["e1109_count"], 0)
        self.assertEqual(multi["combined"]["enhanced"]["explicit_type_args_count"], 0)
        self.assertAlmostEqual(multi["combined"]["enhanced"]["retry_recovery_rate"], 1.0)

        multi_md = eval_ab.render_markdown(multi)
        self.assertIn("## Multi-Model A/B Benchmark Summary", multi_md)
        self.assertIn("`claude-sonnet-4-6`", multi_md)
        self.assertIn("`gpt-5.4`", multi_md)
        self.assertIn("**Combined**", multi_md)
        self.assertIn("| Explicit Type Args |", multi_md)
        self.assertIn("## Per-Task Matrix", multi_md)

        # Strict validation rejections (Astra I5): unknown mode, bad attempt numbering,
        # contradictory flags, and nested multi-model dicts in --inputs.
        bad_payloads = [
            {
                "runs": [
                    {
                        "task": "run_ranges",
                        "mode": "unknown_mode",
                        "attempts": [{"compile_ok": True, "public_ok": True, "hidden_ok": True}],
                    }
                ]
            },
            {
                "runs": [
                    {
                        "task": "run_ranges",
                        "mode": "baseline",
                        "attempts": [
                            {"attempt": 1, "compile_ok": False, "public_ok": False, "hidden_ok": False},
                            {"attempt": 1, "compile_ok": True, "public_ok": True, "hidden_ok": True},
                        ],
                    }
                ]
            },
            {
                "runs": [
                    {
                        "task": "run_ranges",
                        "mode": "baseline",
                        "attempts": [
                            {"attempt": 1, "compile_ok": False, "public_ok": False, "hidden_ok": False},
                            {"attempt": 3, "compile_ok": True, "public_ok": True, "hidden_ok": True},
                        ],
                    }
                ]
            },
            {
                "runs": [
                    {
                        "task": "run_ranges",
                        "mode": "baseline",
                        "attempts": [
                            {"attempt": 2, "compile_ok": False, "public_ok": False, "hidden_ok": False},
                            {"attempt": 1, "compile_ok": True, "public_ok": True, "hidden_ok": True},
                        ],
                    }
                ]
            },
            {
                "runs": [
                    {
                        "task": "run_ranges",
                        "mode": "baseline",
                        "attempts": [
                            {"attempt": 1, "compile_ok": False, "public_ok": False, "hidden_ok": False},
                            {"compile_ok": True, "public_ok": True, "hidden_ok": True},
                        ],
                    }
                ]
            },
            {
                "runs": [
                    {
                        "task": "run_ranges",
                        "mode": "baseline",
                        "attempts": [
                            {"compile_ok": True, "public_ok": True, "hidden_ok": True, "timed_out": True}
                        ],
                    }
                ]
            },
            {
                "runs": [
                    {
                        "task": "run_ranges",
                        "mode": "baseline",
                        "attempts": [
                            {"compile_ok": True, "public_ok": False, "hidden_ok": True, "timed_out": True}
                        ],
                    }
                ]
            },
            {
                "runs": [
                    {
                        "task": "run_ranges",
                        "mode": "baseline",
                        "attempts": [
                            {"compile_ok": True, "public_ok": False, "hidden_ok": False, "infra_error": True}
                        ],
                    }
                ]
            },
            {
                "runs": [
                    {
                        "task": "run_ranges",
                        "mode": "baseline",
                        "attempts": [
                            {"compile_ok": False, "public_ok": False, "hidden_ok": False, "explicit_type_args": "yes"}
                        ],
                    }
                ]
            },
        ]
        for bad in bad_payloads:
            with self.assertRaises(ValueError, msg=f"Should reject {bad}"):
                eval_ab.compute_report(bad)

        with self.assertRaises(ValueError):
            eval_ab.compute_multi_report([("nested", {"models": {"a": model_a}})])

        # CLI --input and --inputs integration test.
        with TemporaryDirectory(dir=catalog.TARGET, prefix="rep-cli-") as tmp:
            tmp_dir = Path(tmp)
            fa = tmp_dir / "a.json"
            fb = tmp_dir / "b.json"
            fnested = tmp_dir / "nested.json"
            fa.write_text(json.dumps(model_a), encoding="utf-8")
            fb.write_text(json.dumps(model_b), encoding="utf-8")
            fnested.write_text(json.dumps({"models": {"a": model_a}}), encoding="utf-8")

            out_single = io.StringIO()
            with contextlib.redirect_stdout(out_single):
                self.assertEqual(eval_ab.main(["report", "--input", str(fa), "--markdown"]), 0)
            self.assertIn("## A/B Benchmark Summary", out_single.getvalue())

            out_multi = io.StringIO()
            with contextlib.redirect_stdout(out_multi):
                self.assertEqual(
                    eval_ab.main(["report", "--inputs", str(fa), str(fb), "--markdown"]), 0
                )
            self.assertIn("## Multi-Model A/B Benchmark Summary", out_multi.getvalue())
            self.assertIn("## Per-Task Matrix", out_multi.getvalue())

            err_nested = io.StringIO()
            with contextlib.redirect_stderr(err_nested):
                self.assertEqual(
                    eval_ab.main(["report", "--inputs", str(fa), str(fnested)]), 2
                )
            self.assertIn("Nested multi-model payload", err_nested.getvalue())


if __name__ == "__main__":
    unittest.main()
