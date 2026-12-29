"""Resolve fixed widths versus cut positions using small, typed public examples."""

from __future__ import annotations

import argparse
import ast
import http.client
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import catalog
import certificate
import evidence
import forms
import grade
import proofdocs

RANGES = "List[(Int, Int)]"
NAMES = {"Data.split_at_cuts", "Data.chunk_ranges", "Data.chunks", "Data.windows", "List.length"}
RULES = {"choose_iff", "choose_intended", "choose_abstains", "calls_saved"}


def verified(version):
    """Check the archived Lean model and compiler-specific comparisons before selecting."""
    manifest = certificate.checked_manifest()
    app = catalog.Pome.open(catalog.ROOT / "examples")
    state, versions = proofdocs.verified(app)
    if version not in versions or any("ExampleProof." + r not in state["theorems"] for r in RULES):
        raise ValueError(f"Unverified example selection on {version}")
    data = catalog.Pome.open(catalog.ROOT / "data")
    state, versions = proofdocs.verified(data)
    if version not in versions:
        raise ValueError(f"No full Data comparison on {version}")
    cards = catalog.read_cards(data.cards_file)
    run = state["runs"][version]
    for key in sorted(NAMES - {"List.length"}):
        if (
            not cards[key]["proofs"]
            or not run["counterexamples"].get(key.removeprefix("Data."))
            or not evidence.describe(data, version, key, cards[key])["checked"]
        ):
            raise ValueError(f"Missing proof or comparison for {key} on {version}")
    return manifest


def signatures(emela):
    _, rows, _ = catalog.catalog(str(emela), catalog.select())
    sigs = {r["name"]: r["signature"] for r in rows if r["name"] in NAMES and r["kind"] == "fn"}
    if sigs.keys() != NAMES:
        raise ValueError("Missing split APIs. Check the installed compiler and local Data package.")
    return sigs


def unique(pairs):
    data = dict(pairs)
    if len(pairs) != len(data):
        raise ValueError("例に同じキーが複数あります。")
    return data


def sample(raw):
    if len(raw) > 16384:
        raise ValueError("例は 16,384 文字以内です。")
    item = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(item, dict) or len(item) != 3 or "expect" not in item:
        raise ValueError(
            "Int と List[Int] の引数を 1 個ずつ、期待する区間列か個数を expect に指定してください。"
        )
    expected = item.pop("expect")
    if not all(re.fullmatch("[a-z][a-z0-9_]{0,39}", key) for key in item):
        raise ValueError("変数名は英小文字で始まる 40 文字以内の識別子にしてください。")
    ints = [name for name, v in item.items() if type(v) is int]
    lists = [name for name, v in item.items() if isinstance(v, list)]
    if len(ints) != 1 or len(lists) != 1:
        raise ValueError("Int と List[Int] が 1 個ずつ必要です。")
    n, xs = ints[0], lists[0]
    # Also try fixed-width calls, so the work may be proportional to the scalar input.
    if not 0 <= item[n] <= 1024 or len(item[xs]) > 64:
        raise ValueError("候補の実行には 0〜1024 の整数と 64 個までのリストを使ってください。")
    args = grade.int_literal(item[n]) + ", [" + ", ".join(map(grade.int_literal, item[xs])) + "]"
    if type(expected) is int:
        return (n, xs, "Int"), [args, grade.int_literal(expected)]
    if not isinstance(expected, list) or any(not isinstance(p, list) or len(p) != 2 for p in expected):
        raise ValueError("expect には [[開始, 終了], ...] または個数を指定してください。")
    values = ", ".join(f"({grade.int_literal(a)}, {grade.int_literal(b)})" for a, b in expected)
    return (n, xs, RANGES), [args, "[" + values + "]"]


