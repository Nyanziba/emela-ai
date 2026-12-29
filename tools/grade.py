"""Compile a bounded Emela expression and grade public and held-out examples separately."""

from __future__ import annotations

import ast
import json
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import catalog
import diagnostics

TASKS = catalog.ROOT / "bench/tasks.json"
SUITES = {
    "core": TASKS,
    "images": TASKS.parent / "images/tasks.json",
    "updates": TASKS.parent / "updates/tasks.json",
}
GROUPS = {
    "segments": ("Data", "chunk_ranges chunks slice_exact windows zip_exact"),
    "cuts": ("Data", "split_at_cuts"),
    "groups": ("Data", "count_by counts group_by unique unique_by"),
    "lines": ("Data.JsonLines", "decode encode parse to_string"),
    "grid": ("Grid", "get offset position row_range size transpose_index"),
}
HELPERS = {"String.length", "Map.to_list", "List.length"}
IMPORTS = """import Data.{InvalidSize, InvalidLength, InvalidRange, LengthMismatch}
import Data.JsonLines.{LineSyntax, LineDecode}
import Grid.{InvalidShape, InvalidCell, InvalidIndex, InvalidRow, WrongLength}
import Std.Array.{Array}
import Std.Dynamic.{Dynamic, Null, Text, Bool}
import Std.Map
"""


def int_literal(value):
    """Render checked JSON integers in the syntax supported by every tested Emela."""
    if type(value) is not int or not -(2**31) <= value < 2**31:
        raise ValueError("符号付き 32 ビットの整数が必要です。")
    # The positive literal in -2147483648 is checked before applying unary minus (E3004).
    return "(-2147483647 - 1)" if value == -(2**31) else str(value)


def load(suite="core"):
    tasks = json.loads(SUITES[suite].read_text(encoding="utf-8"))
    if not tasks or len({t["id"] for t in tasks}) != len(tasks):
        raise ValueError("Expected uniquely named tasks")
    for task in tasks:
        if len(task["cases"]) < 2 or task["cases"][0][1].startswith("!"):
            raise ValueError(f"Need a public and at least one hidden check for {task['id']}")
    return tasks


def pool(task):
    return sorted(
        {
            module + "." + fn
            for group in task["groups"]
            for module, names in (GROUPS[group],)
            for fn in names.split()
        }
    )


def expression(task, raw):
    """Never evaluate or splice arbitrary model text. Rebuild only variable/call nodes."""
    code = raw.strip()
    block = re.fullmatch(r"```[A-Za-z0-9_+-]*[ \t]*\r?\n(.*?)\r?\n```", code, re.DOTALL)
    if block:
        code = block[1].strip()
    # Ignore a redundant answer wrapper only when its declared arguments match.
    wrapper = re.fullmatch(
        r"fn\s+answer\s*\(([^()]*)\)\s*(?:->\s*([A-Za-z0-9_,\[\] ()]+))?\s*\{([^{}]+)\}", code
    )
    if (
        wrapper
        and wrapper[1].split() == task["parameters"].split()
        and (not wrapper[2] or wrapper[2].split() == task["type"].split())
    ):
        code = wrapper[3].strip()
    if len(code) > 300 or not re.fullmatch(r"[A-Za-z0-9_.,() \t]+", code):
        raise ValueError("Use a single expression with variables and qualified calls only.")
    try:
        node = ast.parse(code, mode="eval").body
    except (SyntaxError, ValueError) as exc:
        raise ValueError("Expected one expression such as Module.fn(xs, n).") from exc
    variables = {x.split(":")[0].strip() for x in task["parameters"].split(",")}
    allowed = {".".join(k.split(".")[-2:]) for k in pool(task)} | HELPERS
    calls = 0

    def rebuild(part):
        nonlocal calls
        if isinstance(part, ast.Name) and part.id in variables:
            return part.id
        if isinstance(part, ast.Attribute) and isinstance(part.value, ast.Name):
            name = part.value.id + "." + part.attr
            if name in allowed:
                return name
            raise ValueError("Unknown or disallowed function " + name[:60])
        if (
            isinstance(part, ast.Call)
            and isinstance(part.func, ast.Attribute)
            and not part.keywords
        ):
            calls += 1
            if calls > 5:
                raise ValueError("Use at most five calls.")
            fn = rebuild(part.func)
            return fn + "(" + ", ".join(rebuild(arg) for arg in part.args) + ")"
        raise ValueError("Only parameter names and qualified calls are permitted.")

    return rebuild(node)


def source(task, expr, public_only, *, suffix=""):
    name = "answer" + suffix
    assertions = []
    for args, wanted in task["cases"][:1] if public_only else task["cases"]:
        if wanted.startswith("!"):
            assertions.append(
                "  failed = {\n    " + name + "(" + args + ")\n    False\n"
                "  } escape { " + wanted[1:] + " -> True }\n  assert failed"
            )
        else:
            assertions.append(f"  assert {name}({args}) == {wanted}")
    return (
        IMPORTS + "\nfn " + name + "(" + task["parameters"] + ") {\n"
        "  value: " + task["type"] + " = " + expr + "\n  value\n}\n\n"
        "@test\nfn grade" + suffix + "() {\n" + "\n".join(assertions) + "\n}\n"
    )


def execute(emela, folder, text):
    (folder / "test/answer.emel").write_text(text, encoding="utf-8")
    result = subprocess.run(
        [emela, "test", "--target", "js", "--reporter", "agent"],
        cwd=folder,
        stdin=subprocess.DEVNULL,
        check=False,
        timeout=25,
        capture_output=True,
        encoding="utf-8",
    )
    out = result.stdout + "\n" + result.stderr
    if not result.returncode:
        if "test result: ok. 1 passed; 0 failed; 0 filtered out" not in out:
            raise RuntimeError(f"Unexpected test output: {out[:480]}")
        return "pass", ""
    failed_test = "test result: FAILED" in out or "1 failed" in out
    messages = [d for d in diagnostics.from_text(out) if d["severity"] == "error"]
    if messages:
        d = messages[0]
        # The test runner also writes "error:" when an uncaught Emela failure reaches @test.
        feedback = " ".join([d["code"] or "", d["message"], *d["notes"]])[:240]
        return ("example" if failed_test else "compile"), feedback
    if re.search(r"error\[E[0-9]+\]", out):
        first = re.search(r"error\[E[0-9]+\][^\n]*", out).group()
        return "compile", first[:240]
    if failed_test:
        return "example", "The public example returned an incorrect value or failed."
    raise RuntimeError(f"Compiler or test runner failed outside a test: {out[:650]}")


def grade(task, raw, emela):
    try:
        code = expression(task, raw)
    except ValueError as err:
        return {"outcome": "format", "feedback": str(err)}
    catalog.TARGET.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=catalog.TARGET) as tmp:
        folder = Path(tmp)
        catalog.prepare_consumer(folder, catalog.select())
        (folder / "src/lib.emel").touch()
        (folder / "test").mkdir()
        kind, feedback = execute(emela, folder, source(task, code, True))
        if kind != "pass":
            return {"outcome": kind, "feedback": feedback, "code": code}
        # Do not disclose a hidden input, expected value or diagnostic to the model.
        kind, _ = execute(emela, folder, source(task, code, False))
        return {"outcome": "pass" if kind == "pass" else "hidden", "code": code}


def references(emela, tasks):
    for task in tasks:
        result = grade(task, task["reference"], emela)
        if result["outcome"] != "pass":
            raise ValueError(f"{task['id']} reference failed: {result}")
    return sum(len(t["cases"]) for t in tasks)
