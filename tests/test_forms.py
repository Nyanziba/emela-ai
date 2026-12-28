import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import catalog
import evaluate
import forms
import grade


class TypeFilterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = grade.load()
        _, cls.material = evaluate.materials(catalog.compiler(), catalog.select())
        cls.types = evaluate.relevant_types(cls.tasks, cls.material)

    def test_reference_is_possible_without_reading_any_example(self):
        for task in self.tasks:
            public = {k: task[k] for k in ("parameters", "type", "groups")}
            schema = evaluate.guided_schema(public, self.types)
            self.assertEqual(schema, evaluate.guided_schema(task, self.types))
            pattern = schema["properties"]["expr"]["pattern"]
            self.assertTrue(re.fullmatch(pattern, task["reference"]), task["id"])
            self.assertIsNone(re.fullmatch(pattern, "Data.imaginary()"))

    def test_type_input_can_invalidate_schema(self):
        task = next(t for t in self.tasks if t["id"] == "pack")
        a = evaluate.constraint_hash([task], self.types)
        b = evaluate.constraint_hash(
            [task], {**self.types, "Data.chunks": "fn chunks(x: Int) -> Int"}
        )
        self.assertNotEqual(a, b)

    def test_tuple_generic_and_higher_order(self):
        sigs = {k: self.types[k] for k in ("Data.count_by", "String.length", "Std.Map.to_list")}
        self.assertEqual(
            forms.forms(sigs, "s: List[String]", "List[(Int, Int)]"),
            ["Map.to_list(Data.count_by(s, String.length))"],
        )
        self.assertEqual(forms.forms(sigs, "s: List[Int]", "List[(Int, Int)]"), [])

    def test_variable_slots_preserve_types_but_not_semantic_order(self):
        args = "values: Array[Int], lo: Int, hi: Int"
        sigs = {"Data.slice_exact": self.types["Data.slice_exact"]}
        regex = forms.schema(sigs, args, "Array[Int]")["properties"]["expr"]["pattern"]
        for expr in ("Data.slice_exact(values, lo, hi)", "Data.slice_exact(values, hi, lo)"):
            self.assertTrue(re.fullmatch(regex, expr))
        for expr in ("Data.slice_exact(lo, values, hi)", "Data.slice_exact(values, lo)"):
            self.assertIsNone(re.fullmatch(regex, expr))

    def test_new_names_work(self):
        fn = {"Extra.Sample.pair": "fn pair[T](x: T, y: T) -> (T, T)"}
        self.assertEqual(
            forms.forms(fn, "k: Int, v: Int", "(Int, Int)"), ["Sample.pair({k|v}, {k|v})"]
        )
        self.assertEqual(forms.forms(fn, "k: Int, v: String", "(Int, String)"), [])

    def test_malformed_input(self):
        sigs = {"Grid.size": self.types["Grid.size"]}
        for params in ["x: Int, x: Int", "a: List[Int", "a: (Int, Int]", "x.*: Int", "x: Int)"]:
            with self.subTest(params=params), self.assertRaises(ValueError):
                forms.forms(sigs, params, "Int")
        with self.assertRaises(ValueError):
            forms.schema(sigs, "s: List[String]", "Int")
        with self.assertRaises(ValueError):
            forms.forms({**sigs, "A.Grid.size": sigs["Grid.size"]}, "x: Int", "Int")

    def test_occurs_check(self):
        t = forms.Type("$X")
        self.assertFalse(forms.unify(t, forms.Type("List", (t,)), {}))

    def test_plan_does_not_ask_for_a_reference(self):
        direct = []
        for task in self.tasks:
            public = {k: task[k] for k in ("parameters", "type", "groups")}
            response = evaluate.direct(public, self.types)
            if response is None:
                continue
            direct.append(task["id"])
            self.assertEqual(evaluate.extract_answer(response["raw"], True), task["reference"])
            self.assertEqual(response["input"] + response["output"], 0)
        self.assertEqual(direct, ["histogram", "length_counts", "regroup", "ints", "serialize"])

    def test_zero_token_answer_needs_a_matching_deterministic_form(self):
        task = next(t for t in self.tasks if t["id"] == "ints")
        sigs = evaluate.relevant_types([task], self.material)
        header = {
            "schema": 1,
            "seed": 42,
            "tasks": ["ints"],
            "modes": ["plan"],
            "attempts": 2,
            "types": sigs,
            "format": evaluate.ANSWER_SCHEMA,
            "task_digest": evaluate.digest(grade.TASKS.read_text(encoding="utf-8")),
            "vocabulary": evaluate.constraint_hash([task], sigs),
        }
        answer = {**evaluate.direct(task, sigs), "prompt_hash": "abc", "outcome": "pass"}
        report = {
            "header": header,
            "runs": [{"task": "ints", "mode": "plan", "attempts": [answer]}],
        }
        evaluate.validate(report, [task])
        answer["raw"] = '{"expr":"JsonLines.encode(body)"}'
        with self.assertRaises(ValueError):
            evaluate.validate(report, [task])