def example_task(examples):
    if not 1 <= len(examples) <= 8:
        raise ValueError("1〜8 個の例を指定してください。")
    parsed = [sample(raw) for raw in examples]
    roles, _ = parsed[0]
    if any(key != roles for key, _ in parsed):
        raise ValueError("全ての例で引数名と型を揃えてください。")
    n, xs, returns = roles
    return {
        "parameters": f"{n}: Int, {xs}: List[Int]",
        "type": returns,
        "cases": [case for _, case in parsed],
        "groups": ["segments", "cuts"],
    }


def outcomes(proc, count):
    """Require one outcome per expression. Compilation and runner errors must not become misses."""
    rows = re.findall(r"^test Answer\.grade_(\d+) \.\.\. (ok|FAILED)$", proc.stdout, re.MULTILINE)
    passed = {int(i) for i, status in rows if status == "ok"}
    failed = count - len(passed)
    summary = f"test result: {'FAILED' if failed else 'ok'}. {len(passed)} passed; {failed} failed; 0 filtered out"
    if (
        len(rows) != count
        or {i for i, _ in rows} != {str(i) for i in range(count)}
        or proc.returncode != int(bool(failed))
        or proc.stdout.splitlines().count(summary) != 1
    ):
        raise RuntimeError(f"Incomplete candidate tests: {proc.stdout[:480]}")
    return passed


def select_many(emela, sigs, batches):
    """Compile independent public tests together. Only validated literals reach Emela."""
    candidates, tests = [], []
    for examples in batches:
        task = example_task(examples)
        options = forms.forms(sigs, task["parameters"], task["type"])
        group = {}
        for expr in options:
            code = grade.expression(task, expr)
            index = len(tests)
            group[index] = code
            text = grade.source(task, code, False, suffix=f"_{index}")
            tests.append(text.removeprefix(grade.IMPORTS))
        candidates.append(group)
    if not tests:
        return [decision([], 0) for _ in candidates]
    catalog.TARGET.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=catalog.TARGET) as tmp:
        folder = Path(tmp)
        catalog.prepare_consumer(folder, catalog.select())
        (folder / "src/lib.emel").touch()
        (folder / "test").mkdir()
        (folder / "test/answer.emel").write_text(grade.IMPORTS + "".join(tests), encoding="utf-8")
        proc = subprocess.run(
            [emela, "test", "--target", "js", "--reporter", "plain"],
            cwd=folder,
            check=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            timeout=90,
        )
        passed = outcomes(proc, len(tests))
    return [
        decision([expr for i, expr in group.items() if i in passed], len(group)) for group in candidates
    ]


def decision(kept, tested):
    return {"candidate": kept[0] if len(kept) == 1 else None, "choices": kept, "tested": tested}


def select(emela, sigs, examples):
    return select_many(emela, sigs, [examples])[0]


def probe(emela, sigs, first, choices):
    """Recheck ExampleProof.cut_probe_distinguishes, including which outputs are unique."""
    if len(choices) < 2:
        return []
    (n, xs, returns), _ = sample(first)
    values = [2, 1, 0] if returns == "Int" else [[[0, 2], [2, 3]], [[0, 1], [1, 2], [2, 3]], [[0, 1]]]
    witnesses = {}
    examples = [{n: 3, xs: [2], "expect": value} for value in values]
    results = select_many(emela, sigs, [[json.dumps(ex)] for ex in examples])
    for example, result in zip(examples, results, strict=True):
        matched = result["candidate"]
        if matched:
            witnesses[matched] = example
    if not set(choices) <= witnesses.keys():
        raise ValueError("追加例で候補を区別できません。現在の実装を確認してください。")
    return [{"expr": expr, "example": witnesses[expr]} for expr in choices]


def public_example(task):
    """Only this projection, never a reference or hidden case, goes to the selector."""
    params = forms.parameters(task["parameters"])
    if (
        len(params) != 2
        or set(params.values()) != {forms.parse("Int"), forms.parse("List[Int]")}
        or task["type"] not in ("Int", RANGES)
        or not {"cuts", "segments"} <= set(task["groups"])
    ):
        return None
    args, expected = task["cases"][0]
    public = dict(zip(params, ast.literal_eval(args), strict=True), expect=ast.literal_eval(expected))
    return json.dumps(public)


