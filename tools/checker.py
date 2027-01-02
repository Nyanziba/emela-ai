"""Check a module, run its tests, and say in a few lines what to fix first.

Exit codes: 0 done, 1 not done yet, 2 could not check.
"""

import difflib
import json
import os
import re
import signal
import subprocess
import sys
import threading
import tomllib
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import catalog
import diagnostics
import habits

SHOWN = 8
LINES = 20
TIMEOUT = 60
WIDTH = 100
PRINTED = 5
MAX_OUTPUT = 4_000_000
NAME_ERRORS = {"E2004", "E2101", "E2102", "E2104", "E2106", "E3106", "E3107"}
UNKNOWN_TYPE = "E3005"  # The compiler says so when another error hides what a value is
NO_BODY = "E1204"  # It names a function whose header did not parse. The next error has the place
UNREAD = "not supported yet: reference to this kind of definition"  # The same, for its callers
CALL_ERRORS = {"E3101", "E3103", "E3201"}
WRONG_PARAMETER = re.compile(r"no parameter named `\w+` in `(\w+)`$")
KINDS = "fn|type|enum|error|const|trait|effect|handler|layer"
# The second half is for other languages: `func f(`, `class A {`, `let x =`
DECLARATION = re.compile(
    rf"(pub|{KINDS}|impl|import|opaque|suspend)\b|@|([a-z]+\s+)+\w+\s*[(\[<{{:=]"
)
# How a line makes a name: `let NAME`, `NAME = 1`, `NAME: Int`, `|NAME| ...`, `Some(NAME) -> ...`,
# `(a, NAME) = ...`, `for NAME in xs`, `enum E { NAME }`
MAKES = (
    r"^\s*(pub\s+)?"
    r"(?!(return|fail|if|match|else|assert|not|in|and|or|await|throw|raise)\b)\w+\s+NAME\b"
    r"|\bNAME\s*(:|=(?![=>])|<-)|\bNAME\b[^\n]*?(->|=>)|\bNAME\b[^=\n]*\)\s*=(?!=)"
    r"|\|[^|>\n][^|\n]*\bNAME\b[^|\n]*\||\|NAME\b|\bfor\b.*\bNAME\b.*\bin\b"
    r"|\benum\b.*\bNAME\b|^\s*(?=[A-Z])NAME\b"
)


