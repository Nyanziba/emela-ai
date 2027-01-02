"""Look up qualified names or short task phrases, without sending source to a service."""

import argparse
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path
from tempfile import TemporaryDirectory

import axes
import catalog
import checker
import evidence
import forms
import verify
import vocabulary


def normalize(query):
    query = unicodedata.normalize("NFKC", query).casefold().strip()
    query = re.sub(r"^(?:python|rust|c\+\+|emela)\s+", "", query)
    return re.sub(r"[\W_]+", "", query)


def module_items(query, rows):
    modules = sorted({row["name"].rsplit(".", 1)[0] for row in rows})
    matching = [m for m in modules if query.casefold() == m.casefold()]
    if not matching:
        matching = [m for m in modules if query.casefold() == m.rsplit(".", 1)[-1].casefold()]
    if len(matching) != 1:
        return {}
    selected = matching[0]
    return {
        m: sorted({r["name"].rsplit(".", 1)[-1] for r in rows if r["name"].rsplit(".", 1)[0] == m})
        for m in modules
        if m == selected or m.startswith(selected + ".")
    }


def rank(query, rows, cards):
    term = normalize(query)
    if not term:
        return []
    results = []
    for row in rows:
        name = row["name"]
        parts = name.split(".")
        full, short, symbol = normalize(name), normalize(".".join(parts[-2:])), normalize(parts[-1])
        tags = [normalize(t) for t in cards.get(name, {}).get("tags", [])]
        if term == full or term == short:
            score = 5
        elif term == symbol:
            score = 4
        elif term in tags:
            score = 3
        elif len(term) > 1 and (term in full or any(term in t for t in tags)):
            score = 2
        elif any(len(t) >= 2 and t in term for t in tags):
            score = 1
        else:
            continue
        results.append((score, row))
    best = max((s for s, _ in results), default=0)
    return [row for score, row in results if score == best]


def hint(name, signature, note):
    """Preserve top-level parameter names even with generic and function arguments."""
    if not re.match(r"^(?:suspend )?fn ", signature) or "(" not in signature:
        return f"{name}  {signature}  {note}".rstrip()
    args, arg, level = [], "", 0
    for ch in signature.partition("(")[2]:
        if not level and ch in ",)":
            if arg.strip():
                args.append(arg.partition(":")[0].strip())
            if ch == ")":
                return f"{name}({', '.join(args)})  {note}".rstrip()
            arg = ""
        else:
            level += (ch in "([{") - (ch in ")]}")
            arg += ch
    return f"{name}  {signature}  {note}".rstrip()


def _split_top_level(text):
    parts = []
    buf = []
    paren = bracket = brace = 0
    for ch in text:
        if ch == "," and paren == 0 and bracket == 0 and brace == 0:
            parts.append("".join(buf))
            buf = []
            continue
        if ch == "(":
            paren += 1
        elif ch == ")":
            paren -= 1
        elif ch == "[":
            bracket += 1
        elif ch == "]":
            bracket -= 1
        elif ch == "{":
            brace += 1
        elif ch == "}":
            brace -= 1
        buf.append(ch)
    parts.append("".join(buf))
    return parts


def _read_balanced(text, start, open_ch, close_ch):
    if start >= len(text) or text[start] != open_ch:
        return None, start
    paren = bracket = brace = 0
    for idx in range(start, len(text)):
        ch = text[idx]
        if ch == "(":
            paren += 1
        elif ch == ")":
            paren -= 1
        elif ch == "[":
            bracket += 1
        elif ch == "]":
            bracket -= 1
        elif ch == "{":
            brace += 1
        elif ch == "}":
            brace -= 1
        if paren < 0 or bracket < 0 or brace < 0:
            return None, start
        if ch == close_ch and paren == 0 and bracket == 0 and brace == 0:
            return text[start + 1 : idx], idx + 1
    return None, start


