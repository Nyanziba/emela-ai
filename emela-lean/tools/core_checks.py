"""Check the Core query against Lean and run the relevant upstream optimizer tests."""
import tempfile

from extract import EMELA, require
from sources import build_env
from targets import driver, ok, oracle


def optimizer():
    log = ok(["cargo", "test", "--locked", "-p", "emela-core", "--test", "tests", "--",
              "reduce::unmade::", "fusion::"], cwd=EMELA, timeout=1200, env=build_env())
    require("test result: ok. 73 passed; 0 failed; 0 ignored;" in log, "review optimizer test counts")
    for group, count, witness in [
        ("reduce::unmade", 12, "the_code_for_a_release_goes_from_a_program_without_one"),
        ("fusion", 61, "registry::the_budget_stops_the_sweep_and_counts_deopts"),
    ]:
        names = {line[5:-7] for line in log.splitlines()
                 if line.startswith("test " + group + "::") and line.endswith(" ... ok")}
        require(len(names) == count and group + "::" + witness in names,
                "review upstream tests for " + group)
        print(f"Core: {count} upstream {group} tests passed", flush=True)


def verify():
    expected = oracle("SuspensionOracle")
    size = 8 ** 3 * 16
    require(len(expected) == len({row.rsplit(" ", 1)[0] for row in expected}) == size,
            "incomplete suspension masks")
    with tempfile.TemporaryDirectory(prefix="emela-hold-") as tmp:
        actual = driver("suspension", tmp, ["emela_core"]).splitlines()
    require(len(actual) == size, "missing Core suspension decisions")
    for got, wanted in zip(actual, expected):
        require(got == wanted, f"release suspension: {got}, expected {wanted}")
    print(f"Core: {size} release suspension masks match Lean", flush=True)
    optimizer()
