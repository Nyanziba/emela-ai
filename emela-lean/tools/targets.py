"""Differential tests against the separately built, pinned compiler and three hosts."""
import difflib
from pathlib import Path
import shutil
import subprocess
import tempfile

from extract import ROOT, EMELA, FOLD, OPS as INFIX, only, require

TESTS = ROOT / "tests"
COMPILER = EMELA / "target/debug/emela"
TYPES = ("Int", "Int64", "UInt8", "UInt", "UInt64")
OPS = ("+", "-", "*", "/", "%", "==", "!=", "<", "<=", ">", ">=")


def run(cmd, cwd=ROOT, timeout=120, stdin=None, env=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, input=stdin, env=env)


def ok(cmd, **kwargs):
    proc = run(cmd, **kwargs)
    require(proc.returncode == 0, f"{cmd}: exit {proc.returncode}\n{proc.stdout[:2400]}\n{proc.stderr[-3000:]}")
    return proc.stdout


def operand(n):
    # The magnitude of MIN on its own would cause E3004.
    if n in ("-2147483648", "-9223372036854775808"):
        return f"({int(n)+1} - 1)"
    return n


def oracle(name, *args, stdin=None):
    return ok(["lake", "env", "lean", "-DwarningAsError=true", "--run",
               f"tests/{name}.lean", *args], timeout=300, stdin=stdin).splitlines()


def driver(test, tmp, packages, stdin=None, source=None, tree=EMELA):
    build = tree / "target/debug"
    args = [arg for name in packages for arg in ("--extern", f"{name}={build}/lib{name}.rlib")]
    runner = Path(tmp) / test
    ok(["rustc", "--edition=2024", "-Dwarnings", source or TESTS / (test + ".rs"), *args,
        "-L", f"dependency={build}/deps", "-o", runner], cwd=tree)
    return ok([runner], cwd=tmp, stdin=stdin, timeout=300)


def range_check():
    from intervals import BOUNDS
    expected = oracle("RangesOracle")
    keys = [" ".join(row.split()[:3]) for row in expected]
    require(len(keys) == len(set(keys)) == 2 * 36 ** 2, "incomplete range oracle")
    # Call of_expr through the original emela-core library. Only the private
    # in_bounds predicate needs to be compiled in the test crate.
    source = (EMELA / BOUNDS).read_text()
    body = only(r"^fn in_bounds\(.*?^\}", source, "in_bounds")[0]
    with tempfile.TemporaryDirectory(prefix="emela-ranges-") as tmp:
        path = Path(tmp) / "ranges.rs"
        path.write_text((TESTS / "ranges.rs").read_text() + "\n" + body + "\n")
        actual = driver("ranges", tmp, ["emela_core"], "\n".join(keys) + "\n", path).splitlines()
    require(len(actual) == len(expected), "missing range results")
    for got, wanted in zip(actual, expected):
        require(got == wanted, f"range: {got!r}, expected {wanted!r}")
    print(f"emela-core: {len(actual)} pairs of intervals, five arithmetic transfers, join, meet and bounds")


def counter_check():
    expected = oracle("CounterOracle")
    keys = [row.rsplit(" ", 1)[0] for row in expected]
    require(len(keys) == len(set(keys)) == 2 * (5**3 + 8) * 6 * 4, "incomplete induction cases")
    with tempfile.TemporaryDirectory(prefix="emela-counters-") as tmp:
        actual = driver("counters", tmp, ["emela_core"], "\n".join(keys) + "\n").splitlines()
    require(len(actual) == len(expected), "missing induction results")
    for got, wanted in zip(actual, expected):
        require(got == wanted, f"iterations: {got!r}, expected {wanted!r}")
    print(f"emela-core: {len(actual)} counter estimates including unknown results")


def upstream_tests():
    from sources import build_env
    suites = ("analysis::ranges::", "fusion::array::", "reduce::bounds::")
    log = ok(["cargo", "test", "--locked", "-p", "emela-core", "--test", "tests", "--", *suites],
             cwd=EMELA, timeout=600, env=build_env())
    for suite in suites:
        passed = [line for line in log.splitlines() if line.startswith("test " + suite) and line.endswith(" ... ok")]
        require(passed, f"missing successful emela-core suite {suite}\n{log[:1000]}")
        print(f"emela-core {suite} {len(passed)} tests passed")


