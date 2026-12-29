import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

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
            "切れ目": "Data.split_at_cuts",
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

    def test_search_kensa_includes_check_ranges_in_top_three(self):
        top_three = [m["name"] for m in search.rank("検査", self.rows, self.cards)[:3]]
        self.assertIn("Data.check_ranges", top_three)

    def test_bundled_coverage(self):
        public = {row["name"] for row in self.rows if row["pome"] and row["kind"] == "fn"}
        proved = {name for name in public if not self.cards[name].get("test_helper")}
        helpers = {name for name in public if self.cards[name].get("test_helper")}
        self.assertEqual(len(proved), 22)
        self.assertEqual(sum(n.startswith("Data.") for n in proved), 16)
        self.assertEqual(sum(n.startswith("Grid.") for n in proved), 6)
        for name in proved:
            card = self.cards[name]
            self.assertTrue(card["proofs"] and card["note"] and card["example"], name)
            self.assertTrue(card.get("edge") or card.get("failure"), name)
        self.assertEqual(len(helpers), 5)
        for name in helpers:
            self.assertTrue(name.startswith("Data.Contract."), name)
            card = self.cards[name]
            self.assertIs(card.get("test_helper"), True, name)
            self.assertFalse(card.get("proofs"), name)
            self.assertTrue(card["note"] and card["example"], name)
            self.assertTrue(card.get("edge") or card.get("failure"), name)
        self.assertEqual(sum("example" in c and not c.get("when_available")
                             for c in self.cards.values()), 45)

    def test_optional_examples_follow_actual_compiler_exports(self):
        available = {r["name"] for r in self.rows if r["kind"] == "fn"}
        optional = {f"Std.{kind}.{op}" for kind in ("Map", "Set") for op in ("any", "all")}
        shown = {name for name, card in self.cards.items() if card.get("when_available")}
        self.assertEqual(shown, optional & available)
        with TemporaryDirectory() as tmp:
            local = Path(tmp) / "cards.json"
            local.write_text('{"Data.missing": {"when_available": true}}')
            with self.assertRaisesRegex(ValueError, "optional standard"):
                catalog.read_cards(local)

    def test_brief_generic_call_hints(self):
        jsonl_brief = self.cli("Data.JsonLines.decode", "--brief")
        self.assertIn(
            "call: xs: List[Int] = JsonLines.decode(text)  # omit [A]; infer type from binding or return type",
            jsonl_brief,
        )
        json_brief = self.cli("Std.Json.decode", "--brief")
        self.assertIn(
            "call: x: Int = Json.decode(text)  # omit [A]; infer type from binding or return type",
            json_brief,
        )
        chunks_brief = self.cli("Data.chunks", "--brief")
        self.assertIn("call: Data.chunks(xs, size)  # omit [A]", chunks_brief)
        grid_get_brief = self.cli("Grid.get", "--brief")
        self.assertIn("call: Grid.get(cells, rows, cols, row, col)  # omit [A]", grid_get_brief)
        map_empty_brief = self.cli("Std.Map.empty", "--brief")
        self.assertIn(
            "call: m: Map.Map[String, Int] = Map.empty()  # omit [K, V]; infer from type annotation",
            map_empty_brief,
        )
        set_empty_brief = self.cli("Std.Set.empty", "--brief")
        self.assertIn(
            "call: s: Set.Set[Int] = Set.empty()  # omit [A]; infer from type annotation",
            set_empty_brief,
        )
        arr_empty_brief = self.cli("Std.Array.empty", "--brief")
        self.assertIn(
            "call: a: Array.Array[Int] = Array.empty()  # omit [A]; infer from type annotation",
            arr_empty_brief,
        )
        # Auto-synthesized return-only generic without card call uses concrete-type comment.
        self.assertEqual(
            search.generic_call_hint(
                {"name": "Std.Map.empty", "kind": "fn", "signature": "fn empty[K, V]() -> Map[K, V]"},
                {},
            ),
            "res: Map[K, V] = Map.empty()  # omit [K, V]; replace type vars with concrete types",
        )
        # Non-generic or non-fn entries ignore card["call"].
        self.assertIsNone(
            search.generic_call_hint(
                {"name": "Grid.position", "kind": "fn", "signature": "fn position(rows: Int) -> Int"},
                {"call": "stale()"},
            )
        )
        self.assertIsNone(
            search.generic_call_hint(
                {"name": "Std.Map.Map", "kind": "type", "signature": "type Map[K, V]"},
                {"call": "stale()"},
            )
        )
        # Phantom type var absent from ret_type does not synthesize `res: <ret> = ...`.
        self.assertEqual(
            search.generic_call_hint(
                {"name": "Demo.tag", "kind": "fn", "signature": "fn tag[A](x: Int) -> Int"},
                {},
            ),
            "Demo.tag(x)  # omit [A]",
        )
        self.assertIn("generic call hints", self.cli("--help"))
        pos_brief = self.cli("Grid.position", "--brief")
        self.assertNotIn("call:", pos_brief)
        pos_json = json.loads(self.cli("Grid.position", "--brief", "--json"))["matches"][0]
        self.assertNotIn("call", pos_json)
        chunks_json = json.loads(self.cli("Data.chunks", "--brief", "--json"))["matches"][0]
        self.assertEqual(chunks_json["call"], "Data.chunks(xs, size)  # omit [A]")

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
                '{"X":{"call":"   "}}',
                '{"X":{"test_helper":"yes"}}',
                '{"X":{"test_helper":1}}',
                '{"X":{"test_helper":true,"proofs":["thm"],"sections":["s"],"scope":"sc","example":"1==1","note":"n"}}',
            ]:
                path.write_text(text)
                with self.assertRaises(ValueError):
                    catalog.read_cards(path)
            path.write_text('{"X":{"test_helper":true,"call":"X()","example":"1==1","note":"ok"}}')
            parsed = catalog.read_cards(path)
            self.assertIs(parsed["X"]["test_helper"], True)
            self.assertEqual(parsed["X"]["call"], "X()")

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


class DiagnosticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.emela = catalog.compiler()
        cls.projects = catalog.select()
        cls.version, cls.rows, cls.cards = catalog.catalog(cls.emela, cls.projects)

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

    def make_row(self, code, message, notes=None, at="src/main.emel:1:1"):
        return {
            "severity": "error",
            "code": code,
            "message": message,
            "at": at,
            "notes": list(notes or []),
        }

    def test_all_eight_structured_diagnostic_rules(self):
        # Rule 1: E3001
        unwrap = diagnostics.enrich(
            self.make_row("E3001", "type mismatch: expected `Int`, found `Option[Int]`")
        )
        self.assertEqual(unwrap["repairs"][0]["action"], "unwrap_option")
        wrap = diagnostics.enrich(
            self.make_row("E3001", "type mismatch: expected `Option[Int]`, found `Int`")
        )
        self.assertEqual(wrap["repairs"][0]["action"], "wrap_option")
        unit = diagnostics.enrich(
            self.make_row("E3001", "type mismatch: expected `()`, found `Int`")
        )
        self.assertEqual(unit["repairs"][0]["action"], "discard_or_return")

        # Rule 2: E2101
        val = diagnostics.enrich(
            self.make_row("E2101", "cannot find value `print` in this scope"),
            self.rows,
            self.cards,
        )
        self.assertEqual(val["repairs"][0]["candidate"], "Std.Console.print_line")
        self.assertEqual(val["repairs"][0]["call"], "c.print_line")
        counter = diagnostics.enrich(
            self.make_row("E2101", "cannot find value `Counter` in this scope"),
            self.rows,
            self.cards,
        )
        self.assertEqual(counter["repairs"][0]["candidate"], "Data.counts")
        grid_mod = diagnostics.enrich(
            self.make_row("E2101", "cannot find module or trait `Grid` in this scope"),
            self.rows,
            self.cards,
        )
        self.assertEqual(grid_mod["repairs"][0]["import"], "import Grid")
        list_mod = diagnostics.enrich(
            self.make_row("E2101", "cannot find module `List` in this scope"),
            self.rows,
            self.cards,
        )
        self.assertNotIn("repairs", list_mod)

        # Rule 3: E2102 incl. Array.length -> Std.Array.size and ./api check collision guard
        arr_len = diagnostics.enrich(
            self.make_row("E2102", "module `Std.Array` has no `length`"),
            self.rows,
            self.cards,
        )
        self.assertEqual(arr_len["repairs"][0]["action"], "use_api")
        self.assertEqual(arr_len["repairs"][0]["candidate"], "Std.Array.size")
        self.assertEqual(arr_len["repairs"][0]["call"], "Array.size")

        missing_check = diagnostics.enrich(
            self.make_row("E2102", "module `Data` has no `check`"),
            self.rows,
            self.cards,
        )
        self.assertNotIn("./api check", missing_check["notes"])
        self.assertEqual(missing_check["notes"], ["./api Data.Contract.check"])
        self.assertEqual(missing_check["repairs"][0]["candidate"], "Data.Contract.check")

        missing_check_no_cat = diagnostics.enrich(
            self.make_row("E2102", "module `Data` has no `check`"),
            None,
            None,
        )
        self.assertNotIn("./api check", missing_check_no_cat["notes"])
        self.assertNotIn("repairs", missing_check_no_cat)

        # Rule 4: E2106
        mod_type = diagnostics.enrich(
            self.make_row("E2106", "expected type, found module `Array`"),
            self.rows,
            self.cards,
        )
        self.assertEqual(mod_type["repairs"][0]["import"], "import Std.Array.{Array}")

        # Rule 5: E3101 (including single-match arity verification)
        arity = diagnostics.enrich(
            self.make_row("E3101", "wrong number of arguments: `chunks` takes 2, found 1"),
            self.rows,
            self.cards,
        )
        self.assertEqual(arity["repairs"][0]["action"], "check_signature")
        self.assertEqual(arity["repairs"][0]["candidate"], "Data.chunks")

        local_arity = diagnostics.enrich(
            self.make_row("E3101", "wrong number of arguments: `chunks` takes 4, found 0"),
            self.rows,
            self.cards,
        )
        self.assertNotIn("repairs", local_arity)

        # Rule 6: E3201 incl. 5-error Data.check_ranges truncation + missing_from_fails
        truncated = diagnostics.enrich(
            self.make_row(
                "E3201",
                "unhandled errors `InvalidLength`, `InvalidRange`, `EmptyRange` and 2 more",
            ),
            self.rows,
            self.cards,
        )
        self.assertEqual(truncated["detail"]["omitted_count"], 2)
        self.assertEqual(truncated["repairs"][0]["action"], "check_fails")
        self.assertNotIn("clause", truncated["repairs"][0])

        missing_fails = diagnostics.enrich(
            self.make_row("E3201", "error `InvalidSize` is not declared in `fails`"),
            self.rows,
            self.cards,
        )
        self.assertEqual(missing_fails["detail"]["mode"], "missing_from_fails")
        self.assertEqual(missing_fails["repairs"][0]["action"], "declare_fails")
        self.assertIn("add `InvalidSize` to `fails`", missing_fails["repairs"][0]["hint"])

        # Rule 7: E1005
        semi = diagnostics.enrich(self.make_row("E1005", "unrecognized character `;`"))
        self.assertEqual(semi["repairs"][0]["action"], "replace_semicolon")

        # Rule 8: E1109 explicit generic type arguments + non-false-positives
        for line_text, col, callee, type_args in [
            ("  JsonLines.decode[Int](s)", 19, "JsonLines.decode", "Int"),
            ("  JsonLines.decode[List[Int]](s)", 19, "JsonLines.decode", "List[Int]"),
            ("  Data.zip_exact[Int, String](a, b)", 17, "Data.zip_exact", "Int, String"),
            ("  Data.chunks[Int](xs, 2)", 14, "Data.chunks", "Int"),
            ("  f().bar[Int](1)", 10, "bar", "Int"),
            ("  foo[(), (Int, String), Map.Map[String, Int]](x)", 6, "foo", "(), (Int, String), Map.Map[String, Int]"),
            ("  foo[fn(Int) -> Bool fails InvalidSize uses { State[Int] }](x)", 6, "foo", "fn(Int) -> Bool fails InvalidSize uses { State[Int] }"),
        ]:
            row = diagnostics.enrich(
                self.make_row("E1109", "expected newline or `}` after statement"),
                source_line=(line_text, col),
            )
            self.assertEqual(
                row["detail"],
                {"kind": "explicit_type_args", "callee": callee, "type_args": type_args},
            )
            self.assertEqual(row["repairs"][0]["action"], "omit_type_args")
            self.assertIn(f"omit `[{type_args}]` in `{callee}(...)`", row["repairs"][0]["hint"])

        for non_call_line, col in [
            ("  xs[0]", 5),
            ("  a[i] + 1", 4),
            ("  x = 1 y = 2", 9),
            ("  xs[0](1)", 5),
            ("  xs[i](1)", 5),
            ("  xs[1:2](1)", 5),
            ("  xs[[1,2]](1)", 5),
            ('  xs["key"](1)', 5),
            ("  xs[1 + 2](1)", 5),
            ("  xs[Int # ](foo)", 5),
            ("  xs[](1)", 5),
            ("  xs[Int + 1](1)", 5),
        ]:
            row = diagnostics.enrich(
                self.make_row("E1109", "expected newline or `}` after statement"),
                source_line=(non_call_line, col),
            )
            self.assertNotIn("detail", row, non_call_line)
            self.assertNotIn("repairs", row, non_call_line)

    def test_live_e1109_and_check_ranges_diagnostics_and_path_traversal_guard(self):
        # Path traversal outside project_root is rejected by _source_line_at.
        with TemporaryDirectory(dir=catalog.TARGET) as outer:
            outside = Path(outer) / "outside.emel"
            outside.write_text("JsonLines.decode[Int](s)\n", encoding="utf-8")
            proj = Path(outer) / "sub"
            proj.mkdir()
            self.assertIsNone(diagnostics._source_line_at(proj, "../outside.emel:1:17"))

        for snippet, callee, type_args in [
            (
                "import Data.JsonLines\nfn f(s: String) { JsonLines.decode[Int](s) }\n",
                "JsonLines.decode",
                "Int",
            ),
            (
                "import Data.JsonLines\nfn f(s: String) { JsonLines.decode[List[Int]](s) }\n",
                "JsonLines.decode",
                "List[Int]",
            ),
            (
                "import Data\nfn f(a: List[Int], b: List[String]) { Data.zip_exact[Int, String](a, b) }\n",
                "Data.zip_exact",
                "Int, String",
            ),
            (
                "import Data\nfn f(xs: List[Int]) { Data.chunks[Int](xs, 2) }\n",
                "Data.chunks",
                "Int",
            ),
        ]:
            payload = json.loads(self.cli("check", "-", "--json", rc=1, stdin=snippet))
            diag = payload["diagnostics"][0]
            self.assertEqual(diag["code"], "E1109")
            self.assertEqual(
                diag["detail"],
                {"kind": "explicit_type_args", "callee": callee, "type_args": type_args},
            )
            self.assertEqual(diag["repairs"][0]["action"], "omit_type_args")
            text_out = self.cli("check", "-", rc=1, stdin=snippet)
            self.assertIn(f"fix: Emela infers generic type arguments; omit `[{type_args}]`", text_out)

        # Non-call indexing and Astra false-positive cases do NOT trigger explicit_type_args repair.
        for non_call in [
            "fn f(xs: List[Int]) { xs[0] }\n",
            "fn f(a: List[Int], i: Int) { a[i] + 1 }\n",
            "fn f(xs: List[Int]) { xs[0](1) }\n",
            "fn f(xs: List[Int], i: Int) { xs[i](1) }\n",
            "fn f(xs: List[Int]) { xs[1:2](1) }\n",
            "fn f(xs: List[Int]) { xs[[1,2]](1) }\n",
            'fn f(xs: List[Int]) { xs["key"](1) }\n',
            "fn f(xs: List[Int]) { xs[1 + 2](1) }\n",
            "fn f(xs: List[Int], foo: Int) {\n  xs[Int # ](foo)\n}\n",
        ]:
            payload = json.loads(self.cli("check", "-", "--json", rc=1, stdin=non_call))
            diag = payload["diagnostics"][0]
            self.assertEqual(diag["code"], "E1109", non_call)
            self.assertNotIn("detail", diag, non_call)
            self.assertNotIn("repairs", diag, non_call)
            text_out = self.cli("check", "-", rc=1, stdin=non_call)
            self.assertNotIn("fix:", text_out, non_call)

        # Local function shadowing Data.chunks with different arity must not suggest Data.chunks.
        shadow_payload = json.loads(
            self.cli(
                "check",
                "-",
                "--json",
                rc=1,
                stdin="fn chunks(x: Int, y: Int, z: Int, w: Int) -> Int { x }\nfn main() { chunks() }\n",
            )
        )
        shadow_diag = shadow_payload["diagnostics"][0]
        self.assertEqual(shadow_diag["code"], "E3101")
        self.assertNotIn("repairs", shadow_diag)

        # Live 5-error Data.check_ranges truncation + missing_from_fails + Array.length
        trunc_payload = json.loads(
            self.cli(
                "check",
                "-",
                "--json",
                rc=1,
                stdin="import Data\nfn main() -> () {\n  Data.check_ranges([(0, 1)], 1)\n  ()\n}\n",
            )
        )
        self.assertEqual(trunc_payload["diagnostics"][0]["repairs"][0]["action"], "check_fails")

        miss_payload = json.loads(
            self.cli(
                "check",
                "-",
                "--json",
                rc=1,
                stdin=(
                    "import Data\nimport Data.{InvalidLength}\n"
                    "fn f() -> () fails InvalidLength {\n  Data.chunk_ranges(5, 2)\n  ()\n}\n"
                ),
            )
        )
        self.assertEqual(
            miss_payload["diagnostics"][0]["detail"]["mode"], "missing_from_fails"
        )

        arr_payload = json.loads(
            self.cli(
                "check",
                "-",
                "--json",
                rc=1,
                stdin="import Std.Array\nfn main() { Array.length(Array.from_list([1])) }\n",
            )
        )
        self.assertEqual(
            arr_payload["diagnostics"][0]["repairs"][0]["candidate"], "Std.Array.size"
        )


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
