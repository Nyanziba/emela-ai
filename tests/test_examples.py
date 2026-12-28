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
            for name, old, new in [
                ("lib", "Option.or(n, 0) + 1", "Option.or(n, 0) + 2"),
                ("lib", "Map.map_values(List.reverse)", "Map.map_values(|v| v)"),
                ("lib", "f(x)", "f(f(x))"),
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