def match_check():
    expected = oracle("MatchOracle")
    keys = [row.split("\t")[0] for row in expected]
    total = sum(width**depth for width in (18, 14, 8) for depth in range(4)) + 2
    require(len(keys) == len(set(keys)) == total + 8 and sum(x.startswith("finite ") for x in keys) == 8,
            "incomplete pattern matrix")
    with tempfile.TemporaryDirectory(prefix="emela-match-") as tmp:
        actual = driver("matches", tmp, ["emela_types"], "\n".join(keys) + "\n").splitlines()
    require(len(expected) == len(actual), "missing match results")
    for got, wanted in zip(actual, expected):
        require(got == wanted, f"check_match: {got!r}, expected {wanted!r}")
    print(f"emela-types: {total} arm lists plus 8 finite alternatives, redundant indices, 64-example cap")


def byte_program(count, wildcard):
    arms = "".join(f"    {n} -> {n}\n" for n in range(count))
    if wildcard:
        arms += "    _ -> -1\n"
    return ("fn by_byte(x: UInt8) -> Int {\n  x match {\n" + arms +
            "  }\n}\n\nfn main() {\n  dbg(by_byte(23))\n  ()\n}\n")


def byte_and_features():
    import re
    flags = re.findall(r"^ +--experimental-([a-z-]+)", ok([COMPILER, "check", "--help"]), re.M)
    require(set(flags) == {"option-error-operators", "ensure"}, f"changed switches: {flags}")
    with tempfile.TemporaryDirectory(prefix="emela-byte-") as tmp:
        root = Path(tmp)
        (root / "src").mkdir()
        src = root / "src/main.emel"
        manifest = root / "Pome.toml"
        manifest.touch()
        for n in (255, 256):
            for fallback in (False, True):
                src.write_text(byte_program(n, fallback))
                p = run([COMPILER, "check", root])
                require(p.returncode == (0 if fallback else 1) and ("E3102" in p.stderr) == (not fallback)
                        and "W3101" not in p.stderr, f"byte match {n}, {fallback}: {p.stderr}")
                if not fallback:
                    require("`_`" in p.stderr, "unexpected missing byte witness")
        src.write_text("fn main() {\n  x: UInt8 = 255\n  dbg(x)\n  ()\n}\n")
        for key, value, codes in [
                ("unsigned-int", "true", ["W2304"]), ("unsigned-int", "false", ["W2304"]),
                ("option-error-operators", "true", []), ("ensure", "false", []),
                ("markup", "true", ["W2304"]), ("markup", "false", ["W2304"]),
                ("markup", '"yes"', ["W2304", "W2305"]),
                ("capture-checking", "false", ["W2304"]),
                ("unknown", '"yes"', ["W2304", "W2305"]), ("ensure", "1", ["W2305"])]:
            manifest.write_text(f"[experimental]\n{key} = {value}\n")
            p = run([COMPILER, "check", root])
            warnings = sorted(re.findall(r"warning\[(W\d+)\]", p.stderr))
            require(p.returncode == 0 and warnings == codes, f"{key}={value}: {p.stderr}")
        manifest.write_text("")
        p = run([COMPILER, "check", "--experimental-unsigned-int", root])
        require(p.returncode == 0 and "W2304" in p.stderr and "stable" in p.stderr, p.stderr)
        p = run([COMPILER, "check", "--experimental-markup", root])
        require(p.returncode == 0 and p.stderr.count("W2304") == 1 and
                "unknown experimental feature `markup`" in p.stderr, p.stderr)
    print("UInt8: 255/256 arms with and without wildcard, ten settings, stable and unknown flags")


def public_apis():
    with tempfile.TemporaryDirectory(prefix="emela-tools-") as tmp:
        print(driver("tools", tmp, ["emela_resolve", "emela_pome", "emela_driver", "emela_lsp"]),
              end="", flush=True)


