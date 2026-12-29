"""Translate reviewed Data operators. Reject unsupported fold and record layouts."""

import argparse
import difflib
import re
from hashlib import sha256
from pathlib import Path

import records

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src/lib.emel"
DEST = ROOT / "verification/DataProof/Extracted.lean"
FUNCTIONS = (
    "check_size",
    "chunks",
    "chunks_rev",
    "windows",
    "windows_rev",
    "chunk_ranges",
    "endpoint",
    "ranges_rev",
    "valid_range",
    "split_at_cuts",
    "split_cuts_loop",
    "check_ranges",
    "check_ranges_loop",
    "slice_exact",
    "zip_exact",
    "zip_rev",
)
HEADERS = {
    "check_size": "(size: Int) -> () fails InvalidSize",
    "chunks": "[A](xs: List[A], size: Int) -> List[List[A]] fails InvalidSize",
    "chunks_rev": "[A](xs: List[A], size: Int, acc: List[List[A]]) -> List[List[A]]",
    "windows": "[A](xs: List[A], size: Int) -> List[List[A]] fails InvalidSize",
    "windows_rev": "[A](xs: List[A], ends: List[A], size: Int, acc: List[List[A]]) -> List[List[A]]",
    "chunk_ranges": "(length: Int, size: Int) -> List[(Int, Int)] fails InvalidSize | InvalidLength",
    "endpoint": "(start: Int, length: Int, size: Int) -> Int",
    "ranges_rev": "(start: Int, length: Int, size: Int, acc: List[(Int, Int)]) -> List[(Int, Int)]",
    "valid_range": "(from: Int, to: Int, length: Int) -> Bool",
    "split_at_cuts": "(length: Int, cuts: List[Int]) -> List[(Int, Int)] fails InvalidLength",
    "split_cuts_loop": "( cuts: List[Int], start: Int, length: Int, acc: List[(Int, Int)], ) -> List[(Int, Int)]",
    "check_ranges": (
        "(ranges: List[(Int, Int)], length: Int) -> ()"
        " fails InvalidLength | InvalidRange | EmptyRange | RangeGap | RangeOverlap"
    ),
    "check_ranges_loop": (
        "(ranges: List[(Int, Int)], expected: Int, index: Int, length: Int) -> ()"
        " fails InvalidRange | EmptyRange | RangeGap | RangeOverlap"
    ),
    "slice_exact": "[A](a: Array[A], from: Int, to: Int) -> Array[A] fails InvalidRange",
    "zip_exact": "[A, B](xs: List[A], ys: List[B]) -> List[(A, B)] fails LengthMismatch",
    "zip_rev": "[A, B](xs: List[A], ys: List[B], acc: List[(A, B)]) -> List[(A, B)] fails LengthMismatch",
}
NAMES = {
    "from": "lo",
    "to": "hi",
    "length": "n",
    "start": "start",
    "cut": "cut",
    "size": "size",
    "expected": "expected",
    "index": "index",
}


def parse_functions(source, names=FUNCTIONS):
    headers = {}
    bodies = {}
    blocks = []
    for name in names:
        if len(re.findall(rf"\bfn\s+{re.escape(name)}\b", source)) != 1:
            raise ValueError(f"{name}: expected one definition in source")
        pattern = rf"^(?:pub )?fn {re.escape(name)}\b((?:[^\n{{]|\n  |\n(?=\) ->))*)\{{\n(.*?)^\}}$"
        matches = list(re.finditer(pattern, source, re.MULTILINE | re.DOTALL))
        if len(matches) != 1:
            raise ValueError(f"{name}: expected one top-level definition")
        blocks.append(matches[0][0])
        headers[name] = " ".join(matches[0][1].split())
        bodies[name] = " ".join(matches[0][2].split())
    return headers, bodies, "\n".join(blocks)


def functions(source, names=FUNCTIONS):
    _, bodies, bound = parse_functions(source, names)
    return bodies, bound


