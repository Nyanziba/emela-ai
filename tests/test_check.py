import json
import os
import re
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import catalog
import checker
import habits

MAIN = "fn main() { () }\n"


def inside(text):
    return "fn main() {\n  " + text.replace("\n", "\n  ") + "\n  ()\n}\n"


def top(text):
    return text + "\n" + MAIN


BAD = "error Bad\nerror Worse\n"
POINT = "type Point(x: Int)\n"
PAIR = "error Pair(a: Int, b: Int)\nfn g() -> Int fails Pair { fail Pair(a: 1, b: 2) }\n"
ARMS = "fn f(x: Int) -> Int {{\n  x match {{\n    0 {}\n    _ -> 2\n  }}\n}}"

COUNT = """fn f(xs: List[Int]) -> Int {{
  {} {{
    ys match {{
      [] -> n
      [_, ..more] -> go(more, n + 1)
    }}
  }}
  {}
}}"""
FIRST = """fn f(a: Int, xs: List[Int]) -> Bool {{
  {} {{
    Some(v) -> v
    None -> 0
  }}{}
}}"""

# What a reader of other languages writes, part of the repair, and the program after the repair.
SPELLINGS = [
    # Declarations
    (top("function f(x: Int) -> Int { x }"), "`fn name(", top("fn f(x: Int) -> Int { x }")),
    (
        top("pub func f(x: Int) -> Int { x }"),
        "`pub fn` makes",
        top("pub fn f(x: Int) -> Int { x }"),
    ),
    (
        top("fn f((a, b): (Int, Int)) -> Int { a + b }"),
        "write `t: (Int, Int)`, then `(a, b) = t`",
        top("fn f(t: (Int, Int)) -> Int {\n  (a, b) = t\n  a + b\n}"),
    ),
    (top("struct Place { x: Int }"), "type Point(x: Int)", top("type Place(x: Int)")),
    ("import Std.Map as M\n" + MAIN, "`import Std.Map`", "import Std.Map\n" + MAIN),
    (top("use Std.Map"), "`import Std.Map`", top("import Std.Map")),
    (top("import Std.Map{Map}"), "`import Std.Map.{Map}`", top("import Std.Map.{Map}")),
    (top("// note"), "starts with `#`", top("# note")),
    (inside("x = 1 // note"), "starts with `#`", inside("x = 1 # note")),
    (inside("x = 7 // 2"), "`a / b`", inside("x = 7 / 2")),
    (top("/* note */"), "starts with `#`", top("# note")),
    (top("type P(x: Int)"), "`P` reads as a type parameter", top("type Place(x: Int)")),
    (top("type Point = { x: Int }"), "`type Point(x: Int)`", top("type Point(x: Int)")),
    (
        top("enum Color = Red | Blue"),
        "`enum Color {`",
        top("enum Color {\n  Red\n  Blue\n}"),
    ),
    (top("fn f(x: Int): Int { x }"), "`-> Int {`", top("fn f(x: Int) -> Int { x }")),
    (top("fn f(x: Int) -> Int = x"), "a body is `{ ... }`", top("fn f(x: Int) -> Int { x }")),
    (top("fn f(x: Int) -> Int\n{\n  x\n}"), "line above", top("fn f(x: Int) -> Int {\n  x\n}")),
    (
        top(BAD + "fn f(x: Int) -> Int fails Bad, Worse { x }"),
        "`fails Bad | Worse`",
        top(BAD + "fn f(x: Int) -> Int fails Bad | Worse { x }"),
    ),
    (
        top(BAD + "fn f(x: Int) -> Int fails Bad fails Worse { x }"),
        "`fails Bad | Worse`",
        top(BAD + "fn f(x: Int) -> Int fails Bad | Worse { x }"),
    ),
    (
        top(BAD + "error More\nfn f(x: Int) -> Int fails Bad | Worse, More { x }"),
        "`fails A | B`",
        top(BAD + "error More\nfn f(x: Int) -> Int fails Bad | Worse | More { x }"),
    ),
    (
        top(BAD + "fn f(x: Int) -> Int fails Bad\n  fails Worse {\n  x\n}"),
        "`fails A | B`",
        top(BAD + "fn f(x: Int) -> Int fails Bad | Worse {\n  x\n}"),
    ),
    (
        top(BAD + "fn f(x: Int) fails Bad { () }"),
        "`-> () fails Bad`",
        top(BAD + "fn f(x: Int) -> () fails Bad { () }"),
    ),
    # Types
    (top("fn f(x: List<Int>) -> Int { 1 }"), "`List[Int]`", top("fn f(x: List[Int]) -> Int { 1 }")),
    (inside("x: List<Int> = [1]"), "`List[Int]`", inside("x: List[Int] = [1]")),
    (top("fn f<T>(x: T) -> T { x }"), "`f[T]`", top("fn f[T](x: T) -> T { x }")),
    (
        top("fn f(x: List<List<Int>>) -> Int { 1 }"),
        "`List[...]`",
        top("fn f(x: List[List[Int]]) -> Int { 1 }"),
    ),
    (top("fn f(x: Int?) -> Int { 1 }"), "`Option[Int]`", top("fn f(x: Option[Int]) -> Int { 1 }")),
    (top("fn f(x: int) -> Int { x }"), "write `Int`", top("fn f(x: Int) -> Int { x }")),
    (top("fn f(x: number) -> Int { 1 }"), "`Float`", top("fn f(x: Float) -> Int { 1 }")),
    (top("fn f(x: double) -> Int { 1 }"), "`Float`", top("fn f(x: Float) -> Int { 1 }")),
    (top("fn f(x: string) -> Int { 1 }"), "`String`", top("fn f(x: String) -> Int { 1 }")),
    (top("fn f(x: boolean) -> Int { 1 }"), "`Bool`", top("fn f(x: Bool) -> Int { 1 }")),
    (top("fn f() -> void { () }"), "write `()`", top("fn f() -> () { () }")),
    # Statements
    (inside("x := 1"), "write `x = 1`", inside("x = 1")),
    (inside("let x = 1"), "write `x = 1`, without `let`", inside("x = 1")),
    (inside("const x = 1"), "write `x = 1`, without `const`", inside("x = 1")),
    (
        top("fn f(x: Int) -> Int {\n  if x > 0 { return 1 }\n  x\n}"),
        "drop `return`",
        top("fn f(x: Int) -> Int {\n  if x > 0 { 1 } else { x }\n}"),
    ),
    (
        inside("while True { dbg(1) }"),
        "`loop go(i: 0)",
        inside("loop go(i: 0) { if i < 3 { go(i + 1) } else { i } }"),
    ),
    (
        inside("for x in [1, 2] { dbg(x) }"),
        "`List.each(xs, |x| { ... })`",
        inside("List.each([1, 2], |x| {\n  dbg(x)\n  ()\n})"),
    ),
    (
        inside("for (const x of [1, 2]) { dbg(x) }"),
        "`List.fold(xs, 0, |sum, x| sum + x)`",
        inside("List.fold([1, 2], 0, |sum, x| sum + x)"),
    ),
    (
        inside("for (let i = 0; i < 3; i++) { dbg(i) }"),
        "`loop go(i: 0)",
        inside("loop go(i: 0) { if i < 3 { go(i + 1) } else { i } }"),
    ),
    (inside("[x for x in [1]]"), "`List.map(xs, |x| ...)`", inside("List.map([1], |x| x)")),
    (
        top(COUNT.format("loop go(ys: List[Int], n: Int)", "go(xs, 0)")),
        "first value for each name, not a type: `loop go(",
        top(COUNT.format("loop go(ys: xs, n: 0)", "")),
    ),
    (
        top(
            COUNT.format("loop go(n: Int, ys: List[Int])", "go(0, xs)").replace(
                "more, n + 1", "n + 1, more"
            )
        ),
        "`fn go(` instead of `loop go(`",
        top(
            COUNT.format("fn go(n: Int, ys: List[Int])", "go(0, xs)").replace(
                "more, n + 1", "n + 1, more"
            )
        ),
    ),
    (inside("x = 1\nx += 2"), "write `x = x + 2`", inside("x = 1\nx = x + 2")),
    (inside("x = 1\nx++"), "write `x = x + 1`", inside("x = 1\nx = x + 1")),
    (inside("x = 1\nx--"), "write `x = x - 1`", inside("x = 1\nx = x - 1")),
    (inside("dbg([1] ++ [2])"), "`List.append(xs, ys)`", inside("dbg(List.append([1], [2]))")),
    (inside('x = "a"\ndbg(x ++ "b")'), '`"#{a}#{b}"`', inside('x = "a"\ndbg("#{x}b")')),
    (
        POINT + inside("p = Point(x: 1)\np.x = 2"),
        "`p2 = Type(x: ..., ..p)`",
        POINT + inside("p = Point(x: 1)\np2 = Point(x: 2, ..p)"),
    ),
    (
        top(BAD + "fn f() -> Int fails Bad {\n  throw Bad\n}"),
        "write `fail Bad`",
        top(BAD + "fn f() -> Int fails Bad {\n  fail Bad\n}"),
    ),
    (
        top(BAD + "fn f() -> Int fails Bad { raise Bad }"),
        "write `fail Bad`",
        top(BAD + "fn f() -> Int fails Bad { fail Bad }"),
    ),
    (
        PAIR + inside("try { g() } catch { 0 }"),
        "`f(x) escape { Bad(..) -> 0 }`",
        PAIR + inside("g() escape { Pair(..) -> 0 }"),
    ),
    (PAIR + inside("x = await List.length([])"), "drop `await`", inside("x = List.length([])")),
    (
        "import Std.Map\n" + inside("m = new Map()"),
        "`Map.empty()`",
        "import Std.Map\n" + inside("m: Map.Map[Int, Int] = Map.empty()"),
    ),
    (
        inside("x = 1\nif x > 1 { 1 } elif x > 0 { 2 } else { 3 }"),
        "write `else if`",
        inside("x = 1\nif x > 1 { 1 } else if x > 0 { 2 } else { 3 }"),
    ),
    (
        inside("switch (1) {\n  0 -> 1\n}"),
        "`x match {",
        inside("1 match {\n  0 -> 1\n  _ -> 2\n}"),
    ),
    (
        top("fn f(x: Int) -> Int {\n  if x > 0 then 1 else 2\n}"),
        "`if c { a } else { b }`",
        top("fn f(x: Int) -> Int {\n  if x > 0 { 1 } else { 2 }\n}"),
    ),
    (
        top("fn f(x: Int) -> Int {\n  if x > 0:\n    1\n}"),
        "`if c { a } else { b }`",
        top("fn f(x: Int) -> Int {\n  if x > 0 { 1 } else { 2 }\n}"),
    ),
    (
        inside("x = 1\ny = x > 0 ? 1 : 2"),
        "`if c { a } else { b }`",
        inside("x = 1\ny = if x > 0 { 1 } else { 2 }"),
    ),
    # Matches
    (top(ARMS.format("=> 1")), "uses `->`", top(ARMS.format("-> 1"))),
    (top(ARMS.format("when x > 1 -> 1")), "`where`", top(ARMS.format("where x > 1 -> 1"))),
    (
        top("fn f(x: Int) -> Int {\n  match x {\n    0 -> 1\n    _ -> 2\n  }\n}"),
        "`x match {`",
        top(ARMS.format("-> 1")),
    ),
    (
        top(FIRST.format("a == List.head(xs) match", "")),
        "write `== (List.head(xs) match { ... })`",
        top(FIRST.format("a == (List.head(xs) match", ")")),
    ),
    (
        top("fn f(x: Int) -> Int {\n  x match { 0 -> 1, _ -> 2 }\n}"),
        "on its own line",
        top("fn f(x: Int) -> Int {\n  x match {\n    0 -> 1\n    _ -> 2\n  }\n}"),
    ),
    (
        top(ARMS.format("->\n      if x > 0 { 1 } else { 2 }")),
        "write `-> {`",
        top(ARMS.format("-> {\n      if x > 0 { 1 } else { 2 }\n    }")),
    ),
    (
        top(ARMS.format("-> # zero\n      List.length([x])")),
        "same line as `->`",
        top(ARMS.format("-> List.length([x]) # zero")),
    ),
    (
        top("fn f(x: Option[Int]) -> Int {\n  x escape { None -> 0 }\n}"),
        "`x match { Some(v) -> ...`",
        top("fn f(x: Option[Int]) -> Int {\n  x match {\n    Some(v) -> v\n    None -> 0\n  }\n}"),
    ),
    (
        top("fn f(x: Int) -> Int {\n  x match {\n    Some(v) -> v\n    None -> 0\n  }\n}"),
        "already `Int`",
        top("fn f(x: Int) -> Int {\n  x\n}"),
    ),
    (
        PAIR + inside("g() escape { Pair(_) -> 0 }"),
        "write `Pair(..)`",
        PAIR + inside("g() escape { Pair(..) -> 0 }"),
    ),
    (
        PAIR + inside("g() escape { Pair(e) -> 0 }"),
        "write `Pair(..)`",
        PAIR + inside("g() escape { Pair(a:, b:) -> a + b }"),
    ),
    # Expressions
    (top("fn f() -> Int {\n  ...\n}"), "write it out in full", top("fn f() -> Int {\n  1\n}")),
    (inside("x =\n  1"), "same line as `=`", inside("x = 1")),
    (inside("x = 1 +\n  2"), "cannot end with `+`", inside("x = (1 +\n  2)")),
    (inside("x = True ||\n  False"), "cannot end with `||`", inside("x = (True ||\n  False)")),
    (inside("x = True\n  || False"), "cannot start with `||`", inside("x = (True\n  || False)")),
    (
        top("fn f(a: Bool) -> Bool {\n  a\n    || True\n}"),
        "cannot start with `||`",
        top("fn f(a: Bool) -> Bool {\n  (a\n    || True)\n}"),
    ),
    (
        inside("if True\n    || False {\n    1\n  } else {\n    2\n  }"),
        "cannot start with `||`",
        inside("if (True\n    || False) {\n    1\n  } else {\n    2\n  }"),
    ),
    (
        inside("1 match {\n  _ -> [1]\n} |> List.length"),
        "before `|>` in parentheses",
        inside("(1 match {\n  _ -> [1]\n}) |> List.length"),
    ),
    (inside("x = [] as List[Int]"), "`xs: List[Int] = []`", inside("x: List[Int] = []")),
    (inside("List.map([1], (x) => x + 1)"), "`|x| ...`", inside("List.map([1], |x| x + 1)")),
    (inside("List.map([1], x => x + 1)"), "`|x| ...`", inside("List.map([1], |x| x + 1)")),
    (inside("List.map([1], lambda x: x + 1)"), "`|x| ...`", inside("List.map([1], |x| x + 1)")),
    (inside("dbg(1 === 1)"), "`==` and `!=`", inside("dbg(1 == 1)")),
    (inside("dbg(List::length([1]))"), "with `.`", inside("dbg(List.length([1]))")),
    (inside("x = 3\ndbg(x ** 2)"), "write `a * a`", inside("x = 3\ndbg(x * x)")),
    (inside("dbg(8 >> 1)"), "`Int.shift_right(a, n)`", inside("dbg(Int.shift_right(8, 1))")),
    (inside("dbg(8 << 1)"), "`Int.shift_left(a, n)`", inside("dbg(Int.shift_left(8, 1))")),
    (inside("dbg(5 & 3)"), "`Int.bit_and(a, b)`", inside("dbg(Int.bit_and(5, 3))")),
    (inside("dbg(5 ^ 3)"), "`Int.bit_xor(a, b)`", inside("dbg(Int.bit_xor(5, 3))")),
    (inside("dbg(~5)"), "`Int.bit_not(a)`", inside("dbg(Int.bit_not(5))")),
    (inside("dbg(5 | 3)"), "`Int.bit_or(a, b)`", inside("dbg(Int.bit_or(5, 3))")),
    (inside("dbg(True and False)"), "write `&&`", inside("dbg(True && False)")),
    (inside("dbg(True or False)"), "write `||`", inside("dbg(True || False)")),
    (inside("dbg(not True)"), "write `!x`", inside("dbg(!True)")),
    (
        top("fn f(x: Option[Int]) -> Bool { x is None }"),
        "`Option.is_none(x)`",
        top("fn f(x: Option[Int]) -> Bool { Option.is_none(x) }"),
    ),
    (inside("t = (1, 2)\ndbg(t.0)"), "`(x, y) = t`", inside("t = (1, 2)\n(x, y) = t\ndbg(x)")),
    (
        inside("List.map([(1, 2)], |t| t.0)"),
        "as a parameter `|(x, y)| ...`",
        inside("List.map([(1, 2)], |(x, y)| x)"),
    ),
    (
        inside("dbg(List.unzip([(1, 2)]).0)"),
        "`(x, y) = ...`",
        inside("(x, y) = List.unzip([(1, 2)])\ndbg(x)"),
    ),
    (inside("t = (1, 2)\ndbg(t.first)"), "`(a, b) = t`", inside("(a, b) = (1, 2)\ndbg(a)")),
    (inside("dbg(0..3)"), "`List.range(0, n)`", inside("dbg(List.range(0, 3))")),
    (inside("xs = [1]\ndbg(xs[0])"), "`List.get(xs, 0)`", inside("xs = [1]\ndbg(List.get(xs, 0))")),
    (
        inside('x = String.split("a,b", ",")[0]'),
        "`List.get(xs, 0)`",
        inside('x = List.get(String.split("a,b", ","), 0)'),
    ),
    (inside("xs = [1]\ndbg(xs[-1])"), "`List.last(xs)`", inside("xs = [1]\ndbg(List.last(xs))")),
    (
        inside("xs = [1, 2]\ndbg(xs[1:])"),
        "`List.drop(xs, n)`",
        inside("xs = [1, 2]\ndbg(List.drop(xs, 1))"),
    ),
    (
        inside("xs = [1]\ndbg([..xs, 2])"),
        "`List.append(a, b)`",
        inside("xs = [1]\ndbg(List.append(xs, [2]))"),
    ),
    (POINT + inside("p = Point { x: 1 }"), "`Point(x: 1)`", POINT + inside("p = Point(x: 1)")),
    (inside("dbg('a')"), "double quotes", inside('dbg("a")')),
    (inside("x = 1\ndbg(`a${x}`)"), '`"text #{x}"`', inside('x = 1\ndbg("a#{x}")')),
    (inside('x = 1\ndbg(f"{x}")'), '`"#{x}"`', inside('x = 1\ndbg("#{x}")')),
    (
        inside('dbg("#{String.length(\\"a\\")}")'),
        "without `\\`",
        inside('dbg("#{String.length("a")}")'),
    ),
    (inside('dbg("a" + "b")'), "`String.append(a, b)`", inside('dbg(String.append("a", "b"))')),
    (
        inside('dbg(String.join(["a", "b"], "-") + ".")'),
        '`"#{a}#{b}"`',
        inside('dbg("#{String.join(["a", "b"], "-")}.")'),
    ),
    (inside("dbg([1] + [2])"), "`List.append(xs, ys)`", inside("dbg(List.append([1], [2]))")),
    # Names and types that exist elsewhere
    (inside("dbg(true)"), "write `True`", inside("dbg(True)")),
    (inside("dbg(false)"), "write `False`", inside("dbg(False)")),
    (inside("dbg(some(1))"), "write `Some(x)`", inside("dbg(Some(1))")),
    (
        inside("dbg(List.repeat(0, 3))"),
        "`List.map(List.range(0, n), |_| x)`",
        inside("dbg(List.map(List.range(0, 3), |_| 0))"),
    ),
    (inside("x: Option[Int] = undefined"), "write `None`", inside("x: Option[Int] = None")),
    (
        inside('print("a")'),
        "`with SystemConsole {`",
        "import Std.Console.{Console, SystemConsole}\n"
        + inside('with SystemConsole {\n  out <- Console\n  out.print_line("a")\n}'),
    ),
    (inside("dbg(len([1]))"), "`List.length(xs)`", inside("dbg(List.length([1]))")),
    (inside("x = str(1)"), '`"#{x}"`', inside('x = "#{1}"')),
    (inside('x = format("a")'), '`"#{x}"`', inside('x = "a"')),
    (inside("dbg(sum([1]))"), "`List.fold(xs", inside("dbg(List.fold([1], 0, |a, b| a + b))")),
    (inside("dbg(max([1, 2]))"), "`List.fold(xs", inside("dbg(List.fold([1, 2], 0, Int.max))")),
    (inside("dbg(min(1, 2))"), "`Int.min(a, b)`", inside("dbg(Int.min(1, 2))")),
    (inside("dbg(sorted([2, 1]))"), "`List.sort(xs)`", inside("dbg(List.sort([2, 1]))")),
    (inside("dbg(reversed([1]))"), "`List.reverse(xs)`", inside("dbg(List.reverse([1]))")),
    (inside("dbg(int(1.5))"), "`Float.truncate(x)`", inside("dbg(Float.truncate(1.5))")),
    (inside("dbg(float(1))"), "`Float.from_int(n)`", inside("dbg(Float.from_int(1))")),
    (inside('dbg(ord("a"))'), "`String.code_points(s)`", inside('dbg(String.code_points("a"))')),
    (
        inside("dbg(chr(97))"),
        "`String.from_code_point(n)`",
        inside('dbg(Option.or(String.from_code_point(97), "?"))'),
    ),
    (
        inside("m = dict()"),
        "`Map.empty()` after `import Std.Map`",
        "import Std.Map\n" + inside("m: Map.Map[Int, Int] = Map.empty()"),
    ),
    (
        inside("dbg(set([1]))"),
        "`Set.from_list(xs)` after",
        "import Std.Set\n" + inside("dbg(Set.from_list([1]))"),
    ),
    (inside("dbg(range(3))"), "`List.range(0, n)`", inside("dbg(List.range(0, 3))")),
    (
        inside('dbg(parseInt("1"))'),
        "`Int.parse(s)`",
        inside('dbg(Int.parse("1") escape { ParseError(..) -> 0 })'),
    ),
    (
        inside('dbg(parseFloat("1"))'),
        "`Float.parse(s)`",
        inside('dbg(Float.parse("1") escape { ParseError(..) -> 0.0 })'),
    ),
    (inside("dbg(Math.max(1, 2))"), "`Int.max(a, b)`", inside("dbg(Int.max(1, 2))")),
    (
        top("fn f(s: String) -> Int { JSON.parse(s) }"),
        "`Json.decode(text)`",
        "import Std.Json\nimport Std.Json.{SyntaxError}\nimport Std.Dynamic.{DecodeError}\n"
        + top("fn f(s: String) -> Int fails DecodeError | SyntaxError { Json.decode(s) }"),
    ),
    (
        "fn add(a: Int, b: Int) -> Int { a + b }\n" + inside("dbg(List.map([(1, 2)], add))"),
        "`|(a, b)| add(a, b)`",
        "fn add(a: Int, b: Int) -> Int { a + b }\n"
        + inside("dbg(List.map([(1, 2)], |(a, b)| add(a, b)))"),
    ),
    (
        top("fn f(x: Int) -> Int {\n  if x > 0 { 1 }\n}"),
        "add `else { ... }`",
        top("fn f(x: Int) -> Int {\n  if x > 0 { 1 } else { 2 }\n}"),
    ),
    (
        top("fn f(xs: List[Int]) -> (Int, Int) { (1, List.head(xs)) }"),
        "`Option.or(x, default)`",
        top("fn f(xs: List[Int]) -> (Int, Int) { (1, Option.or(List.head(xs), 0)) }"),
    ),
    (
        top("fn f(xs: List[Int]) -> Int { List.head(xs).or_fail(0) }"),
        "`Option.or(x, 0)`",
        top("fn f(xs: List[Int]) -> Int { Option.or(List.head(xs), 0) }"),
    ),
    (top("fn f(x: Int) -> String { x }"), '`"#{x}"`', top('fn f(x: Int) -> String { "#{x}" }')),
    (inside('dbg(List.length("ab"))'), "`String.length(s)`", inside('dbg(String.length("ab"))')),
    (
        "import Std.Map\n" + inside("m = Map.empty\ndbg(Map.size(Map.insert(m, 1, 1)))"),
        "add `()`, as in `Map.empty()`",
        "import Std.Map\n" + inside("m = Map.empty()\ndbg(Map.size(Map.insert(m, 1, 1)))"),
    ),
    (
        top("fn f(x: Int64) -> Bool { x < Int64.from_int(3000000000) }"),
        "`n: Int64 = 3000000000`",
        top("fn f(x: Int64) -> Bool {\n  n: Int64 = 3000000000\n  x < n\n}"),
    ),
    # These need more than the line of the error
    (
        PAIR + top("fn f() -> Option[Int] {\n  g() escape { Pair(..) -> None }\n}"),
        "`Some(f(a)) escape { Bad(..) -> None }`",
        PAIR + top("fn f() -> Option[Int] {\n  Some(g()) escape { Pair(..) -> None }\n}"),
    ),
    (
        PAIR + top("fn f() -> Bool {\n  g() escape {\n    Pair(..) -> False\n  }\n}"),
        "`{` `_ = f(a)` `True` `} escape { Bad(..) -> False }`",
        PAIR
        + top("fn f() -> Bool {\n  {\n    _ = g()\n    True\n  } escape { Pair(..) -> False }\n}"),
    ),
    (
        top(
            "fn f(n: Int) -> Int {\n"
            "  loop go(i: 0) { if i < n { go(i + 1) } else { i } }\n  go(0)\n}"
        ),
        "give the first values there, and drop this call",
        top("fn f(n: Int) -> Int {\n  loop go(i: 0) { if i < n { go(i + 1) } else { i } }\n}"),
    ),
    (inside("dbg(1.5 * 2)"), "as in `2.0`", inside("dbg(1.5 * 2.0)")),
    (
        top("fn f(x: Int) -> Float { x }"),
        "`Float.from_int(n)`",
        top("fn f(x: Int) -> Float { Float.from_int(x) }"),
    ),
    (
        top("fn f(x: Float) -> Int { x }"),
        "`Float.round(x)`",
        top("fn f(x: Float) -> Int { Float.round(x) }"),
    ),
    (
        "import Std.Array.{Array}\n" + top("fn f(a: Array[Int]) -> List[Int] { a }"),
        "`Array.to_list(a)`",
        "import Std.Array\nimport Std.Array.{Array}\n"
        + top("fn f(a: Array[Int]) -> List[Int] { Array.to_list(a) }"),
    ),
    (
        "import Std.Array.{Array}\n" + top("fn f(xs: List[Int]) -> Array[Int] { xs }"),
        "`Array.from_list(xs)`",
        "import Std.Array\nimport Std.Array.{Array}\n"
        + top("fn f(xs: List[Int]) -> Array[Int] { Array.from_list(xs) }"),
    ),
    (
        inside("loop go(i: 0) { if i < 3 { 1 + go(i + 1) } else { i } }"),
        "has to be the last step",
        inside("loop go(i: 0, n: 0) { if i < 3 { go(i + 1, 1 + n) } else { n } }"),
    ),
    # Reserved words
    (top("fn f(mod: Int) -> Int { mod }"), "`mod` is a reserved", top("fn f(m: Int) -> Int { m }")),
    (
        top("fn loop(x: Int) -> Int { x }"),
        "`loop` is a reserved",
        top("fn go(x: Int) -> Int { x }"),
    ),
    (inside("type = 1"), "`type` is a reserved", inside("kind = 1")),
]
# Emela 0.29 reads these in another way.
SINCE_0_30 = [
    (
        top("fn f() -> Int { Int.MAX }"),
        "`import Int.{MAX}`, then write `MAX`",
        "import Int.{MAX}\n" + top("fn f() -> Int { MAX }"),
    ),
    (top("fn f(x: Int[]) -> Int { 1 }"), "`List[Int]`", top("fn f(x: List[Int]) -> Int { 1 }")),
    (top("fn f(x: List[]) -> Int { 1 }"), "`List[Int]`", top("fn f(x: List[Int]) -> Int { 1 }")),
    (
        top("fn f(x: Option[Int]) -> Int {\n  x match {\n    Ok(v) -> v\n    Err(_) -> 0\n  }\n}"),
        "`Some(v)` and `None`",
        top("fn f(x: Option[Int]) -> Int {\n  x match {\n    Some(v) -> v\n    None -> 0\n  }\n}"),
    ),
]