def numeral_check():
    from extract import TYPES as TYPE_SOURCE
    from itertools import product
    chars = "0129bBxXfF_a"
    words = {"".join(row) for n in range(1, 5) for row in product(chars, repeat=n)}
    words.update(("0x1.5", "0B101", "0xFFg", "0b101_", "0b1__0__", "0x_1", "０", "1e9",
                  "1..2", "１２", "1x9", "-1", "3px", "1.0e9", "0o17", "001_23"))
    for bits in [8, 31, 32, 63, 64, 127, 128]:
        for n in [2**bits-1, 2**bits, 2**bits+1]:
            for fmt in ("d", "#b", "#x", "#_x", "_d", "#_b"):
                words.add(format(n, fmt))
    inputs = sorted(words)
    data = "\n".join(inputs) + "\n"
    expected = oracle("NumeralOracle", stdin=data)
    body = only(r"^fn int_literal_fits\(.*?^\}", (EMELA / TYPE_SOURCE).read_text(), "literal fits")[0]
    with tempfile.TemporaryDirectory(prefix="emela-literals-") as tmp:
        path = Path(tmp) / "numerals.rs"
        path.write_text((TESTS / "numerals.rs").read_text() + "\n" + body + "\n")
        actual = driver("numerals", tmp, ["emela_syntax", "emela_resolve"], data, path).splitlines()
    require(len(actual) == len(expected) == len(inputs), "incomplete literal results")
    for word, got, wanted in zip(inputs, actual, expected):
        require(got == wanted, f"integer {word!r}: {got!r}, expected {wanted!r}")
    print(f"emela-syntax + resolve + range predicate: {len(inputs)} integer candidates, both signs, five types")


def layout_check():
    rows = oracle("LayoutOracle")
    keys = [row.rsplit("\t", 1)[0] for row in rows]
    require(len(keys) == len(set(keys)) == 2 * 5 * (18 * 42 + 2), "incomplete continuation cases")
    with tempfile.TemporaryDirectory(prefix="emela-layout-") as tmp:
        actual = driver("layout", tmp, ["emela_syntax"], "\n".join(keys) + "\n").splitlines()
    require(len(actual) == len(rows), "incomplete line classifications")
    for got, want in zip(actual, rows):
        require(got == want, f"line continuation: {got!r}, expected {want!r}")
    print(f"emela-syntax: {len(keys)} newline classifications and source reconstruction checks")