def clip(text, at=0):
    """Keep one readable piece of a long line, around the character at `at`."""
    text = text.replace("\n", "⏎")
    if len(text) <= WIDTH:
        return text
    start = max(0, min(at - WIDTH // 3, len(text) - WIDTH))
    end = start + WIDTH
    return ("…" if start else "") + text[start:end] + ("…" if end < len(text) else "")


# Type check


def compiled(emela, path):
    """Return the project root, every diagnostic in the compiler's order, and the verdict."""
    machine = re.search(r"(?m)^\s+compiler\s", catalog.output([emela, "--help"]))
    args = [emela, *(["compiler"] if machine else []), "check", str(path)]
    done = subprocess.run(args, text=True, check=False, capture_output=True, encoding="utf-8")
    base = next((p for p in (path, *path.parents) if (p / "Pome.toml").is_file()), path.parent)
    if machine and done.stdout.lstrip().startswith("{"):
        data = json.loads(done.stdout)
        rows = list(diagnostics.from_json(data))
        base = (data.get("project") or {}).get("base") or base
        passed = data["ok"] and not done.returncode
    else:
        rows = list(diagnostics.from_text(done.stderr))
        passed = not done.returncode
    if not passed:
        blocked(rows, done.stderr.strip() or done.stdout.strip() or "emela check failed")
    return Path(base), rows, passed


def blocked(rows, said):
    """Stop when the compiler never got to the code: a wrong path, or a tool that is missing."""
    errors = [r for r in rows if r["severity"] == "error"]
    if not errors:
        raise RuntimeError(said)
    if (errors[0]["code"] or "").startswith("E9") or errors[0]["code"] == "E2301":
        raise RuntimeError(errors[0]["message"])


class Places:
    """Read the source line that a diagnostic points at, only inside the project."""

    def __init__(self, base):
        self.base = Path(base).resolve()
        self.files = {}

    def find(self, at):
        spot = re.fullmatch(r"(.+):(\d+):(\d+)", at or "")
        if not spot:
            return None
        file = (self.base / spot[1]).resolve()
        if file not in self.files:
            inside = file.is_relative_to(self.base) and file.is_file()
            text = file.read_text(encoding="utf-8", errors="replace") if inside else None
            self.files[file] = text if text is None else habits.Source(text)
        source, line = self.files[file], int(spot[2])
        return (source, line, int(spot[3])) if source and line <= len(source.lines) else None


@dataclass
class Mistake:
    """One thing to fix: its first error, what the spelling rules know, and where else it is."""

    row: dict
    known: dict | None
    also: list
    names: list


def file_of(row):
    return row["at"].rsplit(":", 2)[0]


def line_of(row):
    """The line of an error, or 0 when it is about a whole file or about none."""
    parts = row["at"].rsplit(":", 2)
    return int(parts[1]) if len(parts) == 3 else 0


def habit(row, places):
    place = places.find(row["at"])
    return habits.find(place[0], row["code"] or "", row["message"], *place[1:]) if place else None


def repair(known):
    """Errors with one repair are one mistake. Return what tells it from others, if it is known."""
    if not known:
        return None
    return known["rule"] if known["also"] is not None else known.get("fix")


def again(mistake, row):
    """Note that an error is the same mistake in another line."""
    where = row["at"].rsplit(":", 1)[0]
    if where != mistake.row["at"].rsplit(":", 1)[0] and where not in mistake.also:
        mistake.also.append(where)


@dataclass
class Break:
    """A place where the parser lost its way, and the lines that it spoils."""

    file: str
    first: int
    last: int
    whole: range  # the top-level declaration around it
    header: bool  # the declaration itself did not parse, not only its body
    open: bool  # a bracket is not closed, so the mistake may be far above

    def takes(self, row):
        """Whether an error can be there only because of this place."""
        line, said = line_of(row), row["message"]
        if file_of(row) != self.file or line not in self.whole:
            return False
        if self.header or self.open or self.first - 1 <= line <= self.last + 1:
            return True
        if row["code"] == "E3101":  # The call starts above the argument that did not parse
            return self.first - 5 <= line <= self.first
        # The body lost its value, the match lost an arm, or the call lost its arguments
        return row["code"] == "E3102" or "`()`" in said or "found `fn(" in said


def around(row, places):
    """The lines of the top-level declaration that holds an error."""
    source, line, _ = places.find(row["at"])
    starts = [n for n, text in enumerate(source.code, 1) if DECLARATION.match(text)]
    return range(
        max((n for n in starts if n <= line), default=1),
        min((n for n in starts if n > line), default=len(source.code) + 1),
    )


def in_header(row, whole, places):
    source, line, column = places.find(row["at"])
    before = [*source.code[whole.start - 1 : line - 1], source.code[line - 1][: column - 1]]
    return row["code"] == NO_BODY or not any("{" in text for text in before)


def indent(text):
    return len(text) - len(text.lstrip())


def block(code, line):
    """A line, and those below it that are indented more."""
    below, level = range(line + 1, len(code) + 1), indent(code[line - 1])
    ends = (n for n in below if (text := code[n - 1]).strip() and indent(text) <= level)
    return range(line, next(ends, below.stop))


def late_arm(row, places):
    """The lines of an arm whose value starts below its `->`. The parser loses all of them."""
    source, line, _ = places.find(row["at"])
    return block(source.code, line) if source.code[line - 1].rstrip().endswith("->") else range(0)


def made_above(makes, code, top, line):
    """Whether a name is made in a block around this line, going by the indentation."""
    level = indent(code[line - 1])
    for text in reversed(code[top - 1 : line - 1]):
        if text.strip() and indent(text) <= level:
            sibling, level = indent(text) == level, indent(text)
            if makes.search(text) and not (sibling and "->" in text):
                return True
    return False


def syntax_mistakes(rows, places):
    """One broken place spoils what follows it, so report only the first error of each.

    Later ones count only when the source alone proves them."""
    groups = []
    for row in rows:
        file, line, whole = file_of(row), line_of(row), around(row, places)
        last = groups[-1][-1] if groups else None
        if last and file_of(last) == file:
            ends = line == whole.start or line >= len(places.find(row["at"])[0].code)
            unclosed = ends and "expected `}`" in row["message"]
            same = line_of(last) in whole
            lost_arm = line in late_arm(groups[-1][0], places) and not habit(row, places)
            near = line <= line_of(last) + 2 or last["code"] == NO_BODY or lost_arm
            if unclosed or same and near:
                groups[-1].append(row)
                continue
        groups.append([row])
    picked, breaks, same_repair = [], [], {}

    def pick(row, known):
        key = (file_of(row), repair(known))
        if key[1] and key in same_repair:
            return again(same_repair[key], row)
        also = [f"{file_of(row)}:{n}" for n in (known or {}).get("also") or []]
        picked.append(Mistake(row, known, also, []))
        same_repair[key] = picked[-1]

    for group in groups:
        first, whole = group[0], around(group[0], places)
        last = whole.stop if first["code"] == NO_BODY else line_of(first)
        near = [(r, habit(r, places)) for r in group if line_of(first) <= line_of(r) <= last]
        plain = near[1] if first["code"] == NO_BODY and len(near) > 1 else near[0]
        row, known = next((pair for pair in near if pair[1]), plain)
        pick(row, known)
        breaks.append(
            Break(
                file=file_of(first),
                first=line_of(first),
                last=max(line_of(r) for r in group if line_of(r) in whole),
                whole=whole,
                header=in_header(first, whole, places),
                open=not known and re.search(r"expected `[)}\]]`", row["message"]) is not None,
            )
        )
    for row in rows:
        known = habit(row, places)
        if known and known["also"] is not None and (file_of(row), known["rule"]) not in same_repair:
            pick(row, known)
    files = [file_of(row) for row in rows]
    picked.sort(key=lambda m: (files.index(file_of(m.row)), line_of(m.row)))
    return picked, breaks


def missing_name(row):
    """The module and the name, for a function that a module does not offer."""
    if found := re.match(r"(?:module|effect) `(.+)` has no `(\w+)`$", row["message"]):
        return found[1], found[2]
    if found := re.match(r"`(\w+)` is private to module `(.+)`$", row["message"]):
        return found[2], found[1]
    if found := re.match(r"type `(\w+).*` has no field or function `(\w+)`$", row["message"]):
        return found[1], found[2]
    found = re.match(r"no field or function `(\w+)` for type `(\w+).*`$", row["message"])
    return (found[2], found[1]) if found else None


def is_name(row):
    return (row["code"] or "").startswith("E2") or missing_name(row) is not None


def unread(breaks, places):
    """The names of the declarations that did not parse."""
    heads = [
        places.find(f"{b.file}:{b.first}:1")[0].code[b.whole.start - 1] for b in breaks if b.header
    ]
    return {name for head in heads for name in re.findall(r"^(?:\w+ )+(\w+)", head)}


def lost(row, breaks, places):
    """Whether a line that did not parse would have made the name that an error misses."""
    said = row["message"]
    if (missing_name(row) or ("",))[0] in unread(breaks, places):
        return True
    found = re.match(r"cannot find (.*) `(\w+)` in this scope$", said)
    kind, name = (found[1], found[2]) if found else ("function", (missing_name(row) or ("", ""))[1])
    if not name or "module" in kind or name in habits.OTHER_BOOL:
        return False
    if name in habits.typed_loops(places.find(row["at"])[0]):
        return True
    makes = re.compile(MAKES.replace("NAME", name))
    for broken in breaks:
        code = places.find(f"{broken.file}:{broken.first}:1")[0].code
        line = line_of(row) if file_of(row) == broken.file else 0
        # The names of a type are for the whole module. Those in the body of a function are not
        names_type = re.match(r"(pub |opaque )*(type|enum|error)\b", code[broken.whole.start - 1])
        if names_type and name[0].islower():
            continue  # Its fields are not values
        if not names_type and line not in broken.whole:
            if broken.header and name in unread([broken], places):
                return True
            continue
        spoiled = range(broken.first, broken.last + 1)
        if line in spoiled and name in habits.FOREIGN:
            return True
        for n in broken.whole if broken.header else spoiled:
            arm = "->" in code[n - 1] and not broken.header
            if makes.search(code[n - 1]) and (not arm or line in block(code, n)):
                return True
        # It ended the block that has the name
        if line >= broken.first and made_above(makes, code, broken.whole.start, line):
            return True
    return False


def clash(row):
    """The two types that do not fit, whichever way round the compiler names them."""
    found = re.match(r"type mismatch: expected `(.*)`, found `(.*)`$", row["message"])
    return {re.sub(r"\?\d+", "?", name) for name in found.groups()} if found else None


def other_mistakes(rows, syntax, breaks, places):
    """One entry for each mistake, wherever it is repeated, and how many errors only follow."""
    told = {(file_of(m.row), m.known["rule"]) for m in syntax if m.known}

    def line(row):
        return row["at"].rsplit(":", 1)[0]

    def words(row):
        """What an error on a type is about: the names in its message and on its line."""
        place = places.find(row["at"])
        text = place[0].code[place[1] - 1] if place else ""
        return {*re.findall(r"`(\w+)`", row["message"]), *re.findall(r"\w+", text)}

    def imported(row):
        """A name that an import line asks for, and that its module does not have."""
        place, name = places.find(row["at"]), missing_name(row)
        if name and place and place[0].code[place[1] - 1].startswith("import"):
            return file_of(row), name[1]

    names = [r for r in rows if is_name(r)]
    wrong = {line(r) for r in names}
    refused = {imported(r) for r in names}
    absent = unread(breaks, places)
    alone = all(r["code"] == UNKNOWN_TYPE for r in rows) and not breaks
    rules = [(r, (habit(r, places) or {}).get("rule")) for r in rows]
    loose = [r for r, rule in rules if rule == habits.LOOSE_MATCH]
    unwrapped = [r for r, rule in rules if rule == habits.ESCAPE]

    def repeats(row):
        """Every arm of a match on the wrong value is wrong too, and so is every use of a value
        that `escape` gave the wrong type."""
        return any(
            file_of(row) == file_of(r)
            and line_of(row) in block(places.find(r["at"])[0].code, line_of(r))[1:]
            for r in loose
        ) or any(
            clash(row) == clash(r)
            and file_of(row) == file_of(r)
            and line_of(row) in around(r, places)
            for r in unwrapped
            if row not in unwrapped
        )

    def follows(row):
        said, known = row["message"], habit(row, places)
        if known and (file_of(row), known["rule"]) in told:
            return True
        if is_name(row):
            used = re.match(r"cannot find .* `(\w+)` in this scope$", said)
            if used and (file_of(row), used[1]) in refused:
                return True
            shape = re.match(r"expected (constructor|error|value)\b", said)
            return lost(row, breaks, places) or bool(shape) and any(b.takes(row) for b in breaks)
        return (
            (row["code"] == UNKNOWN_TYPE and not alone)
            or (said.startswith(UNREAD) and bool(breaks))
            or line(row) in wrong
            or not absent.isdisjoint(words(row))
            or any(b.takes(row) for b in breaks)
            or repeats(row)
        )

    kept = [r for r in rows if not follows(r)]
    groups = {}
    for row in sorted(kept, key=lambda r: not is_name(r)):
        key = repair(habit(row, places)) or (row["code"], row["message"])
        if name := missing_name(row):
            key = name[0]
        elif "`Std`" in row["message"] and (path := full_path(places.find(row["at"]))):
            key = path[1]
        groups.setdefault(key, []).append(row)
    picked = []
    for first, *others in groups.values():
        known = habit(first, places)
        also = [line(r) for r in others if r["at"]]
        also += [f"{file_of(first)}:{n}" for n in (known or {}).get("also") or []]
        missed = [name[1] for name in map(missing_name, [first, *others]) if name]
        picked.append(Mistake(first, known, list(dict.fromkeys(also)), list(dict.fromkeys(missed))))
    return picked, len(rows) - len(kept)


def next_mistakes(rows, breaks, places):
    """What the source already shows, and the compiler says only once the rest parses."""
    for file in dict.fromkeys(b.file for b in breaks):
        source = places.find(f"{file}:1:1")[0]
        told = " ".join(r["message"] for r in rows if (r["code"] or "").startswith("E2"))
        for name, code, said, fix, where in habits.ahead(source):
            found = [(n, re.search(where, text)) for n, text in enumerate(source.code, 1)]
            spots = [f"{file}:{n}:{m.start() + 1}" for n, m in found if m]
            if spots and f"`{name}`" not in told:
                row = {"at": spots[0], "code": code, "severity": "next", "notes": []}
                row["message"] = f"{said} `{name}` (not reported yet)"
                yield Mistake(row, {"fix": fix}, [s.rsplit(":", 1)[0] for s in spots[1:]], [])


def choose(rows, places, limit):
    """Pick what to fix first. Return it, how many errors are left out, and whether they follow."""
    errors = [r for r in rows if r["severity"] == "error"]
    syntax = [r for r in errors if (r["code"] or "").startswith("E1") and places.find(r["at"])]
    picked, breaks = syntax_mistakes(syntax, places)
    spots = {r["at"] for r in syntax}
    rest = [r for r in errors if r not in syntax and r["at"] not in spots]
    others, follow = other_mistakes(rest, picked, breaks, places)
    follow += len(errors) - len(rest) - len(picked)
    cut = len(picked) + len(others) - limit
    after = list(next_mistakes(errors, breaks, places))
    return (picked + others)[:limit] + after, follow + max(cut, 0), follow > 0 and cut <= 0


# Names that do not exist


def signature(entry):
    """A call as the reader writes it: no type parameters, no effect bookkeeping."""
    rest = re.sub(r"^(suspend )?fn \w+(\[[^\]]*\])?", "", entry["signature"].replace("\n", " "))
    return re.sub(r" fails E\(f\)| uses \{ R\(f\) \}", "", rest)


def closest(missing, names):
    words = set(missing.split("_"))

    def score(name):
        part = set(name.split("_")) <= words or name.startswith(missing) or missing.startswith(name)
        return part + difflib.SequenceMatcher(None, missing, name).ratio()

    best = max(names, key=score, default=None)
    return best if best and score(best) >= 0.85 else None


def offer(owner, missing, api):
    """List what a module really has, in place of names that it does not have."""
    values = [r for r in api if r["kind"] in diagnostics.VALUE_KINDS]
    modules = {r["name"].rsplit(".", 1)[0] for r in values}
    full = owner if owner in modules else next((m for m in modules if m.endswith("." + owner)), "")
    found = {r["name"].rsplit(".", 1)[1]: r for r in values if r["name"].rsplit(".", 1)[0] == full}
    if not found:
        return None
    short = full.rsplit(".", 1)[-1]
    near = list(dict.fromkeys(n for n in (closest(m, found) for m in missing) if n))[:SHOWN]
    listed = sorted(
        found, key=lambda n: -max(difflib.SequenceMatcher(None, m, n).ratio() for m in missing)
    )
    only = f"`{short}` has only: {', '.join(sorted(listed[:40]))}"
    calls = "; ".join(f"`{short}.{n}{signature(found[n])}`" for n in near)
    return f"{only}. Closest: {calls}" if near else only


def full_path(place):
    if place:
        source, line, column = place
        return re.match(r"Std((?:\.[A-Z]\w*)+)(\.[a-z_]\w*)?", source.code[line - 1][column - 1 :])


def full_name(place, api):
    """`Std.Map.insert` is written `Map.insert` after an import."""
    written = full_path(place)
    modules = {r["name"].rsplit(".", 1)[0] for r in api}
    if not written:
        return None
    path, item = written[1], written[2] or ""
    while path and "Std" + path not in modules and path[1:] not in modules:
        path, _, last = path.rpartition(".")
        item = f".{last}{item}"
    if not path:
        return None
    call = f"write `{path.rsplit('.', 1)[-1]}{item}`, without `Std.`"
    if path[1:] in modules:
        return f"{call}; `{path[1:]}` needs no import"
    needed = f"import Std{path}"
    ready = any(re.match(re.escape(needed) + r"\b", text) for text in place[0].code)
    return call if ready else f"{call}, after `{needed}`"


class Own:
    """The project's own modules: what they declare, and how another file reaches it."""

    def __init__(self, base):
        src = base / "src"
        found = sorted(src.rglob("*.emel"))
        self.base = base
        self.files = {catalog.source_module(file.relative_to(src)): file for file in found}

    def text(self, module):
        return self.files[module].read_text(encoding="utf-8", errors="replace")

    def public(self, module):
        text = self.text(module)
        names = re.findall(rf"(?m)^pub (?:suspend |opaque )?(?:{KINDS}) (\w+)", text)
        for variants in re.findall(r"(?ms)^pub enum \w+[^{]*\{(.*?)^\}", text):
            names += re.findall(r"(?m)^\s*([A-Z]\w*)", variants)
        return names

    def module(self, written, wanted=None):
        """The module that code names. A call uses only the last part of its path."""
        if written in self.files:
            return written
        same = [m for m in self.files if m.split(".")[-1] == written.split(".")[-1]]
        return next((m for m in same if wanted in self.public(m)), same[0] if same else None)

    def declared(self, name, place, module=None):
        """Quote a declaration, which may spread its parameters over several lines."""
        here = ["\n".join(place[0].code)] if place else []
        texts = [self.text(module)] if module else [*here, *map(self.text, self.files)]
        shape = re.compile(
            rf"(?m)^(?:pub )?(?:opaque )?((?:type|error|fn) {name}\b(?:\[[^\]]*\])?"
            r"(?:\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))?[^{\n]*)"
        )
        found = next(filter(None, map(shape.search, texts)), None)
        if not found:
            return None
        line = re.sub(r"\( | ?,? (?=\))", lambda m: m[0].strip(" ,"), " ".join(found[1].split()))
        return f"it is declared as `{line}`"

    def fix(self, row, names, place):
        message = row["message"]
        after = place[0].code[place[1] - 1][place[2] - 1 :] if place else ""
        if field := WRONG_PARAMETER.match(message):
            owner = caller(field[1], place) if place else ""
            module = self.module(owner, field[1]) if owner else None
            return None if owner and not module else self.declared(field[1], place, module)
        if unknown := re.match(r"cannot find module or trait `(\w+)`", message):
            called = re.match(r"\w+\.(\w+)", after)
            module = self.module(unknown[1], called and called[1])
            return f"add `import {module}`" if module else None
        if unknown := re.match(r"undefined module `([\w.]+)`$", message):
            module = self.module(unknown[1])
            return f"write `import {module}`" if module else None
        if unknown := re.match(r"cannot find \w+ `(\w+)` in this scope$", message):
            owner = self.owner(unknown[1])
            return f"add `import {owner}.{{{unknown[1]}}}`" if owner else None
        if message == "expected lower name" and (found := re.match(r"[A-Z][A-Z\d_]+\b", after)):
            # A constant is not reached through its module
            owner = self.owner(found[0])
            return (
                f"add `import {owner}.{{{found[0]}}}`, then write `{found[0]}`" if owner else None
            )
        return self.member(row, names, place) if names else None

    def owner(self, name):
        return next((m for m in self.files if name in self.public(m)), None)

    def member(self, row, names, place):
        """A name that a module or a type does not offer."""
        owner = missing_name(row)[0]
        short = owner.split(".")[-1]
        if " field " in row["message"] and (shown := self.declared(short, place)):
            return shown
        module = None if owner.startswith("Std.") else self.module(owner)
        if not module:
            return self.declared(short, place)
        if row["message"].startswith("`"):
            kind = re.search(
                rf"(?m)^(?:suspend |opaque )?({KINDS}) {names[0]}\b", self.text(module)
            )
            file = self.files[module].relative_to(self.base)
            return f"write `pub {kind[1] if kind else 'fn'} {names[0]}` in {file}"
        if other := self.owner(names[0]):
            return f"`{names[0]}` is in `{other}`: write `import {other}`"
        file, public = self.files[module].relative_to(self.base), self.public(module)
        wanted = ", ".join(f"`{name}`" for name in names)
        has = f", or use what it has: {', '.join(public)}" if public else ""
        return f"declare {wanted} as `pub` in {file}{has}"


def caller(name, place):
    """The module written before a call, which may start a few lines above the error."""
    source, line, column = place
    before = "\n".join(
        [*source.code[max(0, line - 20) : line - 1], source.code[line - 1][: column - 1]]
    )
    return (re.findall(rf"(?:\b([A-Z]\w*)\.)?\b{name}\(", before) or [""])[-1]


def name_fix(row, names, place, api):
    message = row["message"]
    if names:
        return offer(missing_name(row)[0], names, api)
    if message.startswith("cannot find module or trait `Std`"):
        return full_name(place, api)
    modules = {r["name"].rsplit(".", 1)[0] for r in api}
    if unknown := re.match(r"undefined module `(?:Std\.)?(.+)`$", message):
        if unknown[1] in modules:
            return f"delete this line; `{unknown[1]}` needs no import"
        paths = [m.removeprefix("Std.") for m in modules if m.startswith("Std.")]
        near = difflib.get_close_matches(unknown[1], paths, n=1, cutoff=0.75)
        return f"write `import Std.{near[0]}`" if near else None
    if unknown := re.match(r"cannot find value `(\w+)` in this scope$", message):
        same = sorted(
            r["name"]
            for r in api
            if r["name"].endswith("." + unknown[1]) and r["kind"] in diagnostics.FN_KINDS
        )
        calls = [f"`{'.'.join(name.split('.')[-2:])}`" for name in same[:6]]
        return "name the module: " + ", ".join(calls) if len(same) > 1 else None
    if (field := WRONG_PARAMETER.match(message)) and place:
        owner = caller(field[1], place)
        name = f"{owner}.{field[1]}" if owner else field[1]
        same = [r for r in api if ("." + r["name"]).endswith("." + name)]
        if len(same) == 1:
            call = name + signature(same[0]) if same[0]["kind"] == "fn" else same[0]["signature"]
            return f"it is declared as `{call}`"
    return None


# Advice


def importable(projects, base):
    """Advice must not name a library that the checked project does not depend on."""
    try:
        meta = tomllib.loads((base / "Pome.toml").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [p for p in projects if p.name in meta.get("dependencies", {})]


def advise(picked, places, emela, projects):
    """Attach the source line and one repair to each picked error."""
    own, api, cards = Own(places.base), [], {}
    if any(not m.known and m.row["code"] in NAME_ERRORS | CALL_ERRORS for m in picked):
        try:
            _, api, cards = catalog.catalog(emela, importable(projects, places.base))
        except (OSError, ValueError, RuntimeError, TypeError, KeyError):
            pass  # The compiler's own message is still worth showing
    for mistake in picked:
        row, known, place = mistake.row, mistake.known or {}, places.find(mistake.row["at"])
        if place:
            line = place[0].lines[place[1] - 1]
            row["source"] = clip(line.strip(), place[2] - 1 - len(line) + len(line.lstrip()))
        diagnostics.enrich(row, api, cards, detail=known.get("detail"))
        row["notes"] = [n for n in row["notes"] if not n.startswith("./api ")]
        found = row.pop("repairs", [{}])
        fix = known.get("fix") or own.fix(row, mistake.names, place)
        if not fix and found[0].get("action") in (None, "search_api"):
            fix = name_fix(row, mistake.names, place, api)
        if fix:
            found = [{"action": "rewrite", "hint": fix}]
        if found[0].get("action") not in (None, "search_api"):
            row["repairs"] = found
            # Two voices on one error confuse. Only a guess at a misspelled name stays.
            if diagnostics._text_fix(row):
                guess = [] if fix else [n for n in row["notes"] if "did you mean" in n]
                row["notes"] = guess
        if len(mistake.names) > 1:
            row["missing"] = mistake.names
        if mistake.also:
            row["also"] = mistake.also
    return [m.row for m in picked]


# Tests


def bounded(args, cwd, timeout):
    """Run a program that may never end or never stop printing. Nothing it starts is left over."""
    # The CPU limit ends a loop even when this process is killed before it can clean up
    limited = f'ulimit -t {timeout * 4 + 60} 2>/dev/null; exec "$@"'
    child = subprocess.Popen(
        ["/bin/sh", "-c", limited, "sh", *args],
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    stopped, kept = [], ([], [])

    def stop(reason):
        stopped.append(reason)
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass  # It has just ended by itself

    def drain(stream, parts):
        room = MAX_OUTPUT
        while chunk := stream.read1(1 << 16):
            parts.append(chunk)
            room -= len(chunk)
            if room < 0:
                return stop("output")

    def leave(number, _):
        raise SystemExit(128 + number)

    before = {s: signal.signal(s, leave) for s in (signal.SIGTERM, signal.SIGHUP)}
    readers = [
        threading.Thread(target=drain, args=pair, daemon=True)
        for pair in zip((child.stdout, child.stderr), kept)
    ]
    try:
        for reader in readers:
            reader.start()
        child.wait(timeout)
    except subprocess.TimeoutExpired:
        stop("time")
    finally:
        if child.poll() is None:
            stop("left")
        child.wait()
        for reader in readers:
            reader.join(5)
        for number, handler in before.items():
            signal.signal(number, handler)
    out, err = (b"".join(parts).decode("utf-8", "replace") for parts in kept)
    return out, err, child.returncode, stopped[0] if stopped else None


def failures(out):
    """Read the plain report: one block for each failed test."""
    found = []
    for name, body in re.findall(
        r"(?ms)^---- (\S+) ----\n(.*?)(?=\n\n---- \S+ ----\n|\n\nfailures:\n|\Z)", out
    ):
        place = re.match(r" --> (.+)\n", body)
        body = body[place.end() :] if place else body
        sides = re.search(r"(?ms)^  left: (.*)\n right: (.*)\Z", body)
        said = (body[: sides.start()] if sides else body).strip()
        item = {"name": name, "at": place[1] if place else ""}
        item["message"] = clip(said.removeprefix("defect: assertion failed: "))
        if sides:
            left, right = sides[1], sides[2].rstrip("\n")
            differ = len(os.path.commonprefix([left, right]))
            item |= {"left": clip(left, differ), "right": clip(right, differ)}
        if "call stack size exceeded" in said:
            item["fix"] = (
                "the recursion is too deep; make the repeated call the last step, "
                "with the result so far as a parameter"
            )
        found.append(item)
    return found


def tested(emela, path, base, timeout):
    """Run the tests. Return compile errors that only a build finds, or the results."""
    args = [emela, "test", str(path), "--reporter", "plain"]
    out, err, code, stopped = bounded(args, base, timeout)
    finished = re.findall(r"(?m)^test (\S+) \.\.\. (ok|FAILED)$", out)
    summary = re.findall(r"(?m)^test result: \w+\. (\d+) passed; (\d+) failed;", out)
    if not finished and not summary and not stopped:
        rows = list(diagnostics.from_text(err))
        blocked(rows, err.strip() or out.strip() or "emela test failed")
        return rows, None
    passed = sum(verdict == "ok" for _, verdict in finished)
    tests = {"passed": passed, "failed": len(finished) - passed}
    if summary:
        tests = {"passed": int(summary[-1][0]), "failed": int(summary[-1][1])}
    elif not stopped:
        stopped = "early"
    if stopped:
        tests |= {"stopped": stopped, "last": finished[-1][0] if finished else None}
    tests["ok"] = not code and not stopped and not tests["failed"] and tests["passed"] > 0
    tests["failures"] = failures(out)
    for item in tests["failures"] if "heap out of memory" in err else []:
        if "test runner exited" in item["message"]:
            item["fix"] = "it ran out of memory; look for a list, a text or a call that only grows"
    if not tests["ok"]:
        # `dbg` writes after the compiler's own warnings, and before what Node.js says as it dies
        printed = re.split(r"(?m)^\d+ warnings?\n", err, maxsplit=1)[-1]
        printed = printed.split("<--- Last few GCs --->")[0].strip().splitlines()
        tests["printed"] = [clip(line) for line in printed[-PRINTED:]]
    return [], tests


# Report


def count(number, word):
    return f"{number} {word}{'' if number == 1 else 's'}"


def verdict(result, timeout):
    tests = result["tests"]
    if result["errors"]:
        shown = sum(d["severity"] == "error" for d in result["diagnostics"])
        more = f", showing {shown}" if shown < result["errors"] else ""
        return f"failed: {count(result['errors'], 'error')}{more}"
    if tests is None:
        return "ok"
    if reason := tests.get("stopped"):
        return "failed: " + {
            "time": f"the tests did not end in {count(timeout, 'second')}",
            "output": f"the tests printed more than {MAX_OUTPUT // 10**6} MB",
            "early": "the tests ended without a result",
        }.get(reason, reason)
    if tests["failed"]:
        return f"failed: {tests['failed']} of {count(tests['passed'] + tests['failed'], 'test')}"
    if not tests["passed"]:
        return "failed: there are no tests to run"
    return f"ok: {count(tests['passed'], 'test')} passed"


def places_text(row):
    here = file_of(row) + ":"
    listed = [p.removeprefix(here) if p.startswith(here) else p for p in row["also"]]
    return ", ".join(listed[:LINES]) + (" …" if len(listed) > LINES else "")


def text(result):
    yield result["summary"]
    for row in result["diagnostics"]:
        yield " ".join(x for x in (row["at"], row["code"] or row["severity"], row["message"]) if x)
        if row.get("source"):
            yield "  " + row["source"]
        if row.get("missing"):
            yield "also missing: " + ", ".join(f"`{name}`" for name in row["missing"][1:])
        yield from row["notes"]
        if fix := diagnostics._text_fix(row):
            yield "fix: " + fix
        if row.get("also"):
            yield "same mistake again on line " + places_text(row)
    if result["hidden"]:
        yield f"+{result['hidden']} more" + (", mostly caused by the above" * result["follow"])
    tests = result["tests"]
    if not tests:
        return
    if tests.get("stopped") in {"time", "output"}:
        where = f"the test after `{tests['last']}`" if tests["last"] else "the first test"
        slow = ". If it is only slow, allow more with --timeout" * (tests["stopped"] == "time")
        yield f"fix: look for a loop or recursion that never stops, in {where}{slow}"
    for item in tests["failures"]:
        yield " ".join(x for x in (item["at"], item["name"] + ":", item["message"]) if x)
        for side in ("left", "right"):
            if side in item:
                yield f"  {side}: {item[side]}"
        if "fix" in item:
            yield "fix: " + item["fix"]
    if tests["others"]:
        yield f"+{len(tests['others'])} more: {', '.join(tests['others'][:8])}"
    if tests.get("printed"):
        yield "dbg printed:"
        yield from ("  " + line for line in tests["printed"])
    if tests["failures"]:
        yield "Fix the code. Change an expected value only if the task says it is wrong."
    elif not tests["ok"] and not tests.get("stopped"):
        yield "fix: add a function marked `@test`, or check the types alone without --run"


def inspect(emela, path, projects, limit=SHOWN, run=False, timeout=TIMEOUT):
    path = Path(path).resolve()
    base, rows, passed = compiled(emela, path)
    tests = None
    if passed and run:
        late, tests = tested(emela, path, base, timeout)
        rows = late or rows
    places = Places(base)
    errors = sum(r["severity"] == "error" for r in rows)
    picked, hidden, follow = choose(rows, places, limit)
    shown = advise(picked, places, emela, projects)
    done = not errors and (tests is None or tests["ok"])
    total = errors
    if done:
        # Warnings matter once nothing is broken. A dependency's are not the reader's to fix.
        ours = [r for r in rows if r["at"] and not r["at"].startswith(("..", "/"))]
        shown, total = ours[:limit], len(ours)
    if tests:
        tests["others"] = [item["name"] for item in tests["failures"][limit:]]
        tests["failures"] = tests["failures"][:limit]
    result = {
        "ok": done,
        "total": total,
        "errors": errors,
        "hidden": hidden,
        "follow": follow,
        "diagnostics": shown,
        "tests": tests,
    }
    return {"summary": verdict(result, timeout), **result}


def report(result, as_json):
    if not as_json:
        print("\n".join(text(result)))
    else:
        keys = ["ok", "summary", "total", "diagnostics"] + ["tests"] * (result["tests"] is not None)
        print(json.dumps({key: result[key] for key in keys}, ensure_ascii=False))
    return int(not result["ok"])


def check(emela, path, projects, as_json=False, **options):
    if path != "-":
        return report(inspect(emela, path, projects, **options), as_json)
    code = sys.stdin.read()
    if not code.strip():
        raise ValueError("Expected an Emela source module on stdin")
    catalog.TARGET.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=catalog.TARGET, prefix="snippet-") as tmp:
        folder = Path(tmp)
        catalog.prepare_consumer(folder, projects)
        (folder / "src/main.emel").write_text(code, encoding="utf-8")
        return report(inspect(emela, folder, projects, **options), as_json)
