"""Inspect one positional Grid expression under an explicit image coordinate convention."""

from __future__ import annotations

import ast
import json
import re
import sys
from dataclasses import dataclass

ROLES = {
    "rows": ("height", "h", "rows"),
    "cols": ("width", "w", "cols"),
    "row": ("y", "row"),
    "col": ("x", "col"),
    "index": ("i", "idx", "index", "source", "flat"),
}
ROLE = {name: role for role, names in ROLES.items() for name in names}
SLOTS = {
    "size": ("rows", "cols"),
    "row_range": ("rows", "cols", "row"),
    "offset": ("rows", "cols", "row", "col"),
    "get": ("cells", "rows", "cols", "row", "col"),
    "position": ("rows", "cols", "index"),
    "transpose_index": ("rows", "cols", "index"),
}
CONVENTION = "x は列、y は行。元の表は高さ、幅の順。転置した添字には逆順の寸法を使う。"


@dataclass(frozen=True)
class Call:
    original: str
    candidate: str
    # Only offset and transpose_index produce an index for another call.
    shape: tuple[str, str] | None


def inspect_call(node, depth=1):
    if (
        depth > 5
        or not isinstance(node, ast.Call)
        or node.keywords
        or not isinstance(node.func, ast.Attribute)
        or not isinstance(node.func.value, ast.Name)
        or node.func.value.id != "Grid"
        or node.func.attr not in SLOTS
    ):
        raise ValueError("Grid の位置引数の呼び出しだけを指定してください。最大 5 回です。")
    name = node.func.attr
    slots = SLOTS[name]
    if len(node.args) != len(slots):
        raise ValueError(f"Grid.{name} は {len(slots)} 引数です。")
    before, values = [], {}
    child_shape = None
    for slot, arg in zip(slots, node.args, strict=True):
        if isinstance(arg, ast.Name) and re.fullmatch(r"[a-z][a-z0-9_]*", arg.id):
            role = ROLE.get(arg.id)
            if slot == "cells" and role is None:
                role = "cells"
            if not role:
                raise ValueError(
                    f"{arg.id} の役割が不明です。高さ h、幅 w、行 y、列 x、添字 i を使えます。"
                )
            before.append(arg.id)
            value = arg.id
        elif isinstance(arg, ast.Call) and "index" in slots:
            inner = inspect_call(arg, depth + 1)
            if not inner.shape:
                raise ValueError("内側の呼び出しが添字を返しません。")
            child_shape = inner.shape
            role = "index"
            value = inner.candidate
            before.append(inner.original)
        else:
            raise ValueError("変数名または添字を返す Grid の式を使ってください。")
        if role not in slots or role in values:
            raise ValueError(
                f"{role} が重複または対象外です。必要な引数は {', '.join(slots)} です。"
            )
        values[role] = value
    source = values["rows"], values["cols"]
    if child_shape:
        if set(child_shape) != set(source):
            raise ValueError("内側と外側で同じ高さと幅の変数名を使ってください。")
        values["rows"], values["cols"] = child_shape
    result = None
    if name == "offset":
        result = source
    elif name == "transpose_index":
        result = values["cols"], values["rows"]
    return Call(
        f"Grid.{name}({', '.join(before)})",
        f"Grid.{name}({', '.join(values[slot] for slot in slots)})",
        result,
    )


def inspect(text: str) -> Call:
    text = text.strip()
    if len(text) > 300 or not re.fullmatch(r"[A-Za-z0-9_.,() \t]+", text):
        raise ValueError("300 文字以内で Grid の式を 1 つ指定してください。")
    try:
        node = ast.parse(text, mode="eval").body
    except (SyntaxError, ValueError) as exc:
        raise ValueError("Grid の呼び出しを解析できません。") from exc
    return inspect_call(node)


def report(text, as_json):
    try:
        result = inspect(text)
    except ValueError as exc:
        if as_json:
            print(json.dumps({"status": "unknown", "reason": str(exc)}, ensure_ascii=False))
        else:
            print(str(exc), file=sys.stderr)
        return 2
    changed = result.original != result.candidate
    if as_json:
        value = {
            "status": "suggestion" if changed else "aligned",
            "candidate": result.candidate,
            "convention": CONVENTION,
        }
        print(json.dumps(value, ensure_ascii=False, separators=(",", ":")))
    elif changed:
        print(result.candidate)
        print(CONVENTION, file=sys.stderr)
    else:
        print("OK · " + result.candidate)
    return int(changed)