def _strip_return_clauses(ret_text):
    paren = bracket = brace = 0
    n = len(ret_text)
    for i, ch in enumerate(ret_text):
        if ch == "(":
            paren += 1
        elif ch == ")":
            paren -= 1
        elif ch == "[":
            bracket += 1
        elif ch == "]":
            bracket -= 1
        elif ch == "{":
            brace += 1
        elif ch == "}":
            brace -= 1
        elif paren == 0 and bracket == 0 and brace == 0:
            if re.match(r"^(?:fails|uses)\b", ret_text[i:]) and (
                i == 0 or not (ret_text[i - 1].isalnum() or ret_text[i - 1] == "_")
            ):
                return ret_text[:i].strip()
    return ret_text.strip()


def generic_call_hint(entry, card):
    if entry.get("kind") not in {"fn", "suspend"}:
        return None
    sig = (entry.get("signature") or "").strip()
    head = re.match(r"^(?:suspend\s+)?fn\s+\w+\s*\[", sig)
    if not head:
        return None
    tparams_raw, pos = _read_balanced(sig, head.end() - 1, "[", "]")
    if tparams_raw is None:
        return None
    while pos < len(sig) and sig[pos].isspace():
        pos += 1
    if pos >= len(sig) or sig[pos] != "(":
        return None
    params_raw, after_params = _read_balanced(sig, pos, "(", ")")
    if params_raw is None:
        return None
    type_vars = [
        part.split(":", 1)[0].strip()
        for part in _split_top_level(tparams_raw)
        if part.strip()
    ]
    type_vars = [tp for tp in type_vars if tp]
    if not type_vars:
        return None
    if isinstance(card, dict) and card.get("call"):
        return card["call"]
    arg_names = []
    param_types = []
    if params_raw.strip():
        for param in _split_top_level(params_raw):
            if not param.strip():
                continue
            pname, sep, ptype = param.partition(":")
            arg_names.append(pname.strip())
            if sep:
                param_types.append(ptype.strip())
    param_types_text = ", ".join(param_types)
    tail = sig[after_params:].strip()
    if tail.startswith("->"):
        ret_type = _strip_return_clauses(tail[2:].strip()) or "()"
    else:
        ret_type = "()"
    parts = entry["name"].split(".")
    call_name = parts[-1] if parts[0] == "Prelude" else ".".join(parts[-2:])
    args_joined = ", ".join(arg_names)
    tvars_joined = ", ".join(type_vars)
    return_only = any(
        not re.search(rf"\b{re.escape(tp)}\b", param_types_text)
        and re.search(rf"\b{re.escape(tp)}\b", ret_type)
        for tp in type_vars
    )
    if return_only:
        return (
            f"res: {ret_type} = {call_name}({args_joined})  "
            f"# omit [{tvars_joined}]; replace type vars with concrete types"
        )
    return f"{call_name}({args_joined})  # omit [{tvars_joined}]"


def enrich(entry, card, args, version):
    item = {key: entry[key] for key in ("name", "kind", "signature", "flags")}
    if args.brief:
        item["imports"] = entry["imports"]
        if call_hint := generic_call_hint(entry, card):
            item["call"] = call_hint
        return item
    item["imports"] = catalog.recipe(entry, card)
    note = card.get("note")
    if not note:
        note = entry["doc"].split("\n\n")[0].replace("\n", " ")
        if len(note) > 155:
            note = note[:152] + "…"
    status = (
        evidence.describe(entry["pome"], version, entry["name"], card, args.proof)
        if card.get("proofs")
        else {}
    )
    if args.hint:
        value = hint(entry["name"], entry["signature"], note)
        if status and not status["checked"]:
            value += "  [" + status["proof"] + "]"
        return {"name": entry["name"], "hint": value}
    item["note"] = note
    for key in ("example", "failure", "edge"):
        if key in card:
            item[key] = card[key]
    if status:
        item.update(status)
        if args.usage and item["checked"]:
            del item["proof"]
    if args.full:
        item["doc"] = entry["doc"]
    if entry["kind"] == "effect method":
        item["capability"] = entry["owner"]
    if args.test and card.get("example"):
        item["test"] = catalog.example_source(entry, card)
    return item


