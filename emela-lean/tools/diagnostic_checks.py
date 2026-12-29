"""Check the registry, shared dependencies and versioned spellings."""
import json
import os
from pathlib import Path
import re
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


def binding_errors(src, report):
    src.write_bytes((TESTS / "bindings.emel").read_bytes())
    found = report(False)
    expected = [(6, 3, 7), (7, 4, 8), (7, 10, 14), (8, 3, 16)]
    require(len(found) == len(expected), f"unexpected binding diagnostics: {found}")
    for item, (line, start, end) in zip(found, expected):
        label = "refutable pattern" if line == 8 else "cannot write const `UNIT`"
        require(item["code"] == "E3108" and item["severity"] == "error"
                and item["message"].startswith(label) and item["location"] == {
                    "path": str(src), "start": {"line": line, "column": start},
                    "end": {"line": line, "column": end}}, f"review binding at line {line}: {item}")
    print("E3108: three const spans, one whole pattern, no error for match", flush=True)


def annotations():
    with tempfile.TemporaryDirectory(prefix="emela-annotations-") as tmp:
        root = Path(tmp).resolve()
        (root / "src").mkdir()
        (root / "Pome.toml").touch()
        src = root / "src/main.emel"
        original = (TESTS / "annotations.emel").read_text()
        src.write_text(original)
        env = dict(os.environ, NO_COLOR="1")

        def invoke(*args):
            return run([COMPILER, *args, root], cwd=root, env=env)

        clean = invoke("check")
        require(clean.returncode == 0 and not clean.stdout and not clean.stderr, str(clean))
        lint = invoke("lint")
        warnings = re.findall(r"^warning\[W3003\]: public function `(.*?)` omits `(.*?)`$",
                              lint.stderr, re.MULTILINE)
        require(lint.returncode == 1 and not lint.stdout and lint.stderr.count("warning[") == 4 and
                warnings == [("checked_index", "-> Int fails Outside uses { Trace }"),
                             ("current", "uses { Trace }"), ("emit", "-> ()"), ("limit", "-> Int")] and
                re.findall(r"src/main\.emel:(\d+:\d+)", lint.stderr) == ["7:8", "13:8", "19:8", "24:8"],
                str(lint))
        expected = (original.replace("checked_index(x: Int)", "checked_index(x: Int) -> Int fails Outside uses { Trace }")
                    .replace("current() -> Int", "current() -> Int uses { Trace }")
                    .replace("emit() uses", "emit() -> () uses")
                    .replace("pub fn limit()", "pub fn limit() -> Int"))
        for _ in range(2):
            fixed = invoke("lint", "--fix")
            require(fixed.returncode == 0 and src.read_bytes() == expected.encode(), str(fixed))
        final = invoke("lint")
        require(final.returncode == 0 and not final.stdout and not final.stderr, str(final))
        print("W3003: four warning spans, exact edits and idempotent lint --fix", flush=True)


def named_supply(src, report):
    original = (TESTS / "named.emel").read_text()
    src.write_text(original)
    require(report(True) == [], "named effect or handler rejected")
    for before, after, code, line, column in [
        ("with Tasks() {", "with Tasks {", "E4108", 12, 8),
        ("with tasks = Tasks() {", "with tasks = Tasks {", "E4301", 16, 7),
    ]:
        require(original.count(before) == 1, "unexpected supply fixture")
        src.write_text(original.replace(before, after))
        errors = report(False)
        require(len(errors) == 1 and errors[0]["code"] == code and errors[0]["severity"] == "error"
                and errors[0]["location"]["start"] == {"line": line, "column": column}, str(errors))
    print("Tasks: named binding, named opening, E4108 on unnamed item, E4301 on missing effect", flush=True)


def verify():
    annotations()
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
                and duplicate[0]["code"] == "E2308"
                and duplicate[0]["location"] == {"path": str(config), "start": None, "end": None}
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
        binding_errors(src, report)
        named_supply(src, report)
        print("check vs compiler check: E2308 on Pome.toml, W1401, E4108 and three controls", flush=True)
