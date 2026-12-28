"""Check the registry, shared dependencies and versioned spellings."""
import json
import os
from pathlib import Path
import tempfile

from diagnostic_codes import entries, SYNTAX, CODES
from extract import EMELA, require
from targets import COMPILER, TESTS, driver, oracle, run


def public_tables(tmp):
    syntax, constants = entries((EMELA / SYNTAX).read_text(), (EMELA / CODES).read_text())
    text = (TESTS / "diagnostics.rs").read_text()
    variants = ", ".join("DiagnosticCode::" + name for name, _, _ in syntax)
    names = ", ".join("code::" + name for name, _ in constants)
    test = Path(tmp) / "diagnostics.rs"
    test.write_text(text.replace("/* SYNTAX */", variants).replace("/* DRIVER */", names))
    actual = driver("diagnostics", tmp, ["emela_syntax", "emela_driver", "emela_pome"], source=test)
    results = actual.splitlines()
    expected = oracle("DiagnosticOracle")
    require(len(results) == len(expected) == len(syntax)+len(constants)+256, "missing registry samples")
    for got, wanted in zip(results, expected):
        require(got == wanted, f"codes and dependencies: {got!r}, expected {wanted!r}")
    print(f"compiled registry: {len(syntax)} syntax variants, {len(constants)} constants, 256 manifests", flush=True)


def verify():
    with tempfile.TemporaryDirectory(prefix="emela-registry-") as tmp:
        public_tables(tmp)
        root = Path(tmp).resolve()
        (root / "src").mkdir()
        src, config = root / "src/main.emel", root / "Pome.toml"
        src.write_text("fn main() { () }\n")
        config.write_bytes((TESTS / "duplicate.toml").read_bytes())
        env = dict(os.environ, HOME=tmp, GIT_ALLOW_PROTOCOL="file", NO_COLOR="1")

        def report(success):
            status = 0 if success else 1
            raw = run([COMPILER, "check", root], cwd=root, env=env)
            data = run([COMPILER, "compiler", "check", root], cwd=root, env=env)
            require(raw.returncode == data.returncode == status and not raw.stdout and not data.stderr,
                    f"diagnostic exits: {raw.returncode}, {data.returncode}: {raw.stderr}, {data.stderr}")
            answer = json.loads(data.stdout)
            require(answer["ok"] == success and answer["rendered"] == raw.stderr, raw.stderr)
            return answer["diagnostics"]

        duplicate = report(False)
        require(len(duplicate) == 1 and duplicate[0]["severity"] == "error"
                and duplicate[0]["code"] is None and duplicate[0]["location"] is None
                and "is in both [dependencies] and [dev-dependencies]" in duplicate[0]["message"],
                f"review E2308: {duplicate}")
        config.write_text("")
        require(report(True) == [], "clean project rejected")
        src.write_bytes((TESTS / "guard.emel").read_bytes())
        warnings = report(True)
        require([(d["code"], d["severity"]) for d in warnings] == [("W1401", "warning")], str(warnings))
        src.write_text(src.read_text().replace("n if n", "n where n"))
        require(report(True) == [], "where guard rejected")
        src.write_text("import Std.Process.{Process}\nfn main() { with Process { () } }\n")
        errors = report(False)
        require([(d["code"], d["severity"]) for d in errors] == [("E4108", "error")], str(errors))
        src.write_text(src.read_text().replace("with Process {", "with Process() {"))
        require(report(True) == [], "Process() rejected")
        print("check vs compiler check: missing E2308, W1401, E4108 and three controls", flush=True)