def format_item(item, args):
    if args.hint:
        return item["hint"]
    if args.test:
        return item.get("test", "No executable example for " + item["name"]).rstrip()
    proof = " [" + item["proof"] + "]" if "proof" in item else ""
    lines = [item["name"] + proof, *item["imports"], item["signature"]]
    if item["flags"]:
        lines.append("Requires " + " ".join(item["flags"]))
    if args.brief and item.get("call"):
        lines.append("call: " + item["call"])
    if item.get("capability") and "<-" not in item.get("note", ""):
        lines.append(f"cap <- {item['capability']}")
    if item.get("note"):
        lines.append(item["note"])
    if item.get("example"):
        lines.append("assert " + item["example"])
    if item.get("failure"):
        expr, pattern = item["failure"]
        lines.append(f"{expr}  →  {pattern}")
    if item.get("edge"):
        lines.append("assert " + item["edge"])
    if args.full and item.get("doc"):
        lines.append(item["doc"])
    if args.proof:
        if item.get("theorems"):
            sections = " ".join(f"[{key}]" for key in item["based_on"])
            lines.append(f"{item['source']}  {sections}")
            lines.extend(f"{key}  {source}" for key, source in item["theorems"].items())
            lines.append(item["scope"])
            lines.append(f"spec {item['spec'][:7]} · 各対象で{item['compared']}件を照合")
            for fault in item.get("counterexamples", []):
                lines.append(
                    f"反例 ({fault['target']}) {fault['input']} → {fault['expected']}  誤実装では {fault['actual']}"
                )
        elif "proof" not in item:
            lines.append("この項目に登録されたLean定理はありません")
    return "\n".join(lines)


def plan(sigs, params, returns):
    """Resolve a single candidate or send just the callable names and argument order."""
    shapes = forms.forms(sigs, params, returns)
    if not shapes:
        raise ValueError("No compatible call shape. Widen the selection.")
    candidate = shapes[0] if len(shapes) == 1 and "{" not in shapes[0] else None
    names = set(re.findall(r"[A-Z]\w*\.[a-z_]\w*", "\n".join(shapes)))
    lines = [
        hint(vocabulary.short_name(key), sig, "")
        for key, sig in sorted(sigs.items())
        if vocabulary.short_name(key) in names
    ]
    return {"candidate": candidate, "context": "\n".join(lines), "forms": len(shapes)}