class SpellingTests(unittest.TestCase):
    def setUp(self):
        self.emela = catalog.compiler()

    def test_every_repair_names_the_mistake_and_compiles(self):
        version = re.search(r"(\d+)\.(\d+)", catalog.output([self.emela, "--version"]))
        modern = tuple(map(int, version.groups())) >= (0, 30)
        numbered = [
            (said, place, f"{number}|{fix}", sure)
            for number, (said, place, fix, sure) in enumerate(habits.RULES)
        ]

        def attempt(case):
            number, (wrong, part, right) = case
            file = Path(tmp) / f"wrong_{number}.emel"
            file.write_text(wrong, encoding="utf-8")
            first = checker.inspect(self.emela, file, [])["diagnostics"]
            file.write_text(right, encoding="utf-8")
            return wrong, part, first, checker.compiled(self.emela, file)

        with (
            TemporaryDirectory(dir=catalog.TARGET) as tmp,
            patch.object(habits, "RULES", numbered),
            ThreadPoolExecutor(4) as pool,
        ):
            cases = SPELLINGS + SINCE_0_30 * modern
            results = list(pool.map(attempt, enumerate(cases)))
        used = set()
        for wrong, part, first, (_, rows, passed) in results:
            with self.subTest(wrong=wrong):
                self.assertTrue(first, "the compiler accepts this")
                hint = first[0].get("repairs", [{"hint": ""}])[0]["hint"]
                self.assertIn(part, hint, first[0])
                if number := re.match(r"\d+(?=\|)", hint):
                    used.add(int(number[0]))
                self.assertTrue(passed, rows)
        if modern:
            self.assertEqual(sorted(set(range(len(numbered))) - used), [], "rules without a case")


