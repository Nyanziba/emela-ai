import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import catalog
import diagnostics
import evidence
import search
import verify


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.projects = catalog.select()
        cls.version, cls.rows, cls.cards = catalog.catalog(catalog.compiler(), cls.projects)

    def cli(self, *args, rc=0, stdin=None):
        p = subprocess.run(
            [catalog.ROOT / "api", *args],
            cwd=catalog.TARGET,
            input=stdin,
            capture_output=True,
            text=True,
            timeout=35,
            check=False,
        )
        self.assertEqual(p.returncode, rc, (p.stdout, p.stderr))
        return p.stdout

    def test_search_intents(self):
        for phrase, name in {
            "Counter": "Data.counts",
            "itertools.batched": "Data.chunks",
            "Rust windows": "Data.windows",
            "標準出力": "Std.Console.print_line",
            "配列添字": "Std.Array.get",
            "添字から座標": "Grid.position",
            "unravel_index": "Grid.position",
            "座標から添字": "Grid.offset",
            "転置": "Grid.transpose_index",
            "zip(strict=True)": "Data.zip_exact",
            "json.loads": "Std.Json.decode",
            "JsonLines.parse": "Data.JsonLines.parse",
            "jsonl": "Data.JsonLines.decode",
            "group by": "Data.group_by",
        }.items():
            with self.subTest(query=phrase):
                self.assertIn(name, [x["name"] for x in search.rank(phrase, self.rows, self.cards)])

    def test_bundled_coverage(self):
        public = {row["name"] for row in self.rows if row["pome"] and row["kind"] == "fn"}
        self.assertEqual(len(public), 20)
        for name in public:
            card = self.cards[name]
            self.assertTrue(card["proofs"] and card["note"] and card["example"])
            self.assertTrue(card.get("edge") or card.get("failure"))
        self.assertEqual(sum("example" in c for c in self.cards.values()), 38)

    def test_module_and_modes(self):
        self.assertIn("row_range", self.cli("Grid"))
        self.assertIn("Data.JsonLines", self.cli("Data"))
        self.assertIn("import Grid\nfn position", self.cli("Grid.position", "--brief"))
        self.assertIn("Data.group_by(xs, f)", self.cli("group_by", "--hint"))
        self.assertIn("0 ≤ from", self.cli("slice_exact", "--hint"))
        self.assertEqual(self.cli("--std", "Grid.offset", "--json", rc=1).strip()[:1], "{")
        self.cli("zip_exact", "--test", "--limit", "2", rc=2)
        self.cli("unknown_api__kumquat", "--json", rc=1)
        self.cli("Grid", "--limit", "0", rc=2)

    def test_runnable_example_and_module_hints(self):
        lines = self.cli("Grid", "--hint")
        self.assertIn("Grid.position(rows, cols, index)", lines)
        self.assertIn("Grid.get(cells, rows, cols, row, col)", lines)
        self.assertEqual(len([s for s in lines.splitlines() if s]), 6)
        self.assertEqual(self.cli("Grid.offset", "--run"), "Grid.offset · js · ok\n")
        self.assertTrue(json.loads(self.cli("Data.JsonLines.decode", "--run", "--json"))["ok"])
        self.cli("Grid", "--run", rc=1)
        self.cli("check", "-", "--run", rc=2)

    def test_each_public_api_has_a_fault(self):
        for project in self.projects:
            faults = verify.FAULTS[project.root.name]
            names = [name for name, _, _ in faults]
            self.assertEqual(len(faults), len(set(faults)))
            self.assertEqual(set(names), set(evidence.contract(project)["cases"]))

    def test_schema_returns_a_limited_vocabulary(self):
        schema = json.loads(self.cli("Grid", "--schema", "--vars", "h,w,x,y"))
        pattern = schema["properties"]["expr"]["pattern"]
        self.assertTrue(re.fullmatch(pattern, "Grid.offset(h, w, y, x)"))
        for expr in ["Grid.fake(h, w)", "Grid.offset(h, width, y, x)", "Grid.offset(hw, w, y, x)"]:
            self.assertIsNone(re.fullmatch(pattern, expr))
        self.cli("Grid", "--schema", "--vars", "x,(.*)", rc=2)
        self.cli("Grid", "--vars", "a,b", rc=2)

    def test_typed_plan_and_schema(self):
        args = (
            "Data.count_by",
            "--params",
            "xs: List[String]",
            "--returns",
            "List[(Int, Int)]",
            "--include",
            "Std.Map.to_list",
            "--include",
            "String.length",
        )
        expr = "Map.to_list(Data.count_by(xs, String.length))"
        self.assertEqual(self.cli(*args, "--plan").strip(), expr)
        self.assertEqual(self.cli(*args, "--forms").strip(), expr)
        pattern = json.loads(self.cli(*args, "--schema"))["properties"]["expr"]["pattern"]
        self.assertTrue(re.fullmatch(pattern, expr))
        info = json.loads(
            self.cli(
                "Grid",
                "--params",
                "h: Int, w: Int, x: Int, y: Int",
                "--returns",
                "Int",
                "--plan",
                "--json",
            )
        )
        self.assertIsNone(info["candidate"])
        self.assertIn("Grid.offset(rows, cols, row, col)", info["context"])
        self.assertNotIn("Grid.position", info["context"])
        self.assertIn("schema", info)
        self.cli("Grid", "--forms", rc=2)
        self.cli("Grid", "--schema", "--include", "Fake.fn", rc=2)

    def test_kind_collisions_and_flags(self):
        both = {r["kind"] for r in self.rows if r["name"] == "Std.Queue.Queue"}
        self.assertTrue({"effect", "handler"} <= both)
        effect = next(r for r in self.rows if r["name"] == "Std.Console.print_line")
        self.assertEqual(effect["imports"], ["import Std.Console.{Console}"])
        self.assertEqual(effect["kind"], "effect method")
        self.assertNotIn("proof", json.loads(self.cli("Int.parse", "--json"))["matches"][0])

    def test_type_check_stdin_does_not_run(self):
        for name in ["Grid.get", "Data.JsonLines.decode", "Data.chunks", "Std.Array.get"]:
            snippet = self.cli(name, "--test")
            self.assertIn("@test", snippet)
            self.assertEqual(self.cli("check", "-", stdin=snippet), "ok\n")
        self.assertEqual(self.cli("check", "-", stdin='fn main() { panic("stop") }'), "ok\n")
        err = json.loads(self.cli("check", "-", "--json", stdin="fn main() -> Int { True }", rc=1))
        self.assertFalse(err["ok"])
        self.assertTrue(err["diagnostics"])
        self.cli("check", "-", stdin="   ", rc=2)

    def test_new_project_and_consumer(self):
        with TemporaryDirectory(prefix="外部 Pome ", dir=catalog.TARGET) as tmp:
            folder = Path(tmp)
            (folder / "Pome.toml").write_text(
                '[pome]\nname="github.com/local/sample-tools"\nversion="0.1.0"\nemela="0.29.2"\n'
            )
            (folder / "src/deep").mkdir(parents=True)
            (folder / "src/lib.emel").write_text(
                "## Keep the number.\npub fn keep(x: Int) -> Int { x }\n"
            )
            (folder / "src/deep/read_one.emel").write_text("pub fn answer() -> Int { 7 }\n")
            args = ("--pome", str(folder))
            self.assertIn("Keep the number", self.cli(*args, "SampleTools.keep"))
            self.assertFalse((folder / "cards.json").exists())
            self.cli(*args, "init")
            path = folder / "cards.json"
            cfg = catalog.read_json(path)
            self.assertEqual(set(cfg), {"SampleTools.keep", "SampleTools.Deep.ReadOne.answer"})
            cfg["SampleTools.keep"] = {
                "tags": ["数を保つ"],
                "example": "SampleTools.keep(5) == 5",
                "note": "そのまま返す。",
            }
            cfg["SampleTools.Deep.ReadOne.answer"] = {"example": "ReadOne.answer() == 7"}
            catalog.write_json(path, cfg)
            before = path.read_bytes()
            self.cli(*args, "init", rc=2)
            self.assertEqual(path.read_bytes(), before)
            for phrase in ("数を保つ", "SampleTools.Deep.ReadOne.answer"):
                code = self.cli(*args, phrase, "--test")
                self.assertEqual(self.cli(*args, "check", "-", stdin=code), "ok\n")
            self.assertIn("登録されたLean定理はありません", self.cli(*args, "数を保つ", "--proof"))
            self.assertIn(" · js · ok", self.cli(*args, "SampleTools.keep", "--run"))
            self.cli(*args, *args, "SampleTools.keep", rc=2)

    def test_missing_or_duplicate_card_rejected(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "cards.json"
            for text in [
                '{"X":{}, "X":{}}',
                '{"X":{"failure":["x"]}}',
                '{"X":{"proofs":["fake"]}}',
                '{"X":{"tags":"abc"}}',
            ]:
                path.write_text(text)
                with self.assertRaises(ValueError):
                    catalog.read_cards(path)

    def test_default_root_version_suffix(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "Pome.toml"
            p.write_text(
                '[pome]\nname="github.com/acme/my-tools/v2"\nversion="2.1.1"\nemela="0.29.2"\n'
            )
            self.assertEqual(catalog.Pome.open(tmp).module, "MyTools")

    def test_help_messages(self):
        parsed = list(diagnostics.from_text("error[E3201]: unhandled error\n= help: handle it\n"))
        self.assertEqual(parsed[0]["notes"], ["help: handle it"])
        self.assertEqual(parsed[0]["code"], "E3201")
        with self.assertRaises(ValueError):
            list(diagnostics.from_json({"api": 0}))


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        folder = Path(self.tmp.name) / "grid"
        shutil.copytree(
            catalog.ROOT / "grid",
            folder,
            ignore=shutil.ignore_patterns("target", ".lake", "results.json"),
        )
        self.p = catalog.Pome.open(folder)
        self.card = catalog.read_cards(self.p.cards_file)["Grid.offset"]

    def label(self, version="test"):
        return evidence.describe(self.p, version, "Grid.offset", self.card, True)

    def record(self):
        cfg = evidence.contract(self.p)
        names = {
            "GridProof." + k: "verification/GridProof/Laws.lean:1" for k in self.card["proofs"]
        }
        evidence.record(
            self.p, evidence.snapshot(self.p), "test", ["js"], names, cfg["cases"], {"js": 5}, False
        )

    def test_source_and_compiler_gate(self):
        self.assertIn("未検証", self.label()["proof"])
        self.record()
        self.assertEqual(self.label()["targets"], ["js"])
        self.assertEqual(self.label("different")["compared"], 0)
        path = self.p.root / "src/lib.emel"
        path.write_text(path.read_text().replace("col >= cols", "col > cols"))
        self.assertFalse(evidence.bound(self.p))
        self.assertNotIn("theorems", self.label())
        evidence.bind(self.p)
        self.assertNotIn("theorems", self.label())

    def test_change_in_model_cases_or_note_invalidates_record(self):
        for file in (
            "verification/GridProof/Laws.lean",
            "verification/Cases.lean",
            "verification/runner/src/main.emel",
            "cards.json",
            "test/grid_test.emel",
        ):
            with self.subTest(file=file):
                self.record()
                path = self.p.root / file
                path.write_text(path.read_text() + "\n")
                self.assertIn("要照合", self.label()["proof"])

    def test_no_record_on_mid_run_edit(self):
        before = evidence.snapshot(self.p)
        (self.p.root / "test/extra.emel").write_text("\n")
        with self.assertRaises(ValueError):
            evidence.record(self.p, before, "test", ["js"], {}, {}, {}, False)
        self.assertFalse((self.p.verification / "results.json").exists())

    def test_changed_case_set_cannot_pass(self):
        for raw in ("", "x", "x\t0\nx\t1", "x\t"):
            with self.assertRaises(ValueError):
                verify.cases(raw, "test")
        for actual in ({"x": "0", "y": "1"}, {"x": "1"}, {}, {"y": "0"}):
            with self.assertRaises(ValueError):
                verify.compare({"x": "0"}, actual, "test")

    def test_unexpected_model_names(self):
        path = self.p.verification / "contract.json"
        cfg = catalog.read_json(path)
        cfg["module"] = "GridProof\nimport Other"
        catalog.write_json(path, cfg)
        with self.assertRaises(ValueError):
            evidence.contract(self.p)