def search(emela, args, projects):
    version, rows, cards = catalog.catalog(emela, projects, args.refresh)
    query = " ".join(args.query)
    overview = module_items(query, rows)
    if args.schema or args.forms or args.plan:
        pool = (
            [r for r in rows if r["name"].rsplit(".", 1)[0] in overview]
            if overview
            else rank(query, rows, cards)
        )
        functions = [r["name"] for r in pool if r["kind"] == "fn"]
        if not functions:
            print("No public function for this query.", file=sys.stderr)
            return 1
        functions = functions[: args.limit]
        available = {r["name"]: r["signature"] for r in rows if r["kind"] == "fn"}
        for name in args.include:
            if name not in available:
                raise ValueError(f"Unknown additional function {name}")
            if name not in functions:
                functions.append(name)
        if args.params is not None:
            sigs = {n: available[n] for n in functions}
            if args.plan:
                result = plan(sigs, args.params, args.returns)
                if args.json:
                    if not result["candidate"]:
                        result["schema"] = forms.schema(sigs, args.params, args.returns)
                    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
                else:
                    print(result["candidate"] or result["context"])
                return 0
            if args.forms:
                shapes = forms.forms(sigs, args.params, args.returns)
                print(json.dumps(shapes) if args.json else "\n".join(shapes))
                return 0 if shapes else 1
            schema = forms.schema(sigs, args.params, args.returns)
        else:
            variables = [x.strip() for x in args.vars.split(",")] if args.vars else []
            schema = vocabulary.schema(functions, variables)
        print(json.dumps(schema, ensure_ascii=False, separators=(",", ":")))
        return 0
    if overview and not (
        args.full or args.test or args.proof or args.hint or args.brief or args.usage or args.run
    ):
        if args.json:
            print(json.dumps({"compiler": version, "modules": overview}, ensure_ascii=False))
        else:
            for module, names in overview.items():
                print(module, " ".join(names))
        return 0
    if overview:
        found = [
            r
            for r in rows
            if r["name"].rsplit(".", 1)[0] in overview
            and r["kind"] in {"fn", "suspend", "effect method", "trait method"}
        ]
    else:
        found = rank(query, rows, cards)
    if args.test or args.run:
        if len(found) > 1:
            print("Select one API: " + ", ".join(r["name"] for r in found[:5]), file=sys.stderr)
            return 1
        if args.run and found:
            entry = found[0]
            card = cards.get(entry["name"], {})
            if "example" not in card:
                print("No executable example for " + entry["name"], file=sys.stderr)
                return 1
            with TemporaryDirectory(dir=catalog.TARGET) as tmp:
                root = Path(tmp)
                catalog.write_examples([entry], cards, root, projects)
                if verify.test(emela, root, "js") != 1:
                    raise ValueError("Expected exactly one example")
            result = {"ok": True, "name": entry["name"], "target": "js", "compiler": version}
            print(json.dumps(result) if args.json else entry["name"] + " · js · ok")
            return 0
    limit = args.limit or (20 if overview else 3)
    items = [enrich(row, cards.get(row["name"], {}), args, version) for row in found[:limit]]
    if not items:
        choices = {r["name"] for r in rows}
        suggestions = difflib.get_close_matches(query, sorted(choices), n=3, cutoff=0.50)
        if args.json:
            print(json.dumps({"compiler": version, "matches": [], "suggestions": suggestions}))
        else:
            print(
                "No match." + (" Try " + ", ".join(suggestions) if suggestions else ""),
                file=sys.stderr,
            )
        return 1
    if args.json:
        print(
            json.dumps(
                {"compiler": version, "matches": items, "total": len(found)},
                ensure_ascii=False,
                separators=(",", ":"),
            )
        )
    else:
        divider = "\n" if args.hint else "\n\n"
        print(divider.join(format_item(item, args) for item in items))
    if args.test and not all("test" in item for item in items):
        return 1
    return 0


