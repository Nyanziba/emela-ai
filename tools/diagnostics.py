"""Preserve emela check's outcome and the compiler's suggested repairs."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import catalog

CATALOG_CODES = {"E2101", "E2102", "E2106", "E3101", "E3201"}
CATALOG_DETAIL_KINDS = {
    "unresolved",
    "missing_member",
    "module_as_type",
    "arity_mismatch",
    "unhandled_errors",
}
TYPE_KINDS = {"type", "opaque", "struct", "enum", "error"}
CTOR_KINDS = {"error", "type", "struct"}
VALUE_KINDS = {"fn", "suspend", "effect method", "trait method", "const"}
FN_KINDS = {"fn", "suspend"}
METHOD_KINDS = {"effect method", "trait method"}
VALUE_ALIASES = {
    "print": "Std.Console.print_line",
    "println": "Std.Console.print_line",
    "counter": "Data.counts",
    "readtostring": "Std.FileSystem.read_text",
}
_KEYWORDS = {
    "if",
    "else",
    "match",
    "fail",
    "return",
    "escape",
    "assert",
    "import",
    "fn",
    "pub",
    "const",
}


def from_text(text):
    # 0.29.2 predates "emela compiler check". Use only primary messages and help.
    clean = re.sub(r"\x1b\[[0-9;]*m", "", text)
    for part in re.split(r"(?m)(?=^(?:error|warning)(?:\[|:))", clean):
        head = re.match(r"(error|warning)(?:\[(\w+)\])?: (.+)", part)
        if head is None:
            continue
        where = re.search(r"\[ ([^\n]+:\d+:\d+) \]", part) or re.search(
            r"─\[ ([^\n\]]+?) \]", part
        )
        yield {
            "severity": head[1],
            "code": head[2],
            "message": head[3],
            "at": where[1].strip() if where else "",
            "notes": re.findall(r"(?m)^\s*= (help: .+)", part),
        }


def from_json(data):
    if data.get("api") != 1:
        raise ValueError("Unsupported diagnostic schema. Use emela check")
    project = data.get("project") or {}
    for notice in data["diagnostics"]:
        where = notice.get("location") or {}
        at = where.get("path", "")
        if at and project.get("base") and Path(at).is_absolute():
            at = os.path.relpath(at, project["base"])
        start = where.get("start")
        if start:
            at += f":{start['line']}:{start['column']}"
        yield {
            "severity": notice["severity"],
            "code": notice.get("code"),
            "message": notice["message"],
            "at": at,
            "notes": [n for n in notice.get("notes", []) if n.startswith("help:")],
        }


def _source_line_at(project_root, at):
    if not project_root or not isinstance(at, str):
        return None
    match = re.match(r"^(.+):(\d+):(\d+)$", at.strip())
    if not match:
        return None
    rel_path, line_no, col_no = match[1], int(match[2]), int(match[3])
    if line_no < 1 or col_no < 1:
        return None
    try:
        root = Path(project_root).resolve()
        target = (root / rel_path).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            return None
        lines = target.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    if line_no > len(lines):
        return None
    return lines[line_no - 1], col_no


def _strip_line_comment(line):
    in_string = False
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if in_string:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_string = False
        else:
            if ch == '"':
                in_string = True
            elif ch == "#":
                return line[:i]
        i += 1
    return line


class _EmelaTypeParser:
    def __init__(self, text):
        self.text = text
        self.pos = 0
        self.n = len(text)

    def _skip_ws(self):
        while self.pos < self.n and self.text[self.pos].isspace():
            self.pos += 1

    def _peek(self):
        self._skip_ws()
        return self.text[self.pos] if self.pos < self.n else ""

    def _consume_kw(self, kw):
        self._skip_ws()
        end = self.pos + len(kw)
        if self.text[self.pos : end] == kw and (
            end == self.n or not (self.text[end].isalnum() or self.text[end] == "_")
        ):
            self.pos = end
            return True
        return False

    def _consume_str(self, s):
        self._skip_ws()
        if self.text.startswith(s, self.pos):
            self.pos += len(s)
            return True
        return False

    def _parse_upper_ident(self):
        self._skip_ws()
        m = re.match(r"[A-Z][A-Za-z0-9_]*", self.text[self.pos :])
        if not m:
            return False
        self.pos += m.end()
        return True

    def _parse_type_list(self, allow_empty=False):
        if allow_empty and self._peek() in (")", "}"):
            return True
        if not self._parse_type():
            return False
        while self._consume_str(","):
            if not self._parse_type():
                return False
        return True

    def _parse_named_type(self):
        if not self._parse_upper_ident():
            return False
        while self._consume_str("."):
            if not self._parse_upper_ident():
                return False
        if self._consume_str("["):
            if not self._parse_type_list(allow_empty=False):
                return False
            if not self._consume_str("]"):
                return False
        return True

    def _parse_fn_clauses(self):
        seen_fails = False
        seen_uses = False
        while True:
            if not seen_fails and self._consume_kw("fails"):
                seen_fails = True
                if not self._parse_named_type():
                    return False
                while self._consume_str("|"):
                    if not self._parse_named_type():
                        return False
            elif not seen_uses and self._consume_kw("uses"):
                seen_uses = True
                if not self._consume_str("{"):
                    return False
                if not self._parse_type_list(allow_empty=True):
                    return False
                if not self._consume_str("}"):
                    return False
            else:
                return True

    def _parse_type(self):
        self._skip_ws()
        if self.pos >= self.n:
            return False
        if self._consume_str("("):
            if self._consume_str(")"):
                return True
            if not self._parse_type_list(allow_empty=False):
                return False
            return self._consume_str(")")
        if self._consume_kw("fn"):
            if not self._consume_str("("):
                return False
            if not self._parse_type_list(allow_empty=True):
                return False
            if not self._consume_str(")"):
                return False
            if not self._consume_str("->"):
                return False
            if not self._parse_type():
                return False
            return self._parse_fn_clauses()
        return self._parse_named_type()

    def parse_type_args(self):
        if not self._parse_type_list(allow_empty=False):
            return False
        self._skip_ws()
        return self.pos == self.n


def _is_valid_type_args(text):
    if not isinstance(text, str) or not text.strip():
        return False
    return _EmelaTypeParser(text).parse_type_args()


def parse_detail(row, source_line=None):
    code = row.get("code")
    message = (row.get("message") or "").strip()
    if code in (None, "E3001"):
        match = re.match(r"^type mismatch: expected `(.+?)`, found `(.+?)`$", message)
        if match:
            return {"kind": "type_mismatch", "expected": match[1], "found": match[2]}
    if code in (None, "E2101"):
        match = re.match(
            r"^cannot find (value|type parameter|type|module or trait|module|trait|"
            r"constructor|effect|error|handler, layer or label|handler) `([^`]+)` in this scope$",
            message,
        )
        if match:
            return {"kind": "unresolved", "namespace": match[1], "name": match[2]}
    if code in (None, "E2102"):
        match = re.match(r"^(module|effect) `([^`]+)` has no `(\w+)`$", message)
        if match:
            return {
                "kind": "missing_member",
                "owner_kind": match[1],
                "module": match[2],
                "member": match[3],
            }
    if code in (None, "E2106"):
        match = re.match(r"^expected type, found module `([^`]+)`$", message)
        if match:
            return {"kind": "module_as_type", "module": match[1]}
    if code in (None, "E3101"):
        match = re.match(
            r"^wrong number of arguments: (?:`([^`]+)`|this function) takes (\d+), found (\d+)$",
            message,
        )
        if match:
            return {
                "kind": "arity_mismatch",
                "callee": match[1],
                "expected": int(match[2]),
                "found": int(match[3]),
            }
    if code in (None, "E3201"):
        match = re.match(r"^unhandled errors? (.+?)(?: and (\d+) more)?$", message)
        if match:
            errors = re.findall(r"`([^`]+)`", match[1])
            if errors:
                detail = {"kind": "unhandled_errors", "mode": "unhandled", "errors": errors}
                if match[2]:
                    detail["omitted_count"] = int(match[2])
                return detail
        match = re.match(
            r"^errors? (.+?)(?: and (\d+) more)? (?:is|are) not declared in `fails`$",
            message,
        )
        if match:
            errors = re.findall(r"`([^`]+)`", match[1])
            if errors:
                detail = {
                    "kind": "unhandled_errors",
                    "mode": "missing_from_fails",
                    "errors": errors,
                }
                if match[2]:
                    detail["omitted_count"] = int(match[2])
                return detail
    if code in (None, "E1005"):
        match = re.match(r"^unrecognized character `(.+)`$", message)
        if match:
            return {"kind": "unexpected_character", "char": match[1]}
    if (
        code in (None, "E1109")
        and message == "expected newline or `}` after statement"
        and source_line is not None
    ):
        line_text, col = source_line
        if isinstance(line_text, str) and isinstance(col, int):
            code_line = _strip_line_comment(line_text)
            if 1 <= col <= len(code_line) and code_line[col - 1] == "[":
                prefix = code_line[: col - 1]
                m_callee = re.search(
                    r"(?<![A-Za-z0-9_])([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)$", prefix
                )
                if m_callee and m_callee[1] not in _KEYWORDS:
                    bracket = 0
                    paren = 0
                    brace = 0
                    in_string = False
                    end_idx = None
                    idx = col - 1
                    while idx < len(code_line):
                        ch = code_line[idx]
                        if in_string:
                            if ch == "\\" and idx + 1 < len(code_line):
                                idx += 2
                                continue
                            if ch == '"':
                                in_string = False
                        elif ch == '"':
                            in_string = True
                        elif ch == "[":
                            bracket += 1
                        elif ch == "]":
                            bracket -= 1
                            if bracket < 0:
                                break
                            if bracket == 0 and paren == 0 and brace == 0:
                                end_idx = idx
                                break
                        elif ch == "(":
                            paren += 1
                        elif ch == ")":
                            paren -= 1
                            if paren < 0:
                                break
                        elif ch == "{":
                            brace += 1
                        elif ch == "}":
                            brace -= 1
                            if brace < 0:
                                break
                        idx += 1
                    if end_idx is not None:
                        type_args = code_line[col:end_idx].strip()
                        rest = code_line[end_idx + 1 :].lstrip()
                        if rest.startswith("(") and _is_valid_type_args(type_args):
                            return {
                                "kind": "explicit_type_args",
                                "callee": m_callee[1],
                                "type_args": type_args,
                            }
    return None


def _valid_rows(rows, require_signature=False):
    if not isinstance(rows, list):
        return []
    valid = []
    for r in rows:
        if not isinstance(r, dict):
            continue
        name = r.get("name")
        if not isinstance(name, str) or not name:
            continue
        if require_signature and not isinstance(r.get("signature"), str):
            continue
        valid.append(r)
    return valid


def _valid_cards(cards):
    return cards if isinstance(cards, dict) else {}


def _row_imports(row):
    imports = row.get("imports")
    if not isinstance(imports, list):
        return []
    return [imp for imp in imports if isinstance(imp, str) and imp]


def _needs_import(entry, mod):
    return bool(entry.get("pome")) or mod.startswith("Std.")


def _card_tags(cards, name):
    card = cards.get(name)
    if not isinstance(card, dict):
        return []
    tags = card.get("tags")
    if not isinstance(tags, list):
        return []
    return [t for t in tags if isinstance(t, str)]


def _import_repairs(imports, template="add `{imp}`"):
    seen = set()
    repairs = []
    for imp in imports:
        if imp and imp not in seen:
            seen.add(imp)
            repairs.append(
                {
                    "action": "add_import",
                    "import": imp,
                    "hint": template.format(imp=imp),
                }
            )
    return repairs


def _call_name(name):
    parts = name.split(".")
    if len(parts) == 2 and parts[0] == "Prelude":
        return parts[1]
    return ".".join(parts[-2:])


def _use_api_repair(top):
    name = top["name"]
    imports = _row_imports(top)
    owner = top.get("owner")
    if top.get("kind") == "effect method" and isinstance(owner, str) and owner:
        method = name.rsplit(".", 1)[-1]
        call = f"c.{method}"
        imp_part = " (" + ", ".join(f"`{imp}`" for imp in imports) + ")" if imports else ""
        hint = f"use effect `{owner}`{imp_part}: `c <- {owner}` then `{call}(...)` (needs handler)"
        return {
            "action": "use_api",
            "candidate": name,
            "owner": owner,
            "call": call,
            "imports": imports,
            "command": f"./api {name}",
            "hint": hint,
        }
    call = _call_name(name)
    if imports:
        joined = ", ".join(f"`{imp}`" for imp in imports)
        hint = f"use `{call}` ({joined})"
    else:
        hint = f"use `{call}`"
    return {
        "action": "use_api",
        "candidate": name,
        "call": call,
        "imports": imports,
        "command": f"./api {name}",
        "hint": hint,
    }


def _same_owner(row, owner_kind, mod):
    name = row["name"]
    row_mod = name.rsplit(".", 1)[0] if "." in name else ""
    short_mod = mod.rsplit(".", 1)[-1]
    if owner_kind == "effect":
        if row.get("kind") != "effect method":
            return False
        owner = row.get("owner")
        return owner in (mod, short_mod) or row_mod == mod or row_mod.endswith("." + mod)
    return row_mod == mod or row_mod.endswith("." + mod)


def _missing_member_match(owner_kind, mod, member, rows, cards):
    valid_rows = _valid_rows(rows)
    if not valid_rows:
        return None
    import search

    cards = _valid_cards(cards)
    value_rows = [r for r in valid_rows if r.get("kind", "fn") in VALUE_KINDS]
    same_rows = [r for r in value_rows if _same_owner(r, owner_kind, mod)]

    short_mod = mod.rsplit(".", 1)[-1]
    qual_terms = []
    for q in (f"{mod}.{member}", f"{short_mod}.{member}"):
        t = search.normalize(q)
        if t and t not in qual_terms:
            qual_terms.append(t)

    qual_matches = []
    seen = set()
    for r in value_rows:
        r_name = r["name"]
        if r_name in seen:
            continue
        parts = r_name.split(".")
        r_tags = [search.normalize(tag) for tag in _card_tags(cards, r_name)]
        same = _same_owner(r, owner_kind, mod)
        matched = False
        for term in qual_terms:
            if term in r_tags:
                matched = True
                break
            if same and term in (
                search.normalize(r_name),
                search.normalize(".".join(parts[-2:])),
            ):
                matched = True
                break
        if matched:
            seen.add(r_name)
            qual_matches.append(r)

    if len(qual_matches) == 1:
        return qual_matches[0]
    if len(qual_matches) > 1:
        same_qual = [r for r in qual_matches if _same_owner(r, owner_kind, mod)]
        if len(same_qual) == 1:
            return same_qual[0]
        return None

    member_term = search.normalize(member)
    if same_rows and member_term:
        same_tagged = [
            r
            for r in same_rows
            if any(member_term == search.normalize(tag) for tag in _card_tags(cards, r["name"]))
        ]
        if len(same_tagged) == 1:
            return same_tagged[0]

    exact = [r for r in value_rows if r["name"].rsplit(".", 1)[-1] == member]
    if len(exact) == 1:
        return exact[0]
    return None


def _count_params(signature):
    if not isinstance(signature, str):
        return None
    s = signature.strip()
    head = re.match(r"^(?:suspend\s+)?fn\s+\w+\s*", s)
    if not head:
        return None
    i = head.end()
    if i < len(s) and s[i] == "[":
        depth = 0
        while i < len(s):
            ch = s[i]
            if ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    i += 1
                    break
            i += 1
        while i < len(s) and s[i].isspace():
            i += 1
    if i >= len(s) or s[i] != "(":
        return None
    i += 1
    start = i
    paren = 1
    bracket = 0
    brace = 0
    commas = 0
    while i < len(s) and paren > 0:
        ch = s[i]
        if ch == "(":
            paren += 1
        elif ch == ")":
            paren -= 1
            if paren == 0:
                break
        elif ch == "[":
            bracket += 1
        elif ch == "]":
            bracket -= 1
        elif ch == "{":
            brace += 1
        elif ch == "}":
            brace -= 1
        elif ch == "," and paren == 1 and bracket == 0 and brace == 0:
            commas += 1
        i += 1
    if paren != 0:
        return None
    if not s[start:i].strip():
        return 0
    return commas + 1


def _possible_arities(entry):
    n = _count_params(entry.get("signature"))
    if n is None:
        return set()
    if entry.get("kind") == "effect method":
        return {n}
    return {n} if n == 0 else {n, n - 1}


def _match_callable(callee, rows, expected_arity=None):
    if not callee or not isinstance(callee, str):
        return None
    valid_rows = _valid_rows(rows, require_signature=True)
    if not valid_rows:
        return None
    pool = [r for r in valid_rows if r.get("kind") in (FN_KINDS | METHOD_KINDS)]
    if "." in callee:
        matches = [r for r in pool if r["name"] == callee or r["name"].endswith("." + callee)]
    else:
        matches = [r for r in pool if r["name"].rsplit(".", 1)[-1] == callee]
    if expected_arity is not None:
        matches = [r for r in matches if expected_arity in _possible_arities(r)]
    if len(matches) == 1:
        return matches[0]
    return None


def _unresolved_repairs(ns, name, rows, cards):
    valid_rows = _valid_rows(rows)
    if not valid_rows:
        return []
    if ns == "type":
        imports = [
            imp
            for r in valid_rows
            if r.get("kind") in TYPE_KINDS and r["name"].rsplit(".", 1)[-1] == name
            for imp in _row_imports(r)
        ]
        return _import_repairs(imports)
    if ns in ("module or trait", "module", "trait"):
        imports = []
        if ns in ("module or trait", "module"):
            modules = sorted(
                {
                    r["name"].rsplit(".", 1)[0]
                    for r in valid_rows
                    if not str(r.get("kind", "")).endswith(" method")
                    and "." in r["name"]
                    and (_row_imports(r) or _needs_import(r, r["name"].rsplit(".", 1)[0]))
                }
            )
            for mod in modules:
                if mod == name or mod.rsplit(".", 1)[-1] == name:
                    imports.append(f"import {mod}")
        if ns in ("module or trait", "trait"):
            for r in valid_rows:
                if r.get("kind") == "trait" and r["name"].rsplit(".", 1)[-1] == name:
                    imports.extend(_row_imports(r))
        return _import_repairs(imports)
    if ns == "constructor":
        imports = [
            imp
            for r in valid_rows
            if r.get("kind") in CTOR_KINDS and r["name"].rsplit(".", 1)[-1] == name
            for imp in _row_imports(r)
        ]
        return _import_repairs(imports)
    if ns == "effect":
        imports = [
            imp
            for r in valid_rows
            if r.get("kind") == "effect" and r["name"].rsplit(".", 1)[-1] == name
            for imp in _row_imports(r)
        ]
        return _import_repairs(imports)
    if ns == "error":
        imports = [
            imp
            for r in valid_rows
            if r.get("kind") == "error" and r["name"].rsplit(".", 1)[-1] == name
            for imp in _row_imports(r)
        ]
        return _import_repairs(imports)
    if ns in ("handler", "handler, layer or label"):
        imports = [
            imp
            for r in valid_rows
            if r.get("kind") in {"handler", "layer"} and r["name"].rsplit(".", 1)[-1] == name
            for imp in _row_imports(r)
        ]
        return _import_repairs(imports)
    if ns == "value":
        import search

        term = search.normalize(name)
        alias_target = VALUE_ALIASES.get(term)
        if alias_target:
            for r in valid_rows:
                if r["name"] == alias_target:
                    return [_use_api_repair(r)]
        exact = [
            r
            for r in valid_rows
            if r.get("kind", "fn") in VALUE_KINDS and r["name"].rsplit(".", 1)[-1] == name
        ]
        if len(exact) == 1:
            return [_use_api_repair(exact[0])]
        if len(exact) > 1:
            return [
                {
                    "action": "search_api",
                    "command": f"./api {name}",
                    "hint": f"multiple APIs named `{name}`; run `./api {name}`",
                }
            ]
        return []
    return []


def enrich(row, rows=None, cards=None, detail=None, source_line=None):
    missing = re.search(r"(?:module|effect) `[^`]+` has no `(\w+)`", row.get("message") or "")
    if missing and not row.get("notes") and missing[1] != "check":
        row.setdefault("notes", []).append(f"./api {missing[1]}")

    if detail is None:
        detail = parse_detail(row, source_line=source_line)
    if detail is not None:
        row["detail"] = detail
    else:
        row.pop("detail", None)

    valid_rows = _valid_rows(rows)
    repairs = []
    if detail is not None:
        kind = detail["kind"]
        if kind == "type_mismatch":
            expected, found = detail["expected"], detail["found"]
            if expected == "()" and found != "()":
                repairs.append(
                    {
                        "action": "discard_or_return",
                        "hint": f"return `()`, or change the return type to `{found}`",
                    }
                )
            elif found == f"Option[{expected}]" or (
                found.startswith("Option[?") and not expected.startswith("Option[")
            ):
                repairs.append(
                    {
                        "action": "unwrap_option",
                        "hint": (
                            "unwrap Option with Option.or(x, default)"
                            " or match { Some(v) -> ... }"
                        ),
                    }
                )
            elif expected == f"Option[{found}]" or (
                expected.startswith("Option[?") and not found.startswith("Option[")
            ):
                repairs.append(
                    {
                        "action": "wrap_option",
                        "hint": "wrap value with Some(...)",
                    }
                )
        elif kind == "unresolved":
            repairs.extend(
                _unresolved_repairs(detail["namespace"], detail["name"], valid_rows, cards)
            )
        elif kind == "missing_member":
            member = detail["member"]
            top = _missing_member_match(
                detail.get("owner_kind", "module"),
                detail["module"],
                member,
                valid_rows,
                cards,
            )
            if top:
                if member == "check" and not row.get("notes"):
                    row.setdefault("notes", []).append(f"./api {top['name']}")
                repairs.append(_use_api_repair(top))
            elif member != "check":
                repairs.append(
                    {
                        "action": "search_api",
                        "command": f"./api {member}",
                        "hint": f"run `./api {member}`",
                    }
                )
        elif kind == "module_as_type":
            mod = detail["module"]
            type_name = mod.rsplit(".", 1)[-1]
            if valid_rows:
                imports = []
                for entry in valid_rows:
                    if entry.get("kind") not in TYPE_KINDS or "." not in entry["name"]:
                        continue
                    full_mod, short_name = entry["name"].rsplit(".", 1)
                    if (
                        short_name == type_name
                        and (full_mod == mod or full_mod.endswith("." + mod))
                        and (_row_imports(entry) or _needs_import(entry, full_mod))
                    ):
                        imports.append(f"import {full_mod}.{{{type_name}}}")
                repairs.extend(
                    _import_repairs(imports, template="import the type directly: `{imp}`")
                )
        elif kind == "arity_mismatch":
            if valid_rows:
                match = _match_callable(detail["callee"], valid_rows, detail.get("expected"))
                if match:
                    repairs.append(
                        {
                            "action": "check_signature",
                            "candidate": match["name"],
                            "signature": match["signature"],
                            "command": f"./api {match['name']} --brief",
                            "hint": f"signature: {match['signature']}",
                        }
                    )
        elif kind == "unhandled_errors":
            errors = detail["errors"]
            omitted = detail.get("omitted_count", 0)
            mode = detail.get("mode", "unhandled")
            if omitted > 0:
                repairs.append(
                    {
                        "action": "check_fails",
                        "errors": errors,
                        "omitted_count": omitted,
                        "hint": (
                            f"at least {len(errors) + omitted} unhandled errors "
                            f"({', '.join(errors)} and {omitted} more); "
                            "handle with `escape` or check the callee's `fails` signature"
                        ),
                    }
                )
            else:
                candidate_imports = []
                if valid_rows:
                    seen = set()
                    for err in errors:
                        base = err.split("[", 1)[0]
                        if "." in base:
                            continue
                        matches = [
                            entry
                            for entry in valid_rows
                            if entry.get("kind") == "error"
                            and entry["name"].rsplit(".", 1)[-1] == base
                        ]
                        if len(matches) == 1:
                            for imp in _row_imports(matches[0]):
                                if imp not in seen:
                                    seen.add(imp)
                                    candidate_imports.append(imp)
                clause = "fails " + " | ".join(errors)
                if mode == "missing_from_fails":
                    listed = ", ".join(f"`{e}`" for e in errors)
                    hint = f"add {listed} to `fails` or handle with `escape`"
                else:
                    hint = f"declare `{clause}` or handle with `escape {{ ... }}`"
                repair = {
                    "action": "declare_fails",
                    "clause": clause,
                    "hint": hint,
                }
                if candidate_imports:
                    repair["candidate_imports"] = candidate_imports
                repairs.append(repair)
        elif kind == "unexpected_character":
            if detail["char"] == ";":
                repairs.append(
                    {
                        "action": "replace_semicolon",
                        "hint": "Emela separates statements with newlines, not `;`",
                    }
                )
        elif kind == "explicit_type_args":
            callee = detail["callee"]
            type_args = detail["type_args"]
            repairs.append(
                {
                    "action": "omit_type_args",
                    "callee": callee,
                    "type_args": type_args,
                    "hint": (
                        f"Emela infers generic type arguments; omit `[{type_args}]` "
                        f"in `{callee}(...)` and annotate the binding or return type instead"
                    ),
                }
            )

    if repairs:
        row["repairs"] = repairs
    else:
        row.pop("repairs", None)
    return row


def _load_catalog(emela, first, projects=None, details=None):
    if details is None:
        details = [parse_detail(row) for row in first]
    if not any(d and d.get("kind") in CATALOG_DETAIL_KINDS for d in details):
        return None, None
    try:
        selected = projects if projects is not None else catalog.select()
        _, rows, cards = catalog.catalog(emela, selected)
        if not isinstance(rows, list):
            return None, None
        return rows, cards if isinstance(cards, dict) else {}
    except (OSError, ValueError, RuntimeError, TypeError, KeyError):
        return None, None


def _text_fix(row):
    repairs = row.get("repairs") or []
    if not repairs:
        return None
    first = repairs[0]
    notes_text = "\n".join(row.get("notes") or [])
    hint = first.get("hint", "")
    if not hint or hint in notes_text:
        return None
    if first.get("action") == "search_api" and first.get("command", "") in notes_text:
        return None
    if first.get("action") == "declare_fails":
        detail = row.get("detail") or {}
        if (
            detail.get("mode") == "unhandled"
            and len(detail.get("errors") or []) == 1
            and "escape" in notes_text
            and "fails" in notes_text
        ):
            return None
        if detail.get("mode") == "unhandled" and "escape" in notes_text:
            return first["clause"]
    return hint


def check(emela, path, limit, as_json, projects):
    if path == "-":
        code = sys.stdin.read()
        if not code.strip():
            raise ValueError("Expected an Emela source module on stdin")
        catalog.TARGET.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=catalog.TARGET, prefix="snippet-") as tmp:
            folder = Path(tmp)
            catalog.prepare_consumer(folder, projects)
            (folder / "src/main.emel").write_text(code, encoding="utf-8")
            return check_project(emela, folder, limit, as_json, projects)
    return check_project(emela, Path(path), limit, as_json, projects)


def check_project(emela, path, limit, as_json, projects=None):
    root = Path(path).resolve()
    machine = bool(re.search(r"(?m)^\s+compiler\s", catalog.output([emela, "--help"])))
    args = [emela] + (["compiler"] if machine else []) + ["check", str(root)]
    result = subprocess.run(args, text=True, check=False, capture_output=True, encoding="utf-8")
    if machine and result.stdout.lstrip().startswith("{"):
        data = json.loads(result.stdout)
        errors = list(from_json(data))
        code = result.returncode or int(not data["ok"])
    else:
        errors = list(from_text(result.stderr))
        code = result.returncode
    if not errors and (code or result.stderr.strip()):
        print(result.stderr or result.stdout or "emela check failed", file=sys.stderr, end="")
        return code or 2
    errors.sort(key=lambda d: d["severity"] != "error")
    first = errors[:limit]
    details = [
        parse_detail(
            row,
            source_line=(
                _source_line_at(root, row.get("at", ""))
                if row.get("code") in (None, "E1109")
                else None
            ),
        )
        for row in first
    ]
    rows, cards = _load_catalog(emela, first, projects, details)
    for row, detail in zip(first, details):
        enrich(row, rows, cards, detail=detail)
    if as_json:
        print(
            json.dumps(
                {"ok": not code, "total": len(errors), "diagnostics": first}, ensure_ascii=False
            )
        )
    elif not errors:
        print("ok")
    else:
        for row in first:
            print(
                " ".join(
                    x for x in (row["at"], row["code"] or row["severity"], row["message"]) if x
                )
            )
            for note in row["notes"]:
                print(note)
            fix = _text_fix(row)
            if fix:
                print(f"fix: {fix}")
        if len(errors) > limit:
            print(f"+{len(errors) - limit} more")
    return code
