"""Resolve fixed widths versus cut positions using small, typed public examples."""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import catalog
import forms
import grade

RANGES = "List[(Int, Int)]"
NAMES = {"Data.split_at_cuts", "Data.chunk_ranges", "Data.chunks", "Data.windows", "List.length"}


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


def select(emela, sigs, examples):
    """Generate all candidates from the signatures. Only literals pass from JSON to Emela."""
    if not 1 <= len(examples) <= 8:
        raise ValueError("1〜8 個の例を指定してください。")
    parsed = [sample(raw) for raw in examples]
    roles, _ = parsed[0]
    if any(key != roles for key, _ in parsed):
        raise ValueError("全ての例で引数名と型を揃えてください。")
    n, xs, returns = roles
    params = f"{n}: Int, {xs}: List[Int]"
    task = {
        "parameters": params,
        "type": returns,
        "cases": [case for _, case in parsed],
        "groups": ["segments", "cuts"],
    }
    options = forms.forms(sigs, params, returns)
    kept = []
    catalog.TARGET.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=catalog.TARGET) as tmp:
        folder = Path(tmp)
        catalog.prepare_consumer(folder, catalog.select())
        (folder / "src/lib.emel").touch()
        (folder / "test").mkdir()
        for expr in options:
            code = grade.expression(task, expr)
            outcome, detail = grade.execute(emela, folder, grade.source(task, code, False))
            if outcome == "pass":
                kept.append(code)
            elif outcome != "example":
                raise ValueError(detail)
    return {"candidate": kept[0] if len(kept) == 1 else None, "choices": kept, "tested": len(options)}


def probe(emela, sigs, first, choices):
    """Recheck ExampleProof.cut_probe_distinguishes, including which outputs are unique."""
    if len(choices) < 2:
        return []
    (n, xs, returns), _ = sample(first)
    values = [2, 1, 0] if returns == "Int" else [[[0, 2], [2, 3]], [[0, 1], [1, 2], [2, 3]], [[0, 1]]]
    witnesses = {}
    for value in values:
        example = {n: 3, xs: [2], "expect": value}
        matched = select(emela, sigs, [json.dumps(example)])["candidate"]
        if matched:
            witnesses[matched] = example
    if not set(choices) <= witnesses.keys():
        raise ValueError("追加例で候補を区別できません。現在の実装を確認してください。")
    return [{"expr": expr, "example": witnesses[expr]} for expr in choices]


def assess(emela, tasks):
    """Select on the first public case only. Grade a single choice on held-out cases afterwards."""
    sigs = signatures(emela)
    result = {"eligible": [], "passed": [], "failed": [], "ambiguous": {}, "no_match": []}
    for task in tasks:
        params = forms.parameters(task["parameters"])
        if (
            len(params) != 2
            or set(params.values()) != {forms.parse("Int"), forms.parse("List[Int]")}
            or task["type"] not in ("Int", RANGES)
            or "cuts" not in task["groups"]
        ):
            continue
        key = task["id"]
        result["eligible"].append(key)
        args, expected = task["cases"][0]
        public = dict(zip(params, ast.literal_eval(args), strict=True), expect=ast.literal_eval(expected))
        choice = select(emela, sigs, [json.dumps(public)])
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
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        emela = catalog.compiler()
        sigs = signatures(emela)
        result = select(emela, sigs, args.example)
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
        return 0 if result["choices"] else 1
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        RuntimeError,
        RecursionError,
        subprocess.SubprocessError,
    ) as exc:
        if args.json:
            print(json.dumps({"status": "unknown", "reason": str(exc)}, ensure_ascii=False))
        else:
            print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