# A program with a wrong name, and what the answer has to say about it.
NAMES = [
    (inside("dbg(List.len([1]))"), ["Closest: `List.length(xs: List[A]) -> Int`"]),
    (inside("dbg([1].len())"), ["Closest: `List.length(xs: List[A]) -> Int`"]),
    (
        inside("dbg(List.size_of([1]))\ndbg(List.len([1]))\ndbg(List.size_of([2]))"),
        ["showing 1", "also missing: `len`", "fix: `List` has only: all, any", "line 3, 4"],
    ),
    (inside("m = Std.Map.empty()"), ["write `Map.empty`, without `Std.`, after `import Std.Map`"]),
    (
        "import Std.Map\n" + inside("dbg(Map.size(Std.Map.empty()))"),
        ["fix: write `Map.empty`, without `Std.`\n"],
    ),
    (top("import Std.List"), ["delete this line; `List` needs no import"]),
    (top("import Std.Jsn"), ["write `import Std.Json`"]),
    (top("import Jsn"), ["write `import Std.Json`"]),
    (inside("dbg(length([1]))"), ["name the module: `List.length`, `String.length`"]),
    (
        inside("List.fold(\n  [1],\n  init: 0,\n  f: |a, b| a + b\n)"),
        ["declared as `List.fold(xs: List[A], from: B, f: fn(B, A) -> B) -> B`"],
    ),
    (POINT + inside("p = Point(y: 1)"), ["declared as `type Point(x: Int)`"]),
    (POINT + inside("dbg(Point(x: 1).y)"), ["declared as `type Point(x: Int)`"]),
    # A name that does not exist spoils the types on its own line, and no others
    (
        inside("n: Int = List.len([1]) + 1.5"),
        ["no `len`"],
    ),
    (
        top("fn f() -> Int {\n  n = List.len([1])\n  1.5\n}"),
        ["2 errors\n", "no `len`", "expected `Int`, found `Float`"],
    ),
    (
        top("fn f() -> Int {\n  List.len([1])\n}\nfn g() -> Int {\n  1.5\n}"),
        ["2 errors\n", "no `len`", "expected `Int`, found `Float`"],
    ),
    # The place that broke the header, not the function that it belongs to
    (
        top(BAD + "fn f(x: Int) -> Int fails Bad, Worse {\n  x\n}"),
        [":3:30 ", "`fails Bad | Worse`", "mostly caused by the above"],
    ),
    # A list of the lines with the same mistake, without comments and strings
    (
        inside('let a = 1\nlet b = 2 # let c = 3\ndbg("\\n let d = 4")\nlet e = 5'),
        ["write `a = 1`, without `let`", "same mistake again on line 3, 5\n"],
    ),
    (inside("x = 1 // a\n" * 30), ["line 3, 4, 5, 6, 7, ", ", 20, 21, 22 …"]),
    # Different spellings that can never be right, all in one answer
    (
        top("fn f(xs: List[Int]) -> Int {\n  let n = 0\n  for x in xs { n += x }\n  return n\n}"),
        [
            "showing 3",
            "write `n = 0`, without `let`",
            "no `while` or `for ... in`",
            "drop `return`",
        ],
    ),
]

