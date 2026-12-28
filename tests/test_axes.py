import json
import re
import subprocess
import sys
import unittest
from itertools import permutations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import axes
import axes_study
import catalog
import grade
import images


class CoordinateTests(unittest.TestCase):
    def test_checker_tracks_actual_grid_slots(self):
        _, rows, _ = catalog.catalog(catalog.compiler(), [catalog.Pome.open(catalog.ROOT / "grid")])
        actual = {}
        for row in rows:
            if row["kind"] != "fn" or not row["name"].startswith("Grid."):
                continue
            args = row["signature"].split("(", 1)[1].split(")", 1)[0]
            actual[row["name"].split(".")[1]] = tuple(re.findall(r"(\w+):", args))
        self.assertEqual(axes.SLOTS, actual)

    def test_same_typed_permutations(self):
        for fn, prefix, slots in [
            ("get", "pixels, ", ("height", "width", "y", "x")),
            ("offset", "", ("rows", "cols", "row", "col")),
            ("position", "", ("h", "w", "i")),
            ("transpose_index", "", ("h", "w", "idx")),
            ("row_range", "", ("h", "w", "row")),
            ("size", "", ("h", "w")),
        ]:
            result = f"Grid.{fn}({prefix}{', '.join(slots)})"
            for order in permutations(slots):
                source = f"Grid.{fn}({prefix}{', '.join(order)})"
                with self.subTest(expr=source):
                    checked = axes.inspect(source)
                    self.assertEqual(checked.original, source)
                    self.assertEqual(checked.candidate, result)
                    self.assertEqual(axes.inspect(result).candidate, result)

    def test_nested_transpose_uses_the_shape_of_its_input(self):
        self.assertEqual(
            axes.inspect("Grid.position(h,w,Grid.transpose_index(w,h,i))").candidate,
            "Grid.position(w, h, Grid.transpose_index(h, w, i))",
        )
        self.assertEqual(
            axes.inspect("Grid.transpose_index(w,h,Grid.offset(w,h,x,y))").candidate,
            "Grid.transpose_index(h, w, Grid.offset(h, w, y, x))",
        )
        twice = "Grid.transpose_index(w, h, Grid.transpose_index(h, w, i))"
        self.assertEqual(axes.inspect(twice).candidate, twice)
        self.assertEqual(
            axes.inspect(f"Grid.position(h,w,{twice})").candidate, f"Grid.position(h, w, {twice})"
        )

    def test_missing_or_ambiguous_roles_never_produce_a_fix(self):
        for expr in [
            "Grid.get(img,h,w,x,x)",
            "Grid.offset(h,w,u,v)",
            "Grid.size(w,cols)",
            "Grid.get(x, h, w, y, x)",
            "Grid.offset(h,w,x,1)",
            "Grid.size(Grid.offset(h,w,x,y),w)",
            "Grid.position(h,w,Grid.size(h,w))",
            "Grid.position(height,width,Grid.offset(h,w,y,x))",
            "Grid.offset(h,w,x=col,y=row)",
            "Grid.size(a.b,w)",
            "Grid.size(h,w)\nfoo()",
            "Grid.size(h)",
            "User.Grid.size(h,w)",
            "Grid.transpose_index(h,w," * 6 + "i" + ")" * 6,
        ]:
            with self.subTest(expr=expr), self.assertRaises(ValueError):
                axes.inspect(expr)

    def test_diagnostic_ignores_grades(self):
        record = {"code": "Grid.offset(w, h, x, y)"}
        cases = [{"id": "first", "rows": {"foo": [record]}}]
        before = axes_study.suggestions(cases)
        record.update(outcome="pass", reference="Grid.offset(w, h, x, y)")
        self.assertEqual(before, axes_study.suggestions(cases))
        self.assertEqual(before[1][0][-1], "Grid.offset(h, w, y, x)")

    def test_cli_status(self):
        for status, code, expr in [
            ("aligned", 0, "Grid.get(a,h,w,y,x)"),
            ("suggestion", 1, "Grid.get(a,h,w,x,y)"),
            ("unknown", 2, "Grid.get(a,h,w,n,m)"),
        ]:
            result = subprocess.run(
                [catalog.ROOT / "api", "--xy", expr, "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, code)
            reply = json.loads(result.stdout)
            self.assertEqual(reply["status"], status)
            if code == 2:
                self.assertNotIn("candidate", reply)
            else:
                self.assertEqual(reply["candidate"], "Grid.get(a, h, w, y, x)")

    def test_image_suite_covers_four_sets_of_names(self):
        suite = grade.load("images")
        self.assertEqual(suite, list(images.tasks()))
        self.assertEqual((len(suite), sum(len(t["cases"]) for t in suite)), (36, 144))
        for t in suite:
            with self.subTest(task=t["id"]):
                if t["id"].endswith("_4"):
                    with self.assertRaises(ValueError):
                        axes.inspect(t["reference"])
                else:
                    self.assertEqual(axes.inspect(t["reference"]).candidate, t["reference"])