def parser_check():
    expected = oracle("PrattOracle")
    count = sum(len(INFIX) ** n for n in range(1, 5))
    inputs = [row.split("\t", 1)[0] for row in expected]
    require(len(expected) == count == len(set(inputs)), "incomplete parser oracle")
    operators = set(INFIX.values())
    for chain in inputs:
        words = chain.split()
        require(3 <= len(words) <= 9 and len(words) % 2 == 1 and
                all(op in operators for op in words[1::2]) and
                words[::2] == [f"x{i}" for i in range(len(words)//2 + 1)],
                "bad parser input: " + chain)
    with tempfile.TemporaryDirectory(prefix="emela-parse-") as tmp:
        actual = driver("parse", tmp, ["emela_syntax"], stdin="\n".join(inputs) + "\n").splitlines()
    require(len(actual) == count, "incomplete syntax output")
    for got, wanted in zip(actual, expected):
        require(got == wanted, f"emela_syntax: {got!r}, expected {wanted!r}")
    print(f"emela_syntax: {count} chains, tree shapes and chained comparisons agree", flush=True)


def rust_folds(vectors):
    # Use the real dispatch, casts, operator functions and deopt paths. Only
    # the data constructors and the driver are supplied by the test harness.
    src = (EMELA / FOLD).read_text()
    outcome = only(r"^enum Outcome \{.*?^\}", src, "Outcome")[0]
    body = only(r"^fn fold_binary\(.*?^fn compare_bool\(.*?^\}", src, "fold_binary")[0]
    byte = oracle("Oracle", "uint8")
    require(len(byte) == 256 ** 2, "incomplete UInt8 oracle")
    for i, line in enumerate(byte):
        require(line.startswith(f"UInt8\t{i // 256}\t{i % 256}\t"), "UInt8 pair missing")
    cases = [*vectors, *byte]
    for x in ("true", "false"):
        for y in ("true", "false"):
            equality = "True,False" if x == y else "False,True"
            cases.append(f"Bool\t{x}\t{y}\tkeep,keep,keep,keep,keep,{equality},keep,keep,keep,keep")
    inputs = "".join(line.rsplit("\t", 1)[0] + "\n" for line in cases)
    with tempfile.TemporaryDirectory(prefix="emela-fold-") as tmp:
        path = Path(tmp)
        (path / "fold_body.rs").write_text(outcome + "\n" + body + "\n")
        shutil.copyfile(TESTS / "fold.rs", path / "fold.rs")
        ok(["rustc", "--edition=2024", "-Dwarnings", "fold.rs", "-o", "driver"], cwd=path)
        actual = ok([path / "driver"], cwd=path, stdin=inputs).splitlines()
    require(len(actual) == len(cases), "Rust fold driver omitted rows")
    for got, wanted in zip(actual, cases):
        require(got == wanted, f"fold_binary: {got!r}, expected {wanted!r}")
    print(f"Rust fold_binary: {len(vectors)} rows, all 65536 UInt8 pairs, 4 Bool pairs passed",
          flush=True)


def arithmetic():
    vectors = oracle("Oracle")
    require(len(vectors) == 309, "incomplete Lean oracle output")
    functions = []
    for ty in TYPES:
        parts = [f"#{{x {op} y}}" for op in OPS]
        div = ",".join(parts[3:5])
        whole = ",".join(parts[:3] + ["#{qr}"] + parts[5:])
        functions.append(f'fn row_{ty.lower()}(x: {ty}, y: {ty}) -> String {{\n'
                         f'  qr = if y == 0 {{ "zero,zero" }} else {{ "{div}" }}\n'
                         f'  "{whole}"\n}}')
    calls = ["fn matrix() -> () uses { Console } {", "  c <- Console"]
    expected = []
    seen = set()
    for row in vectors:
        ty, x, y, values = row.split("\t")
        require(ty in TYPES and len(values.split(",")) == len(OPS), "malformed row: " + row)
        require((ty, x, y) not in seen, "duplicate input: " + row)
        seen.add((ty, x, y))
        label = f"{ty}({x},{y}):"
        call = f"row_{ty.lower()}({operand(x)}, {operand(y)})"
        calls.append(f'  c.print_line("{label}#{{{call}}}")')
        expected.append(label + values)
    calls.append("}")
    code = "\n\n".join(functions) + "\n\n" + "\n".join(calls)
    rust_folds(vectors)
    return code, "\n".join(expected) + "\n"


def pipeline():
    """Exercise actual arithmetic, operand order and partial folding in one expression."""
    rows = oracle("PipelineOracle")
    require(len(rows) == 250, "incomplete pipeline oracle")
    seen, expected = set(), []
    functions, calls = [], []
    for ty, bits in [("Int", 32), ("Int64", 64)]:
        name = "tap_" + ty.lower()
        functions.append(f"fn {name}(label: String, x: {ty}) -> {ty} uses {{ Console }} {{\n"
                         "  c <- Console\n  c.print_line(label)\n  x\n}")
        for k in range(5):
            block = f"ops_{ty.lower()}_{k}"
            calls.append(f"  {block}({2**(bits-1)-1}, 7)")
            body = [f"fn {block}(x: {ty}, y: {ty}) -> () uses {{ Console }} {{", "  c <- Console"]
            for line in rows[len(seen):len(seen)+25]:
                observed, ops, answer = line.split("\t")
                require(observed == ty and len(ops) == 3 and all(ch in "+-*/%" for ch in ops),
                        "unexpected operator triple")
                require((ty, ops) not in seen, "duplicate pipeline case")
                seen.add((ty, ops))
                a, b, c = ops
                expr = f'{name}("x", x) {a} {name}("y", y) {b} 3 {c} 2'
                body.append(f'  c.print_line("{ty} {ops}=#{{{expr}}}")')
                expected.extend(["x", "y", f"{ty} {ops}={answer}"])
            functions.append("\n".join(body + ["}"]))
    functions.append("fn pipeline() -> () uses { Console } {\n" + "\n".join(calls) + "\n}")
    return "\n\n".join(functions), "\n".join(expected) + "\n"


def virtual_search():
    # Keep the actual three function bodies. Project a to (length, cut,
    # end of equality), replacing only element access, size and the types.
    source = (EMELA / "crates/emela-core/lib/std/array.emel").read_text()
    signature = r"\[A: Ord\]\(a: Array\[A\], value: A"
    fn = only(r"^fn bisect" + signature + r", low: Int, high: Int\) -> Int (\{.*?^\})", source, "bisect")[1]
    lower = only(r"^pub fn lower_bound" + signature + r"\) -> Int (\{.*?^\})", source, "lower_bound")[1]
    match = only(r"^pub fn binary_search" + signature + r"\) -> Option\[Int\] (\{.*?^\})", source, "binary_search")[1]
    require(fn.count("get(a, mid)") == 1 and fn.count("(low + high) / 2") == 1, "review bisection")
    require(lower.count("size(a)") == 1 and lower.count("bisect(") == 1, "review lower_bound")
    require(match.count("get(a, i)") == 1 and match.count("lower_bound(") == 1, "review binary_search")
    typ = "(Int, Int, Int)"
    args = f"(a: {typ}, value: Int"
    bodies = ["""fn virtual_get(a: (Int, Int, Int), i: Int) -> Option[Int] {
  (n, cut, stop) = a
  if i < 0 || i >= n { None }
  else if cut <= stop {
    if i < cut { Some(0) } else if i < stop { Some(1) } else { Some(2) }
  } else {
    if i < stop { Some(2) } else if i < cut { Some(0) } else { Some(1) }
  }
}

fn virtual_size(a: (Int, Int, Int)) -> Int {
  (n, _, _) = a
  n
}

fn observe_search(a: (Int, Int, Int)) -> String {
  "#{lower_bisect(a, 1)},#{lower_fixed(a, 1)},#{find_bisect(a, 1)},#{find_fixed(a, 1)}"
}"""]
    for name, body in [("bisect", fn), ("fixed", fn.replace("(low + high) / 2", "low + (high - low) / 2"))]:
        bodies.append(f"fn {name}{args}, low: Int, high: Int) -> Int " +
                      body.replace("get(a, mid)", "virtual_get(a, mid)").replace("bisect(", name + "("))
        bodies.append(f"fn lower_{name}{args}) -> Int " +
                      lower.replace("size(a)", "virtual_size(a)").replace("bisect(", name + "("))
        bodies.append(f"fn find_{name}{args}) -> Option[Int] " +
                      match.replace("get(a, i)", "virtual_get(a, i)").replace("lower_bound(", "lower_" + name + "("))
    return "\n\n".join(bodies)


def search_cases():
    rows = oracle("SearchOracle")
    code, seen, caps = [], set(), {}
    for row in rows:
        n, cut, stop, old, fixed, found, candidate = row.split(",")
        n, cut, stop, old, fixed = map(int, [n, cut, stop, old, fixed])
        require(0 <= cut <= n <= 2147483647 and 0 <= stop <= n, "invalid virtual array")
        if cut == stop == n:
            caps[n] = old
        seen.add((n, cut, stop))
        if cut <= stop:
            hit = f"Some({cut})" if cut < stop else "None"
            require(fixed == cut and candidate == hit, "candidate search: " + row)
        code.append(f'c.print_line("{n},{cut},{stop},#{{observe_search(({n}, {cut}, {stop}))}}")')
    require(len(rows) == len(seen) == 183 and len(caps) == 14, "incomplete virtual searches")
    require(caps[2**30+1] == 2**30 and caps[2**30+2] == 2**30-1 and caps[1500000000] == 750000001,
            "unexpected bounds in search oracle")
    for row in rows:
        n, cut, stop, old, _, found, candidate = row.split(",")
        n, cut, stop = map(int, [n, cut, stop])
        if cut <= stop:
            require(int(old) == min(cut, caps[n]) and found == (candidate if cut <= caps[n] else "None"),
                    "current search: " + row)
    print(f"virtual arrays: {len(caps)} lengths, {len(seen)} cases ({sum(c > e for _,c,e in seen)} unsorted)",
          flush=True)
    return "\n        ".join(code), "\n".join(rows) + "\n"


def cases(matrix, search, expressions):
    yield "pipeline", 0, expressions, ""
    yield "matrix", 0, matrix, ""
    yield "virtual-search", 0, search, ""
    yield "virtual-match", 0, "None,Some(1499999999)\n", ""
    yield "rules", 23, (TESTS / "rules.expected").read_text(), ""
    for name, n in [("zero", 0), ("one", 1), ("defect-number", 101), ("largest", 255)]:
        yield name, n, "", ""
    yield "tail-ok", 23, "", ""
    yield "tail-failure", 1, "", "error: Retry\n"
    yield "fail", 1, "", "error: Retry\n"
    for name, msg in [
            ("panic", "probe"), ("div-zero", "division by zero"), ("rem-zero", "division by zero"),
            ("bad-low", "exit code -1 is out of range 0 to 255"),
            ("bad-high", "exit code 256 is out of range 0 to 255"),
            ("array-negative", "Array.set was given position -1 in an array of size 1"),
            ("array-high", "Array.set was given position 1 in an array of size 1"),
            ("empty-queue", "queue needs a capacity of at least 1, but got 0")]:
        yield name, 101, "", f"defect: {msg}\n"


def check_output(cmd, expected):
    name, status, out, err = expected
    p = run([*cmd, name], timeout=25)
    if (p.returncode, p.stdout, p.stderr) != (status, out, err):
        def lines(n, o, e):
            return [f"status={n}", "stdout:"] + o.splitlines(keepends=True) + [
                "stderr:"] + e.splitlines(keepends=True)
        delta = difflib.unified_diff(lines(status, out, err), lines(p.returncode, p.stdout, p.stderr),
                                    fromfile="expected", tofile="actual", lineterm="")
        raise ValueError(f"{cmd} {name}\n" + "\n".join(delta)[:3000])


def diagnostics(root):
    data = [
        ("E4108", "import Std.Process.{Process}\nfn main() { with Process { () } }"),
        ("E1106", "fn main() { dbg(1 < 2 < 3) }"),
        ("E3004", "fn main() { x: Int = 2147483648\n  dbg(x) }"),
        ("E3004", "fn main() { x: Int = -2147483648\n  dbg(x) }"),
        ("E3004", "fn main() { x: UInt8 = 256\n  dbg(x) }"),
        ("W3001", "fn main() -> Int { 42 }"),
        ("W1001", "fn main() { null = 1\n  dbg(null) }"),
    ]
    for code, program in data:
        (root / "src/main.emel").write_text(program + "\n")
        p = run([COMPILER, "check", root])
        require(code in p.stderr and (p.returncode == 0) == code.startswith("W"),
                f"{code} expected for {program!r}: exit {p.returncode}, {p.stderr}")
    print(f"frontend: {len(data)} diagnostic fixtures passed", flush=True)


def formatter():
    with tempfile.TemporaryDirectory(prefix="emela-format-") as tmp:
        path = Path(tmp) / "probe.emel"
        raw = "# keep comment\nfn main(){dbg(5)}\n"
        good = "# keep comment\nfn main() { dbg(5) }\n"
        path.write_text(raw)
        dirty = run([COMPILER, "fmt", "--check", path])
        require(dirty.returncode == 1 and path.name in dirty.stdout and path.read_text() == raw,
                "format check must identify a change without writing")
        for _ in range(2):
            ok([COMPILER, "fmt", path])
            require(path.read_text() == good, "formatter lost comment or changed twice")
            ok([COMPILER, "fmt", "--check", path])
        malformed = "fn main( {\n"
        path.write_text(malformed)
        bad = run([COMPILER, "fmt", path])
        require(bad.returncode != 0 and "E1101" in bad.stderr and path.read_text() == malformed,
                "formatter overwrote an invalid file")
    print("fmt: check-only, comment retention, idempotence and failed parse passed", flush=True)


def commands(root):
    out = root / "target/emela"
    return [("js", ["node", out / "js/main.mjs"]),
            ("wasm", ["wasmtime", "run", "-S", "p3=y", out / "wasm/main.wasm"]),
            ("native", [out / "native/main"])]


def checked_arithmetic():
    rows = oracle("CheckedOracle")
    require(len(rows) == 256**2 + 2*11**2 + 2*7**2, "incomplete checked inputs")
    helpers, calls, expected, seen = [], [], [], set()
    for ty in TYPES:
        if ty != "UInt8":
            helpers.append(f'fn measure_{ty.lower()}(a: {ty}, b: {ty}) -> String {{\n'
                           f'  "#{{{ty}.checked_add(a, b)}},#{{{ty}.checked_sub(a, b)}}"\n}}')
    for i, row in enumerate(rows):
        ty, x, y, result = row.split("\t")
        require(ty in TYPES and (ty, x, y) not in seen, "invalid checked input")
        seen.add((ty, x, y))
        if i >= 340:
            require(ty == "UInt8" and (int(x), int(y)) == divmod(i-340, 256), "wrong byte order")
        else:
            require(ty != "UInt8", "unexpected byte input")
            calls.append(f"c.print_line(measure_{ty.lower()}({operand(x)}, {operand(y)}))")
        expected.append(result)
    calls.append("bytes(0)")
    intervals = oracle("CheckedOracle", "midpoints")
    require(len(intervals) == 18 and len(set(intervals)) == 18, "incomplete checked intervals")
    for row in intervals:
        lo, hi, answer = row.split("\t")
        calls.append(f"c.print_line(midpoint({lo}, {hi}))")
        expected.append(answer)
        rows.append(row)
    src = (TESTS / "checked.emel").read_text().replace("# CHECKED_FUNCTIONS", "\n\n".join(helpers))
    with tempfile.TemporaryDirectory(prefix="emela-checked-") as tmp:
        root = Path(tmp)
        (root / "src").mkdir()
        (root / "Pome.toml").touch()
        (root / "src/main.emel").write_text(src.replace("# CHECKED_CALLS", "\n    ".join(calls)))
        for name, cmd in commands(root):
            ok([COMPILER, "build", "--target", name, root], timeout=300)
            proc = run(cmd, timeout=180)
            require(proc.returncode == 0 and not proc.stderr, f"{name} checked: {proc.returncode}, {proc.stderr[:600]}")
            actual = proc.stdout.splitlines()
            require(len(actual) == len(expected), f"{name} checked: got {len(actual)} lines")
            for i, (got, wanted) in enumerate(zip(actual, expected)):
                require(got == wanted, f"{name} checked: {rows[i]}, got {got!r}")
            print(f"{name}: checked_add/sub, {len(seen)} input pairs and {len(intervals)} midpoints", flush=True)


def index_check():
    rows = oracle("IndexOracle")
    require(len(rows) == 32, "incomplete index oracle")
    arms, expected, seen = [], [], set()
    for i, row in enumerate(rows):
        fault, ops, denom, result = row.split()
        require(fault in "012349" and len(fault) == 1 and len(ops) == 2 and all(c in "+-*/%" for c in ops)
                and denom in ("0b1_0", "0b0") and (fault, ops, denom) not in seen, "bad index example")
        seen.add((fault, ops, denom))
        name = f"lookup{i}"
        expr = f"indexed_value({fault}, 1, 3) {ops[0]} {denom} {ops[1]} indexed_value({fault}, 2, 2)"
        arms.append(f'["{name}"] -> {{\n'
                    f'        x = Array.get(indexed_array({fault}), {expr} + 0x0_0 + 0_0) match {{\n'
                    f'          Some(v) -> indexed_value({fault}, 3, v)\n'
                    f'          None -> indexed_value({fault}, 4, -1)\n'
                    '        }\n        c.print_line("#{x}")\n      }')
        *events, value = result.split(",")
        if value == "zero" or value.startswith("panic"):
            msg = "division by zero" if value == "zero" else value
            expected.append((name, 101, "\n".join(events) + "\n", f"defect: {msg}\n"))
        else:
            int(value)
            expected.append((name, 0, "\n".join([*events, value]) + "\n", ""))
    with tempfile.TemporaryDirectory(prefix="emela-index-") as tmp:
        root = Path(tmp)
        (root / "src").mkdir()
        (root / "Pome.toml").touch()
        src = (TESTS / "index.emel").read_text().replace("# INDEX_CASES", "\n      ".join(arms))
        (root / "src/main.emel").write_text(src)
        for name, cmd in commands(root):
            ok([COMPILER, "build", "--target", name, root], timeout=300)
            for test in expected:
                check_output(cmd, test)
            print(f"{name}: {len(rows)} Array.get matches with ordered effects, faults and mixed radices", flush=True)


def structural(compiler=COMPILER, *, allow_prior=False):
    rows = [line.split("\t") for line in oracle("StructuralOracle")]
    require(all(len(row) == 3 for row in rows), "structural oracle row")
    labels, expected, prior = map(list, zip(*rows))
    require(len(set(labels)) == len(rows) == 48 and expected != prior, "structural cases")
    differences = {}
    with tempfile.TemporaryDirectory(prefix="emela-structural-") as tmp:
        root = Path(tmp)
        (root / "src").mkdir()
        (root / "Pome.toml").touch()
        shutil.copyfile(TESTS / "structural.emel", root / "src/main.emel")
        for name, cmd in commands(root):
            ok([compiler, "build", "--target", name, root], timeout=300)
            result = run(cmd)
            actual = result.stdout.splitlines()
            require(result.returncode == 0 and not result.stderr, f"{name}: {result.stderr[:500]}")
            require(actual == expected or (allow_prior and name == "js" and actual == prior),
                    f"{name}: unexpected structural self-comparison: {actual[:8]}")
            differences[name] = [k for k, a, b in zip(labels, actual, expected) if a != b]
    return {"cases_per_target": len(rows), "different_from_spec_model": differences}


def shared():
    rows = oracle("SharedOracle")
    inputs = [row.rsplit(" ", 2)[0] for row in rows]
    require(len(set(inputs)) == len(rows) == 14 * 5 * 3 * 2, "incomplete shared graphs")
    runtime = EMELA / "crates/emela-codegen-js/src/runtime.mjs"
    actual = ok(["node", TESTS / "shared.mjs", runtime], stdin="\n".join(inputs)).splitlines()
    require(len(actual) == 2 * len(rows), "incomplete shared comparisons")
    for i, got in enumerate(actual):
        require(got == rows[i // 2], f"shared object {i}: {got}, expected {rows[i // 2]}")
    print(f"js: {len(actual)} shared array/object results and expansion counts match Lean", flush=True)


def escape_tail():
    from sources import build_env
    for package, options, test in [
        ("emela-core", ["--lib"], "loopify_through_escape_arms"),
        ("emela-resolve", ["--test", "resolve"], "loop_calls_in_escape_arms"),
    ]:
        log = ok(["cargo", "test", "--locked", "-p", package, *options, "--", test],
                 cwd=EMELA, env=build_env(), timeout=600)
        require(any(line.endswith(test + " ... ok") for line in log.splitlines()),
                f"missing successful {package} test {test}: {log[:1000]}")
    with tempfile.TemporaryDirectory(prefix="emela-escape-") as tmp:
        root = Path(tmp)
        (root / "src").mkdir()
        (root / "Pome.toml").touch()
        shutil.copyfile(TESTS / "escape_tail.emel", root / "src/main.emel")
        for name, cmd in commands(root):
            ok([COMPILER, "build", "--target", name, root], timeout=300)
            actual = run(cmd)
            require(actual.returncode == 0 and not actual.stderr and
                    actual.stdout.splitlines() == ["3", "5", "6", "120001", "120000"],
                    f"{name}: escape tail calls differ: {actual}")
            print(f"{name}: guarded and nested escape arms, counts up to 120000", flush=True)


def ordered():
    expected = oracle("OrderedOracle")
    require(sum(line.startswith("result ") for line in expected) == 4 * 2 * 5 * 5, "ordered case count")
    with tempfile.TemporaryDirectory(prefix="emela-ordered-") as tmp:
        root = Path(tmp)
        (root / "src").mkdir()
        (root / "Pome.toml").touch()
        shutil.copyfile(TESTS / "ordered.emel", root / "src/main.emel")
        for name, cmd in commands(root):
            ok([COMPILER, "build", "--target", name, root], timeout=300)
            actual = run(cmd)
            require(actual.returncode == 0 and not actual.stderr and actual.stdout.splitlines() == expected,
                    f"{name}: ordered predicate observation differs: {actual.stderr[:500]}")
            print(f"{name}: 200 Map and Set short-circuit traces match Lean", flush=True)


def library():
    with tempfile.TemporaryDirectory(prefix="emela-library-") as tmp:
        root = Path(tmp)
        (root / "src").mkdir()
        (root / "Pome.toml").write_text("[experimental]\noption-error-operators = true\n")
        shutil.copyfile(TESTS / "library.emel", root / "src/main.emel")
        for name, cmd in commands(root):
            ok([COMPILER, "build", "--target", name, root], timeout=300)
            actual = run(cmd)
            require(actual.returncode == 0 and actual.stdout == (TESTS / "library.expected").read_text()
                    and actual.stderr == "", f"{name} library mismatch: {actual}")
            print(f"{name}: release, guarded escape, Bool, Result and Semaphore passed", flush=True)


def verify():
    upstream_tests()
    range_check()
    counter_check()
    match_check()
    numeral_check()
    layout_check()
    checked_arithmetic()
    index_check()
    byte_and_features()
    formatter()
    print("Structural self-comparison:", structural(), flush=True)
    shared()
    escape_tail()
    ordered()
    library()
    with tempfile.TemporaryDirectory(prefix="emela-pair-") as tmp:
        root = Path(tmp)
        (root / "src").mkdir()
        (root / "Pome.toml").touch()
        diagnostics(root)
        public_apis()
        parser_check()
        code, arithmetic_output = arithmetic()
        pipeline_code, expressions = pipeline()
        checks, search = search_cases()
        source = (TESTS / "main.emel").read_text()
        source = source.replace("# ARITHMETIC", "\n\n".join([code, pipeline_code, virtual_search()]))
        source = source.replace("# SEARCH_CASES", checks)
        (root / "src/main.emel").write_text(source)
        for name, cmd in commands(root):
            ok([COMPILER, "build", "--target", name, root], timeout=300)
            runs = list(cases(arithmetic_output, search, expressions))
            for case in runs:
                check_output(cmd, case)
            print(f"{name}: {len(runs)} cases passed, including 309 arithmetic rows and 250 operator triples", flush=True)


if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--structural", type=Path, help="observe self-comparison on another compiler")
    args = parser.parse_args()
    if args.structural:
        print(json.dumps(structural(args.structural.resolve(), allow_prior=True)))
    else:
        verify()