# A program, what the answer has to show at once, and what it must leave out.
# Every mistake that is left out costs the reader one more round.
CHOICES = [
    # Mistakes that have nothing to do with each other, of every kind
    (
        top(
            "fn a(x: Int) -> Int {\n  let y = x\n  y\n}\n"
            "fn b(x: Int) -> Int {\n  List.len([x])\n}\n"
            'fn c() -> Int {\n  n = 1\n  "one"\n}\nfn d() -> Bool { true }'
        ),
        ["showing 4", "without `let`", "no `len`", "expected `Int`, found `String`", "`True`"],
        [],
    ),
    # A broken header takes its body and its callers along, and nothing else
    (
        top("fn f(x: Int): Int {\n  y = x\n  y\n}\nfn g() -> Int { f(1) }\nfn h() -> Int { 1.5 }"),
        ["`-> Int {`", "expected `Int`, found `Float`"],
        ["`f`", "`x`", "`y`"],
    ),
    # A broken line takes the names that it makes along, not the mistakes further down
    (
        top(
            "fn f(xs: List[Int]) -> Int {\n  n = xs[0]\n  m = n + 1\n  k = m * 2\n"
            "  k + List.len(xs)\n}"
        ),
        ["`List.get(xs, 0)`", "no `len`"],
        ["cannot find value"],
    ),
    # Only its name is missing in other functions, not what it has inside
    (
        top("fn f(x: Int): Int {\n  y = x\n  y\n}\nfn g(x: Int) -> Int {\n  f(x) + y\n}"),
        ["`-> Int {`", "cannot find value `y`"],
        ["`f`"],
    ),
    # It also cuts a block short. What the block around it has is not missing
    (
        top(
            "fn f(ps: List[(Int, Int)]) -> List[(Int, Int)] {\n  List.sort_by(ps, |a, b| {\n"
            "    if a.0 < b.0 { Less } else { Greater }\n  })\n}"
        ),
        ["a tuple has no `.0`", "same mistake again on line 3\n"],
        ["cannot find value"],
    ),
    # The name of another function or another arm is missing here. That is a mistake of its own
    (
        top("fn f(x: Int) -> Int {\n  y = x +\n  y\n}\nfn g(x: Int) -> Int {\n  x + y\n}"),
        ["cannot end with `+`", "choice_5.emel:6:7 E2101 cannot find value `y`"],
        [],
    ),
    (
        top("fn f(x: Option[Int]) -> Int {\n  x match {\n    Some(v) -> v,\n    None -> v\n  }\n}"),
        ["on its own line, without `,`", "cannot find value `v`"],
        ["more"],
    ),
    # An arm with its value on the next line, however long that is
    (
        top(
            "fn f(x: Int) -> Int {\n  x match {\n"
            "    0 ->\n      if x > 1 {\n        1\n      } else {\n"
            "        2\n      }\n    _ -> 3\n  }\n}"
        ),
        ["write `-> {`", "showing 1", "mostly caused by the above"],
        ["E1109"],
    ),
    # One repair, one entry, with the other places
    (
        top(COUNT.format("loop go(ys: List[Int], n: Int)", "go(xs, 0)"))
        + COUNT.format("loop go(n: Int, ys: List[Int])", "go(0, xs)").replace("fn f", "fn g"),
        ["showing 1", "first value for each name", "same mistake again on line 12\n"],
        ["`go` exists only", "cannot find value"],
    ),
    (
        "import Std.Map\n" + inside("m = Map.empty\na = Map.insert(m, 1, 2)\nb = Map.size(m)"),
        ["add `()`, as in `Map.empty()`", "same mistake again on line 5\n"],
        ["more"],
    ),
    # `false` in a pattern of a broken line is no name that the line would have made
    (
        top(
            "fn f(p: (Bool, List[Int])) -> List[Int] {\n  p match {\n    (false, xs) -> xs ++ [1]\n"
            "    (_, xs) -> xs\n  }\n}\nfn g() -> Bool { false }"
        ),
        ["there is no `++`", "write `False`", "same mistake again on line 3\n"],
        ["not reported yet"],
    ),
    # What the compiler has not read yet, but the source already shows
    (
        "import Std.Map\n"
        + top(
            "fn f(m: Map[String, Int]): Bool {\n  true\n}\nfn g(b: Bool) -> Bool {\n  true && b\n}"
        ),
        ["`-> Bool {`", "`import Std.Map.{Map}`", "write `True`"],
        [],
    ),
    (
        top("fn f(a: (Int, Int)) -> Bool {\n  if a.0 > 1 {\n    true\n  } else { False }\n}"),
        [
            "showing 1",
            "a tuple has no `.0`",
            "`true` (not reported yet)\n  true\nfix: write `True`",
        ],
        ["False`"],
    ),
    # `escape` gives two types, and every place that uses the value says so again
    (
        PAIR
        + top(
            "fn f() -> Int {\n  r = g() escape { Pair(..) -> None }\n"
            "  r match {\n    Some(v) -> v\n"
            "    None -> 0\n  }\n}"
        ),
        ["showing 1", "`Some(f(a)) escape { Bad(..) -> None }`"],
        ["without `match`"],
    ),
    # A match on the wrong value: its arms are wrong too
    (
        top(FIRST.format("a == List.head(xs) match", "")),
        ["showing 1", "`== (List.head(xs) match { ... })`"],
        ["`Option.or", "without `match`"],
    ),
]
# A test asks for a name that the module does not have. Every use of it says so again
LACKS = {
    "src/main.emel": "pub fn old() -> Int { 1 }\n" + MAIN,
    "test/main_test.emel": (
        "import Main.{old, young}\n@test\nfn one() {\n"
        "  assert young(old()) == 1\n  assert young(2) == 2\n}\n"
    ),
}

