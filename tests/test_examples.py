import importlib.util
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import catalog
import verify


def load_data_bridge():
    ver_dir = catalog.ROOT / "data/verification"
    records_spec = importlib.util.spec_from_file_location(
        "_data_verification_records", ver_dir / "records.py"
    )
    records_mod = importlib.util.module_from_spec(records_spec)
    records_spec.loader.exec_module(records_mod)

    bridge_spec = importlib.util.spec_from_file_location(
        "_data_verification_bridge", ver_dir / "bridge.py"
    )
    bridge_mod = importlib.util.module_from_spec(bridge_spec)
    prev = sys.modules.get("records")
    sys.modules["records"] = records_mod
    try:
        bridge_spec.loader.exec_module(bridge_mod)
    finally:
        if prev is None:
            sys.modules.pop("records", None)
        else:
            sys.modules["records"] = prev
    return bridge_mod, records_mod


class Examples(unittest.TestCase):
    def test_documented_examples_execute(self):
        with TemporaryDirectory(dir=catalog.TARGET) as tmp:
            folder = Path(tmp)
            catalog.prepare_consumer(folder, catalog.select())
            (folder / "test").mkdir()
            (folder / "src/lib.emel").touch()
            count = 0
            for project in catalog.select():
                readme = (project.root / "README.md").read_text(encoding="utf-8")
                samples = re.findall(r"```emela\n(.*?)\n```", readme, re.DOTALL)
                self.assertTrue(samples, project.name)
                for sample in samples:
                    count += 1
                    (folder / f"test/readme_{count}.emel").write_text(
                        sample + "\n", encoding="utf-8"
                    )
            self.assertEqual(verify.test(catalog.compiler(), folder, "js"), count)

    def test_data_changes_require_review(self):
        # Simulate a change in a copy, including a case invisible to the small integer tests.
        with TemporaryDirectory(dir=catalog.TARGET) as tmp:
            root = Path(tmp) / "data"
            shutil.copytree(
                catalog.ROOT / "data",
                root,
                ignore=shutil.ignore_patterns("target", ".lake", "results.json"),
            )
            cmd = [sys.executable, "-B", "verification/bridge.py"]
            valid_old = (
                "fn valid_range(from: Int, to: Int, length: Int) -> Bool {\n"
                "  0 <= from && from <= to && to <= length\n"
                "}"
            )
            decoy_bypass = (
                'fn _decoy() -> String {\n  """\n'
                + valid_old
                + '\n"""\n}\n\n'
                + "fn valid_range(from: Int, to: Int, length: Int) -> Bool { True }"
            )
            order_old = (
                "      if from == to { fail EmptyRange(index:, at: from) }\n"
                "      if expected < from { fail RangeGap(index:, from: expected, to: from) }"
            )
            order_new = (
                "      if expected < from { fail RangeGap(index:, from: expected, to: from) }\n"
                "      if from == to { fail EmptyRange(index:, at: from) }"
            )
            for name, old, new in [
                ("lib", "Option.or(n, 0) + 1", "Option.or(n, 0) + 2"),
                ("lib", "Map.map_values(List.reverse)", "Map.map_values(|v| v)"),
                ("lib", "f(x)", "f(f(x))"),
                (
                    "lib",
                    "pub fn check_ranges(ranges: List[(Int, Int)], length: Int) -> ()",
                    "pub fn check_ranges(length: Int, ranges: List[(Int, Int)]) -> ()",
                ),
                (
                    "lib",
                    "fails InvalidLength | InvalidRange | EmptyRange | RangeGap | RangeOverlap",
                    "fails InvalidLength | InvalidRange | EmptyRange | RangeGap",
                ),
                ("lib", order_old, order_new),
                (
                    "lib",
                    "check_ranges_loop(rest, to, index + 1, length)",
                    "check_ranges_loop(rest, to, index + 2, length)",
                ),
                (
                    "lib",
                    "check_ranges_loop(rest, to, index + 1, length)",
                    "check_ranges_loop(rest, to, index, length)",
                ),
                ("lib", valid_old, decoy_bypass),
                ("lib", "List.sort(cuts)", "cuts"),
                ("lib", "start < cut && cut < length", "start <= cut && cut < length"),
                ("lib", "split_cuts_loop(rest, cut, length,", "split_cuts_loop(rest, start, length,"),
                ("lib", "[] -> if start < length", "[] -> if start <= length"),
                ("json_lines", "line + 1", "line + 2"),
                ("json_lines", "1, [], parse_one", "0, [], parse_one"),
                ("json_lines", r'String.append(f(x), "\n")', 'String.append(f(x), "")'),
            ]:
                with self.subTest(name=name, old=old):
                    src = root / f"src/{name}.emel"
                    body = src.read_text(encoding="utf-8")
                    self.assertIn(old, body)
                    src.write_text(body.replace(old, new), encoding="utf-8")
                    result = subprocess.run(
                        cmd, cwd=root, capture_output=True, timeout=15, check=False
                    )
                    self.assertNotEqual(result.returncode, 0)
                    src.write_text(body, encoding="utf-8")
            self.assertEqual(catalog.output(cmd, root), "")

    def test_data_bridge_and_records_reject_tampering(self):
        bridge, records = load_data_bridge()
        lib = (catalog.ROOT / "data/src/lib.emel").read_bytes().decode("utf-8")
        lines = (catalog.ROOT / "data/src/json_lines.emel").read_bytes().decode("utf-8")

        valid_old = (
            "fn valid_range(from: Int, to: Int, length: Int) -> Bool {\n"
            "  0 <= from && from <= to && to <= length\n"
            "}"
        )
        decoy_bypass = (
            'fn _decoy() -> String {\n  """\n'
            + valid_old
            + '\n"""\n}\n\n'
            + "fn valid_range(from: Int, to: Int, length: Int) -> Bool { True }"
        )
        with self.assertRaisesRegex(ValueError, r"valid_range: expected one definition"):
            bridge.extract(lib.replace(valid_old, decoy_bypass))

        with self.assertRaisesRegex(ValueError, r"check_ranges: signature changed"):
            bridge.extract(
                lib.replace(
                    "fails InvalidLength | InvalidRange | EmptyRange | RangeGap | RangeOverlap",
                    "fails InvalidLength | InvalidRange | EmptyRange | RangeGap",
                )
            )
        with self.assertRaisesRegex(ValueError, r"slice_exact: signature changed"):
            bridge.extract(
                lib.replace(
                    "pub fn slice_exact[A](a: Array[A], from: Int, to: Int) -> Array[A] fails InvalidRange",
                    "pub fn slice_exact[A](a: Array[A], to: Int, from: Int) -> Array[A] fails InvalidRange",
                )
            )

        with self.assertRaisesRegex(ValueError, r"slice_exact: review the source"):
            bridge.extract(lib.replace("if valid_range(from, to, length) {", "if True {"))

        with self.assertRaisesRegex(ValueError, r"check_ranges_loop: review the source"):
            bridge.extract(
                lib.replace(
                    "if !valid_range(from, to, length) { fail InvalidRange(from:, to:, length:) }",
                    "if False { fail InvalidRange(from:, to:, length:) }",
                )
            )

        bad_lib = "import Evil.{read_lines}\n" + lib
        with self.assertRaisesRegex(ValueError, r"unsupported import: import Evil\.\{read_lines\}"):
            bridge.extract(bad_lib)
        with self.assertRaisesRegex(ValueError, r"unsupported import: import Evil\.\{read_lines\}"):
            records.extract(bad_lib, lines, bridge.functions)

        bad_lines = "import Evil.{read_lines}\n" + lines
        with self.assertRaisesRegex(ValueError, r"unsupported import: import Evil\.\{read_lines\}"):
            records.extract(lib, bad_lines, bridge.functions)

        with self.assertRaisesRegex(ValueError, r"unsupported import"):
            bridge.extract("import Std . Set\n" + lib)
        with self.assertRaisesRegex(ValueError, r"unsupported import"):
            records.extract(lib, "import Std.Set # sneaky\n" + lines, bridge.functions)

        orig_ops = records.extract(lib, lines, bridge.functions)
        reordered = lines.replace(
            "pub error LineSyntax(line: Int, offset: Int, message: String) derive Show",
            "pub error LineSyntax(offset: Int, line: Int, message: String) derive Show",
        )
        self.assertNotEqual(reordered, lines)
        new_ops = records.extract(lib, reordered, bridge.functions)
        self.assertNotEqual(orig_ops, new_ops)
        self.assertIn("-- Bound sources (SHA-256) lib=", new_ops)
        self.assertIn(" json_lines=", new_ops)
