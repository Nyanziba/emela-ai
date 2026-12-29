import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import catalog
import grade
import image_plan
import image_trials


class ImagePlanningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.compiler = catalog.compiler()
        cls.sigs = image_plan.signatures(cls.compiler)

    def test_named_inputs_and_types_only(self):
        for t in grade.load("images"):
            with self.subTest(task=t["id"]):
                if t["id"].endswith("_4"):
                    with self.assertRaises(image_plan.UnknownRoles):
                        image_plan.choices(self.sigs, t["parameters"], t["type"])
                    continue
                options = image_plan.choices(self.sigs, t["parameters"], t["type"])
                self.assertTrue(1 <= len(options) <= 2)
                self.assertIn(t["reference"], options)

    def test_different_public_results_select_different_compositions(self):
        for wanted, expected in [
            (1, "Grid.offset(h, w, y, x)"),
            (2, "Grid.transpose_index(h, w, Grid.offset(h, w, y, x))"),
        ]:
            fixture = {"w": 3, "h": 2, "x": 1, "y": 0, "expect": wanted}
            picks, tested = image_plan.select(self.compiler, self.sigs, [json.dumps(fixture)])
            self.assertEqual(tested, 2)
            self.assertEqual(picks, [expected])

    def test_ambiguous_public_example_is_not_a_guarantee(self):
        first = '{"h":2,"w":3,"i":4,"expect":[1,1]}'
        second = '{"w":3,"i":1,"expect":[1,0],"h":2}'
        options, _ = image_plan.select(self.compiler, self.sigs, [first])
        self.assertEqual(len(options), 2)
        options, _ = image_plan.select(self.compiler, self.sigs, [first, second])
        self.assertEqual(options, ["Grid.position(w, h, Grid.transpose_index(h, w, i))"])

    def test_public_integer_array(self):
        args = "buffer: Array[Int], width: Int, x: Int, y: Int, height: Int"
        first = ["Array.from_list([50,51,52,53]), 2, 1, 0, 2", "51"]
        pick = image_trials.choose(self.compiler, self.sigs, args, first)
        self.assertEqual(pick["candidate"], "Grid.get(buffer, height, width, y, x)")

    def test_minimum_int_in_an_image_and_expected_value(self):
        sample = '{"h":1,"w":2,"x":1,"y":0,"cells":[2147483647,-2147483648],"expect":-2147483648}'
        candidates, _ = image_plan.select(self.compiler, self.sigs, [sample])
        self.assertEqual(candidates, ["Grid.get(cells, h, w, y, x)"])

    def test_reject_non_values_before_compiling(self):
        for example in [
            '{"h":0,"h":1,"w":1,"expect":1}',
            '{"h":0,"w":true,"expect":0}',
            '{"h":0,"w":1,"expect":"foo()"}',
            '{"h":0,"w":1,"expect":[1,2,3]}',
            '{"h":0,"w":2147483648,"expect":0}',
            '{"h":0,"w":-2147483649,"expect":0}',
            '{"h":0,"w":[1,2.5],"expect":0}',
            '{"h":0,"w":1,"foo()":2,"expect":1}',
            '["h","w"]',
        ]:
            with self.subTest(example=example), self.assertRaises(ValueError):
                image_plan.input_case(example)

    def test_cli_does_not_guess(self):
        for status, example in [
            (0, '{"height":2,"width":4,"x":3,"y":1,"expect":7}'),
            (1, '{"height":2,"width":4,"expect":42}'),
            (2, '{"ny":2,"nx":4,"expect":8}'),
        ]:
            result = subprocess.run(
                [catalog.ROOT / "api", "image-plan", "--example", example, "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, status, result.stderr)
            value = json.loads(result.stdout)
            self.assertIsNone(value.get("candidate"))
            if status == 0:
                self.assertEqual(value["choices"], value["schema"]["properties"]["expr"]["enum"])
                self.assertEqual(len(value["choices"]), 2)

    def test_function_declares_the_errors_from_both_calls(self):
        p = subprocess.run(
            [
                catalog.ROOT / "api",
                "image-plan",
                "--function",
                "transposed_pixel",
                "--example",
                '{"w":3,"h":2,"x":1,"y":0,"expect":2}',
                "--json",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        module = json.loads(p.stdout)["module"]
        self.assertIn("pub fn transposed_pixel(w: Int, h: Int, x: Int, y: Int)", module)
        self.assertIn("fails InvalidShape | InvalidIndex | InvalidCell", module)
        self.assertIn("assert transposed_pixel(3, 2, 1, 0) == 2", module)

    def test_function_keeps_the_first_examples_parameter_order(self):
        examples = [
            '{"w":3,"h":2,"i":4,"expect":[1,1]}',
            '{"i":1,"w":3,"h":2,"expect":[1,0]}',
        ]
        saved = image_plan.checked_function(
            self.compiler,
            self.sigs,
            "locate",
            "Grid.position(w, h, Grid.transpose_index(h, w, i))",
            None,
            None,
            examples,
        )
        self.assertIn("pub fn locate(w: Int, h: Int, i: Int)", saved)
        self.assertIn("assert locate(3, 2, 1) == (1, 0)", saved)

    def test_function_requires_one_solution_and_a_safe_name(self):
        for argv in [
            ["--example", '{"w":3,"h":2,"i":4,"expect":[1,1]}', "--function", "locate"],
            ["--params", "h: Int, w: Int", "--returns", "Int", "--function", "malformed()"],
        ]:
            p = subprocess.run(
                [catalog.ROOT / "api", "image-plan", *argv, "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p.returncode, 2)
            self.assertNotIn("module", json.loads(p.stdout))

    def test_probe_keeps_ambiguous_cases_and_validates_both_alternatives(self):
        sample = '{"h":2,"w":3,"i":4,"expect":[1,1]}'
        result = subprocess.run(
            [catalog.ROOT / "api", "image-plan", "--example", sample, "--json", "--probe"],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(result.stdout)
        self.assertIsNone(data["candidate"])
        self.assertEqual(len(data["choices"]), 2)
        self.assertEqual(set(data["choices"]), {p["expr"] for p in data["probe"]})
        self.assertEqual({tuple(p["example"]["expect"]) for p in data["probe"]}, {(0, 1), (1, 0)})
        for p in data["probe"]:
            example = p["example"]
            self.assertEqual(example["i"], 3)
            picks, _ = image_plan.select(self.compiler, self.sigs, [sample, json.dumps(example)])
            self.assertEqual(picks, [p["expr"]])

    def test_custom_roles_preserve_names_and_select_a_function(self):
        p = subprocess.run(
            [
                catalog.ROOT / "api",
                "image-plan",
                "--roles",
                "h=ny,w=nx,x=u,y=v",
                "--example",
                '{"ny":2,"nx":3,"u":0,"v":1,"expect":1}',
                "--function",
                "moved",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("moved(ny: Int, nx: Int, u: Int, v: Int)", p.stdout)
        self.assertIn("Grid.transpose_index(ny, nx, Grid.offset(ny, nx, v, u))", p.stdout)
        self.assertIn("assert moved(2, 3, 0, 1) == 1", p.stdout)

    def test_bad_roles_rejected(self):
        for roles in ["", "h=y", "x=u,y=u", "h=a,rows=b", "a=f", "y=bad()", "w=nx,", "x=expect"]:
            with self.subTest(roles=roles), self.assertRaises(ValueError):
                image_plan.role_map(roles)
        for parameters in ["h: Int, ny: Int, w: Int", "ny: Array[Int], w: Int"]:
            with self.subTest(parameters=parameters), self.assertRaises(image_plan.UnknownRoles):
                image_plan.choices(self.sigs, parameters, "Int", image_plan.role_map("h=ny"))

    def test_custom_roles_cover_each_kind_of_integer_probe(self):
        roles = image_plan.role_map("h=ny,w=nx,x=u,y=v,i=k")
        for names in ["ny,nx,u,v", "ny,nx,k"]:
            params = ", ".join(k + ": Int" for k in names.split(","))
            options = image_plan.choices(self.sigs, params, "Int", roles)
            self.assertEqual(len(options), 2)
            probes = image_plan.probe(self.compiler, self.sigs, params, "Int", options, roles)
            self.assertEqual([p["expr"] for p in probes], options)
            self.assertEqual({p["example"]["expect"] for p in probes}, {1, 3})
            for p in probes:
                self.assertEqual(set(p["example"]), set(names.split(",")) | {"expect"})

    def test_unique_does_not_need_probe(self):
        result = subprocess.run(
            [
                catalog.ROOT / "api",
                "image-plan",
                "--params",
                "height: Int, width: Int",
                "--returns",
                "Int",
                "--probe",
                "--json",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(result.stdout)
        self.assertEqual(data["candidate"], "Grid.size(height, width)")
        self.assertEqual(data["probe"], [])