TOML = '[pome]\nname = "github.com/example/sample"\nversion = "0.1.0"\nemela = "0.29.2"\n'
HELPER = """pub type Size(
  wide: Int,
  high: Int,
)

pub fn area(
  size: Size,
) -> Int {
  size.wide * size.high
}

pub enum Color {
  Red
  Mixed(r: Int)
}

pub const LIMIT: Int = 3

fn hidden() -> Int { 3 }
"""
# Not in the `[dependencies]` of the checked project, so the advice must not name them
ABSENT = [
    "import Data\n" + MAIN,
    inside("dbg(chunks([1, 2], 1))"),
    inside("dbg(Grid.offset(1, 1, 0, 0))"),
]
# The same questions about modules of the project itself. HELPER is src/deep/helper.emel, and
# src/other/helper.emel has the same last name.
IMPORTS = "import Deep.Helper\nimport Deep.Helper.{Size}\n"
OWN = [
    (IMPORTS + inside("dbg(Helper.area(Size(wide: 1, high: 2)))"), ["ok"]),
    (IMPORTS + inside("Helper.hidden()"), ["write `pub fn hidden` in src/deep/helper.emel"]),
    (
        IMPORTS + inside("Helper.width()"),
        ["declare `width` as `pub` in src/deep/helper.emel, or use what it has: Size, area, Color"],
    ),
    (IMPORTS + inside("Helper.area(shape: 1)"), ["declared as `fn area(size: Size) -> Int`"]),
    (IMPORTS + inside("Size(wide: 1, tall: 2)"), ["declared as `type Size(wide: Int, high: Int)`"]),
    (
        IMPORTS + inside("dbg(Helper.LIMIT)"),
        ["add `import Deep.Helper.{LIMIT}`, then write `LIMIT`"],
    ),
    (
        IMPORTS + inside("Helper.other()"),
        ["`other` is in `Other.Helper`: write `import Other.Helper`"],
    ),
    (inside("Helper.area(1)"), ["add `import Deep.Helper`\n"]),
    (inside("Helper.other()"), ["add `import Other.Helper`\n"]),
    (inside("area(1)"), ["add `import Deep.Helper.{area}`\n"]),
    (top("fn f(x: Size) -> Int { 1 }"), ["add `import Deep.Helper.{Size}`\n"]),
    (
        top("fn f(x: Int) -> Int {\n  x match {\n    Red -> 1\n    _ -> 2\n  }\n}"),
        ["add `import Deep.Helper.{Red}`\n"],
    ),
    (top("import Helper"), ["write `import Deep.Helper`\n"]),
]