def decisions(emela, tasks):
    sigs = signatures(emela)
    examples = {t["id"]: [ex] for t in tasks if (ex := public_example(t)) is not None}
    results = select_many(emela, sigs, examples.values())
    return dict(zip(examples, results, strict=True))


def ask_local(emela, args, result):
    """Only break ties. Never accept an expression outside the actual passing set."""
    result.update(calls=0, input=0, output=0)
    if len(result["choices"]) < 2:
        return
    import evaluate

    task = dict(example_task(args.example), id="split", goal=args.ask_local)
    _, rows, _ = catalog.catalog(str(emela), catalog.select())
    types = {r["name"]: r["signature"] for r in rows if r["kind"] == "fn"}
    dialog = evaluate.messages(task, "example-plan", {"types": types}, structured=True, concise=True)
    options = SimpleNamespace(
        port=args.port, model=args.model, seed=42, guided=True, structured=True, stop=None
    )
    evaluate.local_model(args.port, args.model)
    reply = evaluate.chat(options, dialog, task, types)
    result.update(calls=1, input=reply["input"], output=reply["output"], model=args.model)
    candidate = evaluate.extract_answer(reply["raw"], True)
    if candidate in result["choices"]:
        result["candidate"] = candidate


def assess(emela, tasks):
    """Select on the first public case only. Grade a single choice on held-out cases afterwards."""
    selected = decisions(emela, tasks)
    result = {"eligible": [], "passed": [], "failed": [], "ambiguous": {}, "no_match": []}
    for task in tasks:
        key = task["id"]
        if key not in selected:
            continue
        result["eligible"].append(key)
        choice = selected[key]
        if not choice["choices"]:
            result["no_match"].append(key)
        elif choice["candidate"] is None:
            result["ambiguous"][key] = choice["choices"]
        else:
            correct = grade.grade(task, choice["candidate"], emela)["outcome"] == "pass"
            result["passed" if correct else "failed"].append(key)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--example", required=True, action="append", help="JSON with one Int, one List[Int] and expect"
    )
    parser.add_argument("--probe", action="store_true", help="test a distinguishing input on Emela")
    parser.add_argument(
        "--verified", action="store_true", help="require current Lean and 3-target evidence"
    )
    parser.add_argument(
        "--ask-local", metavar="GOAL", help="use a local model only to break a tie (implies --verified)"
    )
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--model", default="qwen2.5-coder:3b")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.ask_local is not None:
        if not args.ask_local.strip() or len(args.ask_local) > 2048 or not 1 <= args.port <= 65535:
            parser.error("Use a nonempty goal up to 2048 characters and a valid local port")
        args.verified = True
    try:
        emela = catalog.compiler()
        if args.verified:
            version = catalog.output([emela, "--version"]).strip()
            manifest = verified(version)
        sigs = signatures(emela)
        result = select(emela, sigs, args.example)
        if args.verified:
            result["evidence"] = {"compiler": version, "manifest": manifest}
        if args.ask_local:
            ask_local(emela, args, result)
        if args.probe:
            result["probe"] = probe(emela, sigs, args.example[0], result["choices"])
        if args.json:
            print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
        elif result["candidate"]:
            print(result["candidate"])
        elif not result["choices"]:
            print("一致する候補がありません。引数と期待値を確認してください。", file=sys.stderr)
        elif args.probe:
            for row in result["probe"]:
                print(row["expr"], "→", json.dumps(row["example"], separators=(",", ":")))
        else:
            print("\n".join(result["choices"]))
            print("--probe で違いの出る入力を確認できます。")
        if args.ask_local:
            return 0 if result["candidate"] else 1
        return 0 if result["choices"] else 1
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        RuntimeError,
        RecursionError,
        http.client.HTTPException,
        subprocess.SubprocessError,
    ) as exc:
        if args.json:
            print(json.dumps({"status": "unknown", "reason": str(exc)}, ensure_ascii=False))
        else:
            print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
