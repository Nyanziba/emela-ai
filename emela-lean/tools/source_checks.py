"""Compare raw source tokens and compile the exact same expression strings."""
from itertools import product
from pathlib import Path
import tempfile

from extract import require
from targets import TESTS, COMPILER, commands, driver, oracle, run, ok


def encode(text):
    require("\\" not in text, "backslash outside this corpus")
    return text.replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n")


def expressions():
    trivia = ["", " ", "\t", "\n ", " # 添字🌿\r\n ", "\r\n\t", "\n# line\n\n "]
    for i, (a, b, c) in enumerate(product("+-*/%", repeat=3)):
        words = ["x", a, "0b1_0", b, "y", c, "0x0_1", "+", "0_0"]
        yield "".join(trivia[(i+j) % len(trivia)] + w for j, w in enumerate(words))


def compare(inputs):
    # No adjacent digit candidates in the short corpus. Runs of x/y are lower names.
    alphabet = " \t\r\n#xy+あ🌿　"
    sample = ["".join(s) for n in range(5) for s in product(alphabet, repeat=n)]
    lines = ["0" + encode(s) for s in sample] + ["1" + encode(s) for s in inputs]
    require(len(set(lines)) == len(lines), "duplicate input")
    data = "\n".join(lines) + "\n"
    wanted = oracle("SourceOracle", stdin=data)
    with tempfile.TemporaryDirectory(prefix="emela-text-") as tmp:
        got = driver("source", tmp, ["emela_syntax"], data).splitlines()
    require(len(lines) == len(wanted) == len(got), "missing token observations")
    for s, observed, row in zip(lines, got, wanted):
        require(observed == row.split("\t")[0], f"lexer {s!r}: got {observed}, expected {row}")
    print(f"emela-syntax: {len(lines)} raw fragments, byte lengths and token kinds or rejection", flush=True)
    return [line.split("\t")[1] for line in wanted[len(sample):]]


def verify():
    inputs = list(expressions())
    answers = compare(inputs)
    require(len(inputs) == len(answers) == 5**3, "missing text cases")
    functions, calls = [], []
    for i, expr in enumerate(inputs):
        name = f"read_{i}"
        functions.append(f"fn {name}(a: Array[Int], x: Int, y: Int) -> Int {{\n"
                         f"  Array.get(a, {expr}) match {{\n"
                         "    Some(v) -> v\n    None -> -1\n  }\n}")
        results = [f"#{{{name}(items, {x}, {y})}}" for x, y in [(3, 2), (-1, 1), (2147483647, 3)]]
        calls.append('c.print_line("' + ",".join(results) + '")')
    template = (TESTS / "source.emel").read_text()
    src = template.replace("# READERS", "\n\n".join(functions)).replace("# PROBES", "\n    ".join(calls))
    with tempfile.TemporaryDirectory(prefix="emela-source-") as tmp:
        root = Path(tmp)
        (root / "src").mkdir()
        (root / "Pome.toml").touch()
        (root / "src/main.emel").write_bytes(src.encode())
        for name, cmd in commands(root):
            ok([COMPILER, "build", "--target", name, root], timeout=320)
            result = run(cmd, timeout=90)
            output = result.stdout.splitlines()
            require(result.returncode == 0 and not result.stderr and len(output) == len(answers),
                    f"{name} raw expressions: exit {result.returncode}, {len(output)} rows, {result.stderr[:800]}")
            for expr, got, want in zip(inputs, output, answers):
                require(got == want, f"{name} {expr!r}: got {got}, expected {want}")
            print(f"{name}: {len(output)} exact input strings, 3 variable assignments each", flush=True)