PASSES = "@test\nfn adds() {\n  assert 1 + 1 == 2\n}\n"
FAILS = "@test\nfn doubles() {\n  dbg([1, 2])\n  assert 2 * 2 == 5\n}\n"
# The tests of a project, the exit code, and what the answer has to say about them.
RUNS = {
    "pass": (PASSES, 0, ["ok: 1 test passed\n"]),
    "fail": (
        PASSES + FAILS,
        1,
        ["failed: 1 of 2 tests\nsrc/main.emel:8:3 doubles: 2 * 2 == 5\n  left: 4\n  right: 5\n"]
        + ["dbg printed:\n  [1, 2]\n", "Change an expected value only if the task says"],
    ),
    "many": (
        "".join(f"@test\nfn t{n}_test() {{\n  assert {n} == 99\n}}\n" for n in range(10)),
        1,
        ["failed: 10 of 10 tests\n", " t7_test: ", "+2 more: t8_test, t9_test\n"],
    ),
    "long": (
        (
            "@test\nfn all_same() {\n  assert List.map(List.range(0, 900), |x| if x == 700 { 0 } "
            "else { x }) == List.range(0, 900)\n}\n"
        ),
        1,
        ["699, 0, 701", "699, 700, 701"],
    ),
    "none": ("", 1, ["failed: there are no tests to run\n", "marked `@test`"]),
    "stops": (
        (
            'error Lost\n@test\nfn panics() {\n  panic("no")\n}\n'
            "@test\nfn loses() -> () fails Lost {\n  fail Lost\n}\n"
        ),
        1,
        ["failed: 2 of 2 tests\n", "panics: defect: no\n", "loses: error: Lost\n"],
    ),
    "deep": (
        (
            "fn down(n: Int) -> Int {\n  if n == 0 { 0 } else { 1 + down(n - 1) }\n}\n"
            "@test\nfn goes_down() {\n  assert down(10000000) == 1\n}\n"
        ),
        1,
        ["fix: the recursion is too deep; make the repeated call the last step"],
    ),
    "grows": (
        (
            "fn grow(xs: List[Int]) -> Int {\n  grow([1, ..xs])\n}\n"
            "@test\nfn grows() {\n  assert grow([]) == 0\n}\n"
        ),
        1,
        ["grows: the test runner exited", "\nfix: it ran out of memory; look for a list"],
    ),
    "endless": (
        "fn spin(n: Int) -> Int {\n  spin(n + 1)\n}\n"
        + PASSES
        + "@test\nfn spins() {\n  assert spin(0) == 0\n}\n",
        1,
        ["failed: the tests did not end in 2 seconds\nfix: look for a loop or recursion"],
    ),
    "flood": (
        (
            'fn shout(n: Int) -> Int {\n  dbg("again and again and again")\n  shout(n + 1)\n}\n'
            "@test\nfn shouts() {\n  assert shout(0) == 0\n}\n"
        ),
        1,
        ["failed: the tests printed more than 4 MB\nfix: ", "stops, in the first test\n"],
    ),
    # The type check comes first: these tests never run
    "broken": (
        PASSES + "fn f() -> Int { True }\n",
        1,
        ["failed: 1 error\nsrc/main.emel:5:17 E3001"],
    ),
}


