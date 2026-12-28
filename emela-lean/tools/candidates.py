"""Apply proposed changes only inside a completely separate temporary source tree."""
from contextlib import contextmanager
from pathlib import Path
import re
import shutil
import tempfile

from extract import ROOT, EMELA, require
from sources import build_env
from targets import ok, run, TESTS, COMPILER

PATCHES = {
    "integer-rollback": "crates/emela-types/src/infer.rs",
    "array-midpoint": "crates/emela-core/lib/std/array.emel",
}


@contextmanager
def compiler():
    with tempfile.TemporaryDirectory(prefix="emela-candidate-") as tmp:
        root = Path(tmp) / "candidate"
        def ignore(path, names):
            return {".git", "target"} if Path(path) == EMELA else set()
        shutil.copytree(EMELA, root, ignore=ignore, symlinks=True)
        for name, path in PATCHES.items():
            patch = ROOT / "candidates" / (name + ".diff")
            paths = ok(["git", "apply", "--numstat", "--no-index", patch], cwd=root)
            require(re.fullmatch(r"\d+\t\d+\t" + re.escape(path) + r"\n", paths), f"unexpected diff {name}")
            ok(["git", "apply", "--no-index", patch], cwd=root)
        import inference
        require(inference.state_changes((root / inference.INFER).read_text()) == "marks",
                "candidate does not retain exactly the original marks")
        source = (EMELA / PATCHES["array-midpoint"]).read_text()
        require(source.count("(low + high) / 2") == 1 and
                (root / PATCHES["array-midpoint"]).read_text() ==
                source.replace("(low + high) / 2", "low + (high - low) / 2"),
                "candidate differs from the proved midpoint")
        env = dict(build_env(), CARGO_TARGET_DIR=str(root / "target"))
        ok(["cargo", "build", "--locked", "-p", "emela-cli", "-p", "emela-types"],
           cwd=root, env=env, timeout=1800)
        yield root / "target/debug/emela", env, root


def suite(root, env):
    log = ok(["cargo", "test", "--locked", "-p", "emela-types", "--lib", "--test", "tests"],
             cwd=root, timeout=1200, env=env)
    counts = [int(n) for n in re.findall(r"test result: ok\. (\d+) passed", log)]
    require(len(counts) == 2 and sum(counts) > 0, f"missing type checks: {counts}")
    print(f"emela-types: {sum(counts)} tests passed", flush=True)


def diagnostic(exe, fixed):
    case = (TESTS / "rollback.emel").read_text()
    first, second = "([1], True)", '(xs, "a")'
    reversed_case = case.replace(first, "TEMP").replace(second, first).replace("TEMP", second)
    with tempfile.TemporaryDirectory(prefix="emela-rollback-") as tmp:
        root = Path(tmp)
        (root / "src").mkdir()
        (root / "Pome.toml").touch()
        inputs = [case, reversed_case, case.replace('(xs, "a")', "(xs, True)"),
                  case.replace("([1], True)", "([True], True)").replace('(xs, "a")', "(xs, True)")]
        lines = [[5] if fixed else [5, 6], [5], [6], []]
        for src, expected in zip(inputs, lines):
            (root / "src/main.emel").write_text(src)
            result = run([exe, "check", root])
            actual = [int(n) for n in re.findall(r"src/main.emel:(\d+):", result.stderr)]
            errors = re.findall(r"error\[(E\d+)\]", result.stderr)
            require(result.returncode == int(bool(expected)) and actual == expected and
                    errors == ["E3001"] * len(expected), f"type rollback {fixed}: {src}\n{result.stderr}")
        print("CLI E3001 by line:", lines, flush=True)


def cases():
    from itertools import product
    from targets import oracle
    records = [line.split() for line in oracle("UnionOracle")]
    labels = {(str(mask), "".join(steps)) for mask in range(8) for n in (1, 2, 3)
              for steps in product("012345678", repeat=n)}
    require(len(records) == len(labels) and {(r[0], r[1]) for r in records} == labels, "missing unification cases")
    changes = sum(r[3] != r[4] for r in records)
    require(changes > 0, "counterexample missing from unification cases")
    print(f"Lean: {changes} of {len(records)} rollback outcomes differ; no commit differences.")
    return records


def compare(tree, rows, fixed):
    from targets import driver
    keys = [mask + " " + ops for mask, ops, *_ in rows]
    with tempfile.TemporaryDirectory(prefix="emela-union-") as tmp:
        actual = driver("unions", tmp, ["emela_types"], "\n".join(keys) + "\n", tree=tree).splitlines()
    require(len(actual) == len(rows), "incomplete unification observations")
    for got, (mask, ops, commit, restored, candidate) in zip(actual, rows):
        expected = f"{mask} {ops} {commit} {candidate if fixed else restored}"
        require(got == expected, f"unification: {got!r}, expected {expected!r}")
    print(f"InferCtx: {len(rows)} sequences on {'candidate' if fixed else 'main'} agree with Lean", flush=True)


def arrays(exe):
    from targets import commands
    with tempfile.TemporaryDirectory(prefix="emela-array-") as tmp:
        root = Path(tmp)
        (root / "src").mkdir()
        (root / "Pome.toml").touch()
        shutil.copyfile(TESTS / "array-candidate.emel", root / "src/main.emel")
        expected = "0,None\n0,None\n0,Some(0)\n2,Some(2)\n3,None\n3,Some(3)\n4,None\n"
        for name, cmd in commands(root):
            ok([exe, "build", "--target", name, root], timeout=300)
            result = run(cmd)
            require(result.returncode == 0 and result.stdout == expected and not result.stderr,
                    f"{name}: wrong answer from Array: {result}")
        print("Std.Array: seven materialized cases per backend passed.", flush=True)


def verify():
    rows = cases()
    diagnostic(COMPILER, False)
    compare(EMELA, rows, False)
    arrays(COMPILER)
    suite(EMELA, build_env())
    print("Building both proposed changes in a disposable checkout...", flush=True)
    with compiler() as (exe, env, root):
        diagnostic(exe, True)
        compare(root, rows, True)
        arrays(exe)
        suite(root, env)