def main():
    parser = argparse.ArgumentParser(description="Find Emela APIs, examples and model guarantees.")
    parser.add_argument(
        "query", nargs="+", help="Data.chunks, 添字, Counter, check PATH or check - (stdin)"
    )
    parser.add_argument("--json", action="store_true", help="emit a machine-readable result")
    parser.add_argument("--limit", type=int, help="maximum matches, errors or failed tests")
    where = parser.add_mutually_exclusive_group()
    where.add_argument(
        "--pome",
        action="append",
        metavar="DIR",
        help="use local Pome(s) in place of the bundled libraries",
    )
    where.add_argument("--std", action="store_true", help="only the installed standard APIs")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--usage", action="store_true", help="omit checked model labels from generation context"
    )
    mode.add_argument(
        "--schema", action="store_true", help="JSON Schema using selected callable names"
    )
    parser.add_argument(
        "--vars", metavar="NAMES", help="parameter names for --schema (comma-separated)"
    )
    mode.add_argument(
        "--plan", action="store_true", help="a unique candidate or a short list of relevant calls"
    )
    mode.add_argument("--forms", action="store_true", help="print type-compatible call patterns")
    parser.add_argument("--params", help="argument names and types for --forms or --schema")
    parser.add_argument("--returns", help="desired result type for --forms or --schema")
    parser.add_argument(
        "--include",
        action="append",
        default=[],
        help="also allow this qualified function in --schema or --forms",
    )
    mode.add_argument(
        "--xy", action="store_true", help="check one Grid expression assuming x=column and y=row"
    )
    mode.add_argument("--hint", action="store_true", help="parameter order and short behavior")
    mode.add_argument(
        "--brief",
        action="store_true",
        help="show only imports, signatures, generic call hints and feature flags",
    )
    mode.add_argument(
        "--full", action="store_true", help="include the item's generated documentation"
    )
    mode.add_argument("--proof", action="store_true", help="show Lean theorems and locations")
    mode.add_argument("--test", action="store_true", help="print a runnable @test for one match")
    mode.add_argument(
        "--run",
        action="store_true",
        help="run one trusted example on JS; with check, run the tests after the type check",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        metavar="SECONDS",
        help=f"stop the tests of check --run after this long (default {checker.TIMEOUT})",
    )
    parser.add_argument("--refresh", action="store_true", help="rebuild the signature cache")
    args = parser.parse_args()
    typed = args.forms or args.plan or args.params is not None or args.returns is not None
    if typed and (
        not (args.forms or args.schema or args.plan)
        or args.params is None
        or not args.returns
        or args.vars is not None
    ):
        parser.error(
            "Use --plan, --forms or --schema with both --params and --returns, without --vars"
        )
    if args.include and not (args.forms or args.schema or args.plan):
        parser.error("--include requires --plan, --forms or --schema")
    if args.vars is not None and not args.schema:
        parser.error("--vars requires --schema")
    checking = args.query[0] == "check"
    if (args.test or args.run and not checking) and args.limit not in (None, 1):
        parser.error("--test and --run need one standalone module")
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if args.timeout is not None and (args.timeout < 1 or not (checking and args.run)):
        parser.error("--timeout takes a positive number of seconds with check --run")
    if args.xy:
        if len(args.query) != 1 or args.pome or args.std or args.limit or args.refresh:
            parser.error("--xy takes one quoted Grid expression with optional --json")
        return axes.report(args.query[0], args.json)
    try:
        projects = catalog.select(args.pome, args.std)
        if args.query == ["bind"]:
            if not args.pome or len(projects) != 1:
                parser.error(
                    "bind requires one explicit --pome DIR after reviewing model correspondence"
                )
            evidence.bind(projects[0])
            print("Source binding updated. Run ./check --pome", projects[0].root)
            return 0
        emela = catalog.compiler()
        if args.query == ["init"]:
            if not args.pome or len(projects) != 1:
                parser.error("init requires one explicit --pome DIR")
            project = projects[0]
            if project.cards_file.exists():
                raise ValueError(f"Already present: {project.cards_file}")
            _, rows, _ = catalog.catalog(emela, projects)
            skeleton = {
                row["name"]: {"tags": []}
                for row in rows
                if row["pome"] and row["kind"] in {"fn", "suspend"}
            }
            if not skeleton:
                raise ValueError("No documented public functions")
            with project.cards_file.open("x", encoding="utf-8") as f:
                json.dump(skeleton, f, ensure_ascii=False, indent=2)
                f.write("\n")
            print(project.cards_file)
            return 0
        if checking:
            if args.test:
                parser.error("check has no --test. Use --run to run the module's tests")
            if len(args.query) > 2:
                parser.error("check takes at most one project path")
            return checker.check(
                emela,
                args.query[1] if len(args.query) == 2 else ".",
                projects,
                args.json,
                limit=args.limit or checker.SHOWN,
                run=args.run,
                timeout=args.timeout or checker.TIMEOUT,
            )
        return search(emela, args, projects)
    except (OSError, TypeError, ValueError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