def sample(folder, files):
    for name, content in {"Pome.toml": TOML, **files}.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(content, encoding="utf-8")
    return folder


def running(folder):
    """The processes that still mention a folder."""
    listed = subprocess.run(
        ["ps", "axww", "-o", "command"], capture_output=True, text=True, check=True
    )
    return [line for line in listed.stdout.splitlines() if str(folder) in line]


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.emela = catalog.compiler()
        tmp = TemporaryDirectory(dir=catalog.TARGET, prefix="check ")
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def cli(self, *args, rc=0, stdin="", **options):
        done = subprocess.run(
            [catalog.ROOT / "api", "check", *map(str, args)],
            input=stdin,
            cwd=catalog.TARGET,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
            **options,
        )
        self.assertEqual(done.returncode, rc, (done.stdout, done.stderr))
        return done.stdout if rc < 2 else done.stderr

    def says(self, text, parts):
        for part in parts:
            self.assertIn(part, text)

    def test_wrong_names_are_answered_with_real_ones(self):
        def attempt(case):
            number, (code, parts) = case
            file = self.folder / f"wrong_{number}.emel"
            file.write_text(code, encoding="utf-8")
            result = checker.inspect(self.emela, file, [])
            return parts, "\n".join(checker.text(result)) + "\n"

        with ThreadPoolExecutor(4) as pool:
            for parts, text in pool.map(attempt, enumerate(NAMES)):
                with self.subTest(text=text):
                    self.says(text, parts)

    def test_everything_wrong_is_shown_and_nothing_that_follows(self):
        def attempt(case):
            number, (code, *_) = case
            file = self.folder / f"choice_{number}.emel"
            file.write_text(code, encoding="utf-8")
            return "\n".join(checker.text(checker.inspect(self.emela, file, []))) + "\n"

        with ThreadPoolExecutor(4) as pool:
            answers = list(pool.map(attempt, enumerate(CHOICES)))
        for (code, shown, left_out), text in zip(CHOICES, answers):
            with self.subTest(code=code, text=text):
                self.says(text, shown)
                for part in left_out:
                    self.assertNotIn(part, text)
        text = self.cli(sample(self.folder / "lacks", LACKS), rc=1)
        self.says(text, ["showing 1", "declare `young` as `pub` in src/main.emel", "has: old"])

    def test_names_of_the_project_itself(self):
        others = {
            "src/deep/helper.emel": HELPER,
            "src/other/helper.emel": "pub fn other() -> Int { 1 }\n",
        }
        for code, parts in OWN:
            folder = sample(self.folder / "own", {"src/main.emel": code, **others})
            text = "\n".join(checker.text(checker.inspect(self.emela, folder, []))) + "\n"
            with self.subTest(text=text):
                self.says(text, parts)

    def test_advice_names_only_what_the_project_can_import(self):
        folder = self.folder / "alone"
        for code in ABSENT:
            sample(folder, {"src/main.emel": code})
            self.assertNotIn("fix: ", self.cli(folder, rc=1), code)
        # A module on stdin may use the bundled libraries
        self.says(self.cli("-", stdin=ABSENT[1], rc=1), ["use `Data.chunks` (`import Data`)"])

    def test_run_reports_what_the_tests_did(self):
        small = {**os.environ, "NODE_OPTIONS": "--max-old-space-size=64"}

        def attempt(case):
            name, (code, rc, parts) = case
            folder = sample(self.folder / name, {"src/main.emel": code + MAIN})
            limit = ["--timeout", 2 if name == "endless" else 30]
            return folder, parts, self.cli(folder, "--run", *limit, rc=rc, env=small)

        with ThreadPoolExecutor(4) as pool:
            for folder, parts, text in pool.map(attempt, RUNS.items()):
                with self.subTest(text=text):
                    self.says(text, parts)
                    self.assertLess(len(text), 1200)
                    self.assertNotIn("node::", text)
                    self.assertEqual(running(folder), [])

    def test_a_stopped_run_says_where_to_look(self):
        folder = sample(self.folder, {"src/main.emel": PASSES + MAIN})
        for out, stopped, parts in [
            ("running 2 tests\ntest adds ... ok\n", "time", ["in the test after `adds`. If it is"]),
            ("running 2 tests\n", "time", ["in the first test. If it is only slow"]),
            ("", "time", ["in the first test. If it is only slow"]),
            ("running 2 tests\ntest adds ... ok\n", None, ["the tests ended without a result"]),
        ]:
            with self.subTest(out=out), patch.object(checker, "bounded") as run:
                run.return_value = (out, "", 1, stopped)
                result = checker.inspect(self.emela, folder, [], run=True, timeout=7)
                self.assertFalse(result["ok"])
                self.says("\n".join(checker.text(result)), parts)

    def test_a_killed_check_takes_its_tests_along(self):
        folder = sample(self.folder, {"src/main.emel": RUNS["endless"][0] + MAIN})
        command = [catalog.ROOT / "api", "check", folder, "--run"]
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as check:
            until = time.monotonic() + 20
            while not any("emela_test" in line for line in running(folder)):
                self.assertLess(time.monotonic(), until, "the tests never started")
                time.sleep(0.05)
            check.terminate()
        self.assertEqual(check.returncode, 143)
        self.assertEqual(running(folder), [])

    def test_a_file_a_folder_or_the_project(self):
        files = {
            "src/main.emel": MAIN,
            "src/deep/one.emel": PASSES,
            "test/whole_test.emel": PASSES.replace("adds", "adds_too"),
        }
        folder = sample(self.folder / "whole", files)
        for path in (folder, folder / "src/deep", folder / "src/deep/one.emel"):
            self.assertEqual(self.cli(path), "ok\n")
            self.assertEqual(self.cli(path, "--run"), "ok: 2 tests passed\n")
        alone = self.folder / "alone.emel"
        alone.write_text(PASSES, encoding="utf-8")
        self.assertEqual(self.cli(alone, "--run"), "ok: 1 test passed\n")
        self.assertEqual(self.cli("-", "--run", stdin=PASSES), "ok: 1 test passed\n")
        (folder / "test/whole_test.emel").write_text(
            "@test\nfn bad() {\n  assert len([1]) == 1\n}\n"
        )
        for more in ([], ["--run"]):
            text = self.cli(folder, *more, rc=1)
            self.says(text, ["test/whole_test.emel:3:10", "`List.length(xs)`"])

    def test_json_has_the_same_answer(self):
        folder = sample(self.folder, {"src/main.emel": PASSES + FAILS + MAIN})
        answer = json.loads(self.cli(folder, "--json"))
        self.assertEqual(answer, {"ok": True, "summary": "ok", "total": 0, "diagnostics": []})
        answer = json.loads(self.cli(folder, "--json", "--run", rc=1))
        self.assertEqual(answer["summary"], "failed: 1 of 2 tests")
        self.assertEqual(
            {k: answer["tests"][k] for k in ("passed", "failed")}, {"passed": 1, "failed": 1}
        )
        failure = answer["tests"]["failures"][0]
        self.assertEqual(
            (failure["name"], failure["left"], failure["right"]), ("doubles", "4", "5")
        )
        wrong = inside("let a = 1\nlet b = 2")
        answer = json.loads(self.cli("-", "--json", stdin=wrong, rc=1))
        row = answer["diagnostics"][0]
        self.assertFalse(answer["ok"])
        self.assertEqual(
            (row["code"], row["source"], row["also"]), ("E1102", "let a = 1", ["src/main.emel:3"])
        )
        self.assertEqual(
            row["repairs"], [{"action": "rewrite", "hint": "write `a = 1`, without `let`"}]
        )

    def test_limit_counts_mistakes_and_failed_tests(self):
        kinds = ("Int", "Float", "()", "List[Int]", "Option[Int]", "Ordering")
        kinds += ("(Int, Int)", "fn() -> Int", "List[String]", "Option[String]")
        wrong = "".join(f"fn f{n}() -> {kind} {{ True }}\n" for n, kind in enumerate(kinds)) + MAIN
        self.says(self.cli("-", stdin=wrong, rc=1), ["10 errors, showing 8\n", "\n+2 more\n"])
        self.says(self.cli("-", "--limit", 10, stdin=wrong, rc=1), ["failed: 10 errors\n"])
        many = RUNS["many"][0] + MAIN
        self.says(self.cli("-", "--run", "--limit", 1, stdin=many, rc=1), ["+9 more: t1_test"])

    def test_exit_code_2_means_that_nothing_was_checked(self):
        folder = sample(self.folder, {"src/main.emel": PASSES + MAIN})
        self.cli(folder, "--test", rc=2)
        self.cli(folder, "--timeout", 5, rc=2)
        self.cli(folder, "--run", "--timeout", 0, rc=2)
        self.cli(folder, folder, rc=2)
        self.cli("-", "--run", rc=2)
        self.says(self.cli(folder / "nothing", rc=2), ["not found"])
        empty = self.folder / "empty"
        empty.mkdir()
        (empty / "Pome.toml").write_text("")
        self.assertTrue(self.cli(empty, rc=2))
        bare = {**os.environ, "EMELA": self.emela, "EMELA_AI_PYTHON": sys.executable}
        bare["PATH"] = "/usr/bin:/bin"
        self.assertEqual(self.cli(folder, env=bare), "ok\n")
        if not any(Path(place, "node").exists() for place in ("/usr/bin", "/bin")):
            self.says(self.cli(folder, "--run", env=bare, rc=2), ["`node` not found"])