def term(text):
    if text in NAMES:
        return NAMES[text]
    if text in ("0", "1"):
        return text
    match = re.fullmatch(r"(\w+) ([+-]) (\w+)", text)
    if not match:
        raise ValueError("unsupported index arithmetic: " + text)
    a, op, b = match.groups()
    return f"wrap ({term(a)} {op} {term(b)})"


def condition(text):
    expressions = []
    for clause in text.split(" && "):
        match = re.fullmatch(r"(.+) (<|<=|==) (.+)", clause)
        if not match:
            raise ValueError("unsupported condition: " + clause)
        a, op, b = match.groups()
        expressions.append(f"{term(a)} {op.replace('==', '=').replace('<=', '≤')} {term(b)}")
    return " ∧ ".join(expressions)


def extract(source):
    records.check_imports(source)
    headers, bodies, _ = parse_functions(source)
    for name in FUNCTIONS:
        if headers[name] != HEADERS[name]:
            raise ValueError(f"{name}: signature changed; review the source and its Lean model")

    def read(name, pattern):
        match = re.fullmatch(pattern, bodies[name])
        if not match:
            raise ValueError(f"{name}: review the source and its Lean model")
        return match.groups()

    (size,) = read("check_size", r"if (.+) \{ fail InvalidSize\(size:\) \}")
    read("chunks", r"check_size\(size\) chunks_rev\(xs, size, \[\]\)")
    read(
        "chunks_rev",
        r"xs match \{ \[\] -> List\.reverse\(acc\) _ -> chunks_rev\(List\.drop\(xs, size\), size, \[List\.take\(xs, size\), \.\.acc\]\) \}",
    )
    (length,) = read(
        "chunk_ranges",
        r"check_size\(size\) if (.+) \{ fail InvalidLength\(length:\) \} ranges_rev\(0, length, size, \[\]\)",
    )
    (lead,) = read(
        "windows", r"check_size\(size\) windows_rev\(xs, List\.drop\(xs, (.+)\), size, \[\]\)"
    )
    read(
        "windows_rev",
        r"\(xs, ends\) match \{ \(\[_, \.\.rest\], \[_, \.\.later\]\) -> windows_rev\(rest, later, size, \[List\.take\(xs, size\), \.\.acc\]\) _ -> List\.reverse\(acc\) \}",
    )
    (active,) = read(
        "ranges_rev",
        r"if (.+?) \{ stop = endpoint\(start, length, size\) ranges_rev\(stop, length, size, \[\(start, stop\), \.\.acc\]\) \} else \{ List\.reverse\(acc\) \}",
    )
    test, yes, no = read("endpoint", r"if (.+) \{ (.+) \} else \{ (.+) \}")
    read(
        "slice_exact",
        r"length = Array\.size\(a\) if valid_range\(from, to, length\) \{ Array\.slice\(a, from, to\) \} else \{ fail InvalidRange\(from:, to:, length:\) \}",
    )
    (cut_length,) = read(
        "split_at_cuts",
        r"if (.+?) \{ fail InvalidLength\(length:\) \} split_cuts_loop\(List\.sort\(cuts\), 0, length, \[\]\)",
    )
    cut_tail, cut_interior = read(
        "split_cuts_loop",
        r"cuts match \{ \[\] -> if (.+?) \{ List\.reverse\(\[\(start, length\), \.\.acc\]\) \} "
        r"else \{ List\.reverse\(acc\) \} \[cut, \.\.rest\] -> if (.+?) \{ "
        r"split_cuts_loop\(rest, cut, length, \[\(start, cut\), \.\.acc\]\) \} "
        r"else \{ split_cuts_loop\(rest, start, length, acc\) \} \}",
    )
    (check_length,) = read(
        "check_ranges",
        r"if (.+) \{ fail InvalidLength\(length:\) \} check_ranges_loop\(ranges, 0, 0, length\)",
    )
    tail_short, empty, gap, overlap, next_idx = read(
        "check_ranges_loop",
        r"ranges match \{ "
        r"\[\] -> if (.+?) \{ fail RangeGap\(index:, from: expected, to: length\) \} "
        r"\[\(from, to\), \.\.rest\] -> \{ "
        r"if !valid_range\(from, to, length\) \{ fail InvalidRange\(from:, to:, length:\) \} "
        r"if (.+?) \{ fail EmptyRange\(index:, at: from\) \} "
        r"if (.+?) \{ fail RangeGap\(index:, from: expected, to: from\) \} "
        r"if (.+?) \{ fail RangeOverlap\(index:, expected:, from:\) \} "
        r"check_ranges_loop\(rest, to, (.+?), length\) "
        r"\} \}",
    )
    read("zip_exact", r"zip_rev\(xs, ys, \[\]\)")
    read(
        "zip_rev",
        r"\(xs, ys\) match \{ \(\[\], \[\]\) -> List\.reverse\(acc\) \(\[x, \.\.left\], \[y, \.\.right\]\) -> zip_rev\(left, right, \[\(x, y\), \.\.acc\]\) _ -> fail LengthMismatch\(index: List\.length\(acc\)\) \}",
    )
    # Bind the entire source file (imports, errors, attributes, signatures, and bodies).
    fingerprint = sha256(source.encode("utf-8")).hexdigest()
    return f"""-- Generated by verification/bridge.py from src/lib.emel. Review loop changes before refreshing.
-- Bound source (SHA-256) {fingerprint}
import Std

namespace DataProof

def wrap (x : Int) : Int := x.bmod (2 ^ 32)
def badSize (size : Int) : Bool := decide ({condition(size)})
def badLength (n : Int) : Bool := decide ({condition(length)})
def lead (size : Int) : Int := {term(lead)}
def active (start n : Int) : Bool := decide ({condition(active)})
def endpoint (start n size : Int) : Int :=
  if {condition(test)} then {term(yes)} else {term(no)}
def validRange (lo hi n : Int) : Bool := decide ({condition(bodies["valid_range"])})
def badCutLength (n : Int) : Bool := decide ({condition(cut_length)})
def cutTail (start n : Int) : Bool := decide ({condition(cut_tail)})
def cutInterior (start cut n : Int) : Bool := decide ({condition(cut_interior)})
def badCheckLength (n : Int) : Bool := decide ({condition(check_length)})
def rangeTailShort (expected n : Int) : Bool := decide ({condition(tail_short)})
def rangeEmpty (lo hi : Int) : Bool := decide ({condition(empty)})
def rangeGap (expected lo : Int) : Bool := decide ({condition(gap)})
def rangeOverlap (lo expected : Int) : Bool := decide ({condition(overlap)})
def nextIndex (index : Int) : Int := {term(next_idx)}

end DataProof
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh after reviewing the models")
    args = parser.parse_args()
    lib = SOURCE.read_bytes().decode("utf-8")
    lines = SOURCE.with_name("json_lines.emel").read_bytes().decode("utf-8")
    outputs = {
        DEST: extract(lib),
        DEST.with_name("Operations.lean"): records.extract(lib, lines, functions),
    }
    for dest, expected in outputs.items():
        compare(dest, expected, args.write)


def compare(dest, expected, write):
    if write:
        dest.write_text(expected, encoding="utf-8")
    elif not dest.is_file() or expected != dest.read_text(encoding="utf-8"):
        old = dest.read_text(encoding="utf-8") if dest.is_file() else ""
        print(
            "".join(
                difflib.unified_diff(
                    old.splitlines(True), expected.splitlines(True), "recorded", "current"
                )
            ),
            end="",
        )
        raise SystemExit(
            f"{dest.name} changed. Review the models before running verification/bridge.py --write."
        )


if __name__ == "__main__":
    main()
