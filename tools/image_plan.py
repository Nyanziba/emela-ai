"""Choose positional Grid calls using named dimensions and optional input/output examples."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import axes
import catalog
import forms
import grade
import verify
import vocabulary

INT = forms.Type("Int")
ARRAY = forms.Type("Array", (INT,))
PAIR = forms.Type("tuple", (INT, INT))


class UnknownRoles(ValueError):
    """The expression cannot be narrowed using the opt-in image convention."""


def signatures(emela):
    grid = catalog.Pome.open(catalog.ROOT / "grid")
    _, rows, _ = catalog.catalog(emela, [grid])
    return {
        row["name"]: row["signature"]
        for row in rows
        if row["kind"] == "fn" and row["name"].startswith("Grid.")
    }


def role_map(spec):
    """Extend the convention only with explicit, non-conflicting variable names."""
    mapping = dict(axes.ROLE)
    if spec is None:
        return mapping
    assigned = set()
    for part in spec.split(","):
        slot, _, name = part.strip().partition("=")
        role = axes.ROLE.get(slot)
        if (
            not role
            or role in assigned
            or name in mapping
            or name == "expect"
            or not re.fullmatch("[a-z][a-z0-9_]{0,39}", name)
        ):
            raise ValueError("役割の別名を重複なく h=ny,w=nx,x=u,y=v,i=k の形で指定してください。")
        mapping[name] = role
        assigned.add(role)
    return mapping


def choices(sigs, parameters, returns, roles=axes.ROLE):
    """Generate from named slots, following an index through up to one outer call."""
    inputs = forms.parameters(parameters)
    slots = {}
    for key, ty in inputs.items():
        role = roles.get(key) if ty == INT else "cells" if ty == ARRAY else None
        if not role or role in slots or key in roles and ty != INT or len(key) > 40:
            raise UnknownRoles(f"座標の役割が重複または不明です。変数 {key} を確認してください。")
        slots[role] = key
    if not {"rows", "cols"} <= slots.keys() or forms.parse(returns) not in (INT, PAIR):
        raise ValueError("高さ・幅と、結果の型 Int または (Int, Int) を指定してください。")
    signature_map = {"Grid." + k: sigs["Grid." + k] for k in axes.SLOTS}
    schema = forms.schema(signature_map, parameters, returns)
    pattern = re.compile(schema["properties"]["expr"]["pattern"])
    found = []
    for fn, needed in axes.SLOTS.items():
        if set(needed) != set(slots):
            continue
        inner = forms.call("Grid." + fn, [slots[k] for k in needed])
        if pattern.fullmatch(inner):
            found.append(inner)
        if fn not in {"offset", "transpose_index"}:
            continue
        shape = (slots["rows"], slots["cols"])
        if fn == "transpose_index":
            shape = shape[::-1]
        for outer, target in axes.SLOTS.items():
            if target == ("rows", "cols", "index"):
                expr = forms.call("Grid." + outer, [*shape, inner])
                if pattern.fullmatch(expr):
                    found.append(expr)
    return found


def integer(n):
    if type(n) is not int or not -(2**31) <= n < 2**31:
        raise ValueError("符号付き 32 ビットの整数が必要です。")
    return str(n)


def input_case(raw, order=None):
    def fields(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("例に同じキーが複数あります。")
        return result

    if len(raw) > 16384:
        raise ValueError("例は 16,384 文字以内です。")
    item = json.loads(raw, object_pairs_hook=fields)
    if not isinstance(item, dict) or "expect" not in item:
        raise ValueError("変数と expect を含む JSON オブジェクトを指定してください。")
    expected = item.pop("expect")
    if isinstance(expected, list) and len(expected) == 2:
        returns = "(Int, Int)"
        value = "(" + ", ".join(map(integer, expected)) + ")"
    else:
        returns = "Int"
        value = integer(expected)
    params, arguments = [], []
    if order is not None and set(order) != item.keys():
        raise ValueError("全ての例の変数名を揃えてください。")
    for key in sorted(item) if order is None else order:
        n = item[key]
        if not re.fullmatch("[a-z][a-z0-9_]{0,39}", key):
            raise ValueError("変数名が不正です。")
        if isinstance(n, list):
            if len(n) > 512:
                raise ValueError("配列の例は 512 個までです。")
            params.append(key + ": Array[Int]")
            arguments.append("Array.from_list([" + ",".join(map(integer, n)) + "])")
        else:
            params.append(key + ": Int")
            arguments.append(integer(n))
    return ", ".join(params), returns, [", ".join(arguments), value]


def select(emela, sigs, examples, roles=axes.ROLE):
    """Only validated examples reach the compiler. No caller-supplied program text is run."""
    if not 1 <= len(examples) <= 8:
        raise ValueError("1〜8 個の例を指定してください。")
    params, returns, first = input_case(examples[0])
    cases = [first]
    for raw in examples[1:]:
        names, expected, check = input_case(raw)
        if (names, expected) != (params, returns):
            raise ValueError("全ての例で変数名と型を揃えてください。")
        cases.append(check)
    task = {"parameters": params, "type": returns, "cases": cases, "groups": ["grid"]}
    proposed = choices(sigs, task["parameters"], task["type"], roles)
    kept = []
    for expr in proposed:
        result = grade.grade(task, expr, emela)
        if result["outcome"] == "pass":
            kept.append(expr)
        elif result["outcome"] in {"format", "compile"}:
            raise ValueError(result["feedback"])
    return kept, len(proposed)


def probe(emela, sigs, parameters, returns, options, roles):
    """Recheck both branches of ExampleProof.probe_distinguishes on the actual candidates."""
    if len(options) < 2:
        return []
    point = {"rows": 2, "cols": 3, "row": 1, "col": 0, "index": 3}
    values = {name: point[roles[name]] for name in forms.parameters(parameters)}
    expectations = ([1, 0], [0, 1]) if forms.parse(returns) == PAIR else (3, 1)
    witnesses = {}
    for expected in expectations:
        example = {**values, "expect": expected}
        matched, _ = select(emela, sigs, [json.dumps(example)], roles)
        if len(matched) == 1:
            witnesses[matched[0]] = example
    if set(witnesses) != set(options):
        raise ValueError("追加例で候補の違いを確認できません。Grid の実装を確認してください。")
    return [{"expr": expr, "example": witnesses[expr]} for expr in options]


def checked_function(emela, sigs, name, candidate, parameters, returns, examples):
    """Resolve all called signatures and check the resulting module as a consumer."""
    if not re.fullmatch("[a-z][a-z0-9_]{0,39}", name):
        raise ValueError("関数名は英小文字で始まる 40 文字以内の識別子にしてください。")
    order = None
    if examples:
        order = [key for key in json.loads(examples[0]) if key != "expect"]
        parameters, returns, _ = input_case(examples[0], order)
    variables = forms.parameters(parameters)
    declared = {INT: "Int", ARRAY: "Array[Int]", PAIR: "(Int, Int)"}
    inputs = ", ".join(f"{key}: {declared[ty]}" for key, ty in variables.items())
    output = declared[forms.parse(returns)]
    errors = []
    for fn in re.findall(r"Grid\.[a-z_]+", candidate):
        for error in sigs[fn].partition(" fails ")[2].split("|"):
            error = error.strip()
            if error and not re.fullmatch("[A-Z][A-Za-z0-9]*", error):
                raise ValueError(f"未対応のエラー形式 {error}")
            if error and error not in errors:
                errors.append(error)
    imports = ["import Grid" + (".{" + ", ".join(errors) + "}" if errors else "")]
    if ARRAY in variables.values():
        imports.append("import Std.Array.{Array}")
    fails = " fails " + " | ".join(errors) if errors else ""
    lines = [*imports, "", f"pub fn {name}({inputs}) -> {output}{fails} {{", "  " + candidate, "}"]
    if examples:
        lines.extend(["", "@test", f"fn test_{name}() {{"])
        for raw in examples:
            arguments, expected = input_case(raw, order)[2]
            lines.append(f"  assert {name}({arguments}) == {expected}")
        lines.append("}")
    catalog.TARGET.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=catalog.TARGET) as tmp:
        folder = Path(tmp)
        catalog.prepare_consumer(folder, [catalog.Pome.open(catalog.ROOT / "grid")])
        src = folder / "src/lib.emel"
        src.write_text("\n".join(lines) + "\n", encoding="utf-8")
        catalog.output([emela, "fmt"], folder)
        catalog.output([emela, "check"], folder)
        if examples and verify.test(emela, folder, "js") != 1:
            raise ValueError("生成した関数の実行例が見つかりません。")
        return src.read_text(encoding="utf-8")


def main(argv=None):
    cli = argparse.ArgumentParser(prog="./api image-plan", description=__doc__)
    source = cli.add_mutually_exclusive_group(required=True)
    source.add_argument("--params", help="Emela input declarations, e.g. h: Int, w: Int, i: Int")
    source.add_argument(
        "--example", action="append", help='JSON e.g. {"h":2,"w":3,"i":4,"expect":3}'
    )
    cli.add_argument("--returns", help="Int or (Int, Int)")
    cli.add_argument("--roles", help="extra variable names, e.g. h=ny,w=nx,x=u,y=v,i=k")
    output = cli.add_mutually_exclusive_group()
    output.add_argument(
        "--probe",
        action="store_true",
        help="test and show an example that distinguishes ambiguous calls",
    )
    output.add_argument(
        "--function",
        metavar="NAME",
        help="emit a checked public function, imports, declared failures and any supplied examples",
    )
    cli.add_argument("--json", action="store_true")
    args = cli.parse_args(argv)
    if (args.params is None) != (args.returns is None):
        cli.error("Use --params with --returns, or one or more --example arguments")
    try:
        emela = catalog.compiler()
        sigs = signatures(emela)
        roles = role_map(args.roles)
        if args.example:
            options, checked = select(emela, sigs, args.example, roles)
        else:
            options, checked = choices(sigs, args.params, args.returns, roles), 0
        witnesses = []
        if args.probe and len(options) > 1:
            params, returns = args.params, args.returns
            if args.example:
                order = [k for k in json.loads(args.example[0]) if k != "expect"]
                params, returns, _ = input_case(args.example[0], order)
            witnesses = probe(emela, sigs, params, returns, options, roles)
        module = None
        if args.function is not None:
            if len(options) != 1:
                raise ValueError(
                    "式を 1 件に絞れません。例を確認し、複数候補なら --probe で違いを調べてください。"
                )
            module = checked_function(
                emela, sigs, args.function, options[0], args.params, args.returns, args.example
            )
        if args.json:
            item = {
                "candidate": options[0] if len(options) == 1 else None,
                "choices": options,
                "tested": checked,
            }
            if args.probe:
                item["probe"] = witnesses
            if module is not None:
                item["module"] = module
            if len(options) > 1:
                item["schema"] = {
                    **vocabulary.ANSWER_SCHEMA,
                    "properties": {"expr": {"type": "string", "enum": options}},
                }
            print(json.dumps(item, ensure_ascii=False, separators=(",", ":")))
        elif module is not None:
            print(module, end="")
        elif witnesses:
            for entry in witnesses:
                print(entry["expr"], json.dumps(entry["example"], separators=(",", ":")))
        elif options:
            print("\n".join(options))
        else:
            print("条件に合う Grid の式がありません。", file=sys.stderr)
        return 0 if options else 1
    except (OSError, ValueError, TypeError, RuntimeError, KeyError, RecursionError) as exc:
        if args.json:
            print(json.dumps({"status": "unknown", "reason": str(exc)}, ensure_ascii=False))
        else:
            print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