class PlaceTests(unittest.TestCase):
    def test_an_error_without_a_line_is_a_mistake_of_its_own(self):
        def error(at, code):
            return {"at": at, "code": code, "severity": "error", "message": "m", "notes": []}

        with TemporaryDirectory() as tmp:
            (Path(tmp) / "src").mkdir()
            (Path(tmp) / "src/main.emel").write_text("fn f() -> Int {\n  let x = 1\n  x\n}\n")
            rows = [
                error("src/main.emel:2:3", "E1102"),
                error("src/main.emel", "E7"),
                error("", "E8"),
            ]
            picked, hidden, _ = checker.choose(rows, checker.Places(tmp), checker.SHOWN)
        self.assertEqual([m.row["code"] for m in picked], ["E1102", "E7", "E8"])
        self.assertEqual(hidden, 0)


class MaskTests(unittest.TestCase):
    def test_only_code_stays_and_columns_do_not_move(self):
        for text, code in {
            'a = "let # x" # let': 'a = "       "      ',
            'a = "#{f("b")} c"': 'a = "  f(" ")   "',
            'a = "#{g({ x })}" + b': 'a = "  g({ x }) " + b',
            'a = "\\"let" + b': 'a = "     " + b',
            'a = """let\n"let" """ + b': 'a = """   \n      """ + b',
            'a = "open\nlet b': 'a = "    \nlet b',
            "日本 # 語": "日本    ",
        }.items():
            with self.subTest(text=text):
                self.assertEqual(habits.mask(text), code)


if __name__ == "__main__":
    unittest.main()
