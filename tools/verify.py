"""Test consumer examples, replay Lean proofs and compare independent executions."""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import catalog
import evidence
from catalog import ROOT, TARGET, output

CONSUMER = ROOT / "examples"
ALLOWED_TEST_HELPERS = {"data": ("Data.Contract.",)}
ALLOWED_SPILLOVER = {
    ("data", "count_by"): {"counts"},
    ("data", "unique_by"): {"unique"},
    ("data", "JsonLines.encode"): {"JsonLines.to_string"},
    ("grid", "size"): {"offset", "position", "row_range", "transpose_index"},
    ("grid", "offset"): {"get"},
    ("grid", "position"): {"transpose_index"},
}


def log(text):
    print(text, flush=True)


def cases(text, label):
    parsed = {}
    for line in text.splitlines():
        fields = line.split("\t")
        if len(fields) != 2 or not all(fields) or fields[0] in parsed:
            raise ValueError(f"{label}: missing, duplicate or malformed case {line[:100]}")
        parsed[fields[0]] = fields[1]
    if not parsed:
        raise ValueError(f"{label}: empty reference data")
    return parsed


def compare(reference, actual, label):
    if reference.keys() != actual.keys():
        missing = next(iter(reference.keys() - actual.keys()), "—")
        extra = next(iter(actual.keys() - reference.keys()), "—")
        raise ValueError(f"{label}: missing {missing}, extra {extra}")
    for key, answer in reference.items():
        if actual[key] != answer:
            raise ValueError(f"{label} · {key}\nLean {answer}\nEmela {actual[key]}")


def test(emela, root, target):
    result = output([emela, "test", "--reporter", "agent", "--target", target], root)
    match = re.search(r"test result: ok\. (\d+) passed; 0 failed; 0 filtered out", result)
    if not match:
        raise ValueError(f"Unexpected test result for {root}: {result[:600]}")
    return int(match[1])


def declarations(project, model):
    """Resolve actual theorem locations in the loaded Lean environment."""
    content = (ROOT / "tools/Audit.lean.in").read_text(encoding="utf-8").replace("__MODEL__", model)
    with TemporaryDirectory(dir=TARGET) as tmp:
        audit = Path(tmp) / "Audit.lean"
        audit.write_text(content, encoding="utf-8")
        text = output(
            ["lake", "env", "lean", "-DwarningAsError=true", str(audit)], project.verification
        )
    result = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) != 4 or parts[0] != "theorem":
            raise ValueError(f"Unexpected audit message: {line[:160]}")
        _, name, module, number = parts
        if not name.startswith(model + ".") or name in result or not number.isdigit():
            raise ValueError(f"Unexpected theorem: {line[:160]}")
        source = Path("verification", *module.split(".")).with_suffix(".lean")
        if not (project.root / source).is_file():
            raise ValueError(f"Unknown Lean source {source}")
        result[name] = f"{source}:{number}"
    if not result:
        raise ValueError("No public Lean theorems found")
    return result


def proofs(project, cards, fresh):
    cfg = evidence.contract(project)
    p = project.verification
    if not evidence.bound(project):
        raise ValueError(
            f"{project.module}: source changed. Review the model before ./api bind --pome {project.root}"
        )
    if project.root in catalog.DEFAULT or cfg.get("bridge") is True:
        output([sys.executable, "-B", "verification/bridge.py"], project.root)
    model = cfg["module"]
    log(f"{project.module} · Lean build, kernel replay and axiom audit")
    output(["lake", "build", model], p, timeout=360)
    output(["lake", "env", "leanchecker", *(["--fresh"] if fresh else []), model], p, timeout=900)
    refs = declarations(project, model)
    covered = {}
    for name, card in cards.items():
        if not name.startswith(project.module + ".") or not card.get("proofs"):
            continue
        project.find_symbol(name)
        for short in card["proofs"]:
            if model + "." + short not in refs:
                raise ValueError(f"{name}: missing {model}.{short}")
        covered[name.removeprefix(project.module + ".")] = card["proofs"]
    if project.root == CONSUMER:
        if set(refs) != {model + "." + s for s in cfg["theorems"]}:
            raise ValueError("The read_row theorem inventory changed")
        covered["read_row"] = cfg["theorems"]
    if covered.keys() != cfg["cases"].keys():
        raise ValueError(
            f"Proof cards and case sets differ: {covered.keys() ^ cfg['cases'].keys()}"
        )
    values = cases(
        output(["lake", "env", "lean", "-DwarningAsError=true", "--run", "Cases.lean"], p), model
    )
    totals = Counter(key.split()[0] for key in values)
    if cfg["cases"] != totals:
        raise ValueError(f"{model}: expected {cfg['cases']}, got {totals}")
    log(f"{model} · {len(refs)} theorems, {len(covered)} APIs, {len(values)} cases")
    return refs, values, totals


# Every change is made in a separate copy and must compile before the comparison.
FAULTS = {
    "data": [
        (
            "chunks",
            "_  -> chunks_rev(List.drop",
            "_ where List.length(xs) < size -> List.reverse(acc)\n    _  -> chunks_rev(List.drop",
        ),
        ("windows", "List.drop(xs, size - 1)", "List.drop(xs, size)"),
        ("chunk_ranges", "[(start, stop), ..acc]", "[(start, stop - 1), ..acc]"),
        ("split_at_cuts", "start < cut && cut < length", "start <= cut && cut < length"),
        ("split_at_cuts", "start < cut && cut < length", "start < cut && cut < length - 1"),
        ("split_at_cuts", "split_cuts_loop(List.sort(cuts),", "split_cuts_loop(cuts,"),
        ("split_at_cuts", "[] -> if start < length", "[] -> if start <= length"),
        (
            "slice_exact",
            "if valid_range(from, to, length) {",
            "if valid_range(from, to, length) && from < to {",
        ),
        ("check_ranges", "if expected < length", "if expected < length - 1"),
        ("check_ranges", "if expected < from", "if expected < from - 1"),
        ("check_ranges", "if from < expected", "if from + 1 < expected"),
        ("check_ranges", "if from == to", "if from > to"),
        (
            "check_ranges",
            "check_ranges_loop(rest, to, index + 1, length)",
            "check_ranges_loop(rest, to, index, length)",
        ),
        (
            "check_ranges",
            "if length < 0 { fail InvalidLength(length:) }\n  check_ranges_loop",
            "if length < -1 { fail InvalidLength(length:) }\n  check_ranges_loop",
        ),
        (
            "check_ranges",
            "if !valid_range(from, to, length) {",
            "if !valid_range(from, to, length + 1) {",
        ),
        (
            "check_ranges",
            "      if from == to { fail EmptyRange(index:, at: from) }\n"
            "      if expected < from { fail RangeGap(index:, from: expected, to: from) }",
            "      if expected < from { fail RangeGap(index:, from: expected, to: from) }\n"
            "      if from == to { fail EmptyRange(index:, at: from) }",
        ),
        ("zip_exact", "index: List.length(acc)", "index: List.length(acc) + 1"),
        ("counts", "count_by(xs, |x| x)", "count_by(List.drop(xs, 1), |x| x)"),
        ("count_by", "Option.or(n, 0) + 1", "Option.or(n, 0) + 2"),
        ("group_by", "Map.map_values(List.reverse)", "Map.map_values(|v| v)"),
        ("unique", "unique_by(xs, |x| x)", "unique_by(List.reverse(xs), |x| x)"),
        ("unique_by", "List.reverse(kept)", "kept"),
        (
            "JsonLines.to_string",
            "render(rows, Json.to_string)",
            "render(List.reverse(rows), Json.to_string)",
        ),
        ("JsonLines.parse", "1, [], parse_one", "0, [], parse_one"),
        ("JsonLines.decode", "1, [], decode_one", "0, [], decode_one"),
        ("JsonLines.encode", r'String.append(f(x), "\n")', "f(x)"),
    ],
    "grid": [
        ("size", "total > Int64.from_int", "total >= Int64.from_int"),
        ("offset", "col >= cols", "col > cols"),
        ("position", "index / cols, index % cols", "index % cols, index / cols"),
        ("row_range", "start + cols", "start + cols - 1"),
        ("transpose_index", "col * rows + row", "col * cols + row"),
        ("get", "actual != expected", "actual < expected"),
        (
            "get",
            "index = checked_offset(rows, cols, row, col)",
            "index = checked_offset(rows, cols, col, row)",
        ),
    ],
}


def mutations(emela, project, reference):
    if project.root not in catalog.DEFAULT:
        raise ValueError("--mutations is only available for the bundled projects")
    counterexamples = {}
    for name, old, new in FAULTS[project.root.name]:
        with TemporaryDirectory(dir=TARGET) as tmp:
            other = Path(tmp)
            shutil.copy2(project.root / "Pome.toml", other)
            shutil.copytree(project.root / "src", other / "src")
            runner = other / "verification/runner"
            shutil.copytree(
                project.verification / "runner", runner, ignore=shutil.ignore_patterns("target")
            )
            src = (
                other / "src" / ("json_lines.emel" if name.startswith("JsonLines.") else "lib.emel")
            )
            text = src.read_text(encoding="utf-8")
            if text.count(old) != 1:
                raise ValueError(f"{name}: fault site changed")
            src.write_text(text.replace(old, new), encoding="utf-8")
            got = cases(output([emela, "run", "--target", "js"], runner), name)
            if reference.keys() != got.keys():
                raise ValueError(f"{name}: fault changed the inputs")

            affected = {k.split()[0] for k in reference if got[k] != reference[k]}
            allowed = {name} | ALLOWED_SPILLOVER.get((project.root.name, name), set())
            unexpected = affected - allowed
            if unexpected:
                raise ValueError(f"{name}: fault spilled over to {sorted(unexpected)}")
            if name not in affected:
                raise ValueError(f"{name}: injected fault not detected")

            # For row/column reversal look for an in-bounds but wrong value.
            numeric = name == "get" and old.startswith("index =")
            diff = next(
                (
                    key
                    for key in reference
                    if key.startswith(name + " ")
                    and got[key] != reference[key]
                    and (not numeric or (got[key].isdigit() and reference[key].isdigit()))
                ),
                None,
            )
            if not diff:
                raise ValueError(f"{name}: injected fault not detected")
            counterexamples.setdefault(name, []).append(
                {
                    "target": "js",
                    "input": diff,
                    "expected": reference[diff],
                    "actual": got[diff],
                    "before": old,
                    "after": new,
                }
            )
            log(f"Rejected · {diff} · {reference[diff]} vs {got[diff]}")
    return counterexamples


def read_row_source(project):
    src = (project.root / "src/main.emel").read_text(encoding="utf-8")
    definitions = re.findall(r"^fn read_row\(.*?^\}$", src, re.MULTILINE | re.DOTALL)
    if len(definitions) != 1:
        raise ValueError("Expected exactly one read_row function")
    return definitions[0]


def read_row_cases(emela, project, target, definition):
    with TemporaryDirectory(dir=TARGET) as tmp:
        folder = Path(tmp)
        catalog.prepare_consumer(folder, catalog.select())
        probe = (project.verification / "Probe.emel").read_text(encoding="utf-8")
        (folder / "src/main.emel").write_text(probe + "\n" + definition + "\n", encoding="utf-8")
        output([emela, "fmt", "--check"], folder)
        return cases(output([emela, "run", "--target", target], folder), target)


def consumer_fault(emela, project, reference):
    old, new = "Grid.row_range(rows, cols, row)", "Grid.row_range(cols, rows, row)"
    definition = read_row_source(project)
    if definition.count(old) != 1:
        raise ValueError("The read_row fault site changed")
    got = read_row_cases(emela, project, "js", definition.replace(old, new))
    if reference.keys() != got.keys():
        raise ValueError("The read_row mutation changed the input set")
    for key, expected in reference.items():
        if expected.startswith("[") and got[key].startswith("[") and got[key] != expected:
            log(f"Rejected · {key} · {expected} vs {got[key]}")
            return {
                "read_row": [
                    {
                        "target": "js",
                        "input": key,
                        "expected": expected,
                        "actual": got[key],
                        "before": old,
                        "after": new,
                    }
                ]
            }
    raise ValueError("read_row: did not detect swapped dimensions")


def demo(emela, project, target, tests):
    required = set(evidence.contract(project)["tests"])
    src = (project.root / "src/main.emel").read_text(encoding="utf-8")
    declared = set(re.findall(r"^@test\s+fn (\w+)\(", src, re.MULTILINE))
    if not required or required - declared or tests < len(declared):
        raise ValueError(f"Missing integration tests: {sorted(required - declared)}. Ran {tests}.")
    if output([emela, "run", "--target", target], project.root).splitlines() != [
        "[2,1,2]",
        "[[2,1],[2]]",
        "[[2,1],[1,2]]",
    ]:
        raise ValueError(f"Unexpected demo output for {target}")


def verify(args):
    emela = catalog.compiler()
    projects = catalog.select(args.pome)
    if not args.pome:
        projects.append(catalog.Pome.open(CONSUMER))
    libraries = [p for p in projects if p.root != CONSUMER]
    targets = (args.target,) if args.target else (("js",) if args.quick else evidence.BACKENDS)
    if not args.quick:
        for project in projects:
            folder = project.verification
            if (folder / "contract.json").is_file() and not (
                folder / "lake-manifest.json"
            ).exists():
                # Lake creates its lock on the first build. Bind that exact resolution.
                model = evidence.contract(project)["module"]
                output(["lake", "build", model], folder, timeout=360)
    fingerprints = {p: evidence.snapshot(p) for p in projects}
    version, rows, cards = catalog.catalog(emela, libraries, refresh=True)
    log(f"{version} · {len(rows)} declarations, {len(cards)} cards")
    if not args.pome:
        log(
            output(
                [
                    sys.executable,
                    "-B",
                    "-m",
                    "unittest",
                    "discover",
                    "-s",
                    "tests",
                    "-p",
                    "test_*.py",
                ],
                timeout=1200,
            ).strip()
            or "Tool tests passed"
        )
    with TemporaryDirectory(dir=TARGET) as tmp:
        samples = Path(tmp)
        examples = catalog.write_examples(rows, cards, samples, libraries)
        output([emela, "check"], samples)
        for target in targets:
            if examples and test(emela, samples, target) != examples:
                raise ValueError(f"{target}: expected {examples} isolated examples")
            log(f"Examples · {target} · {examples} passed")
    pending = []
    for project in projects:
        modeled = (project.verification / "contract.json").exists()
        backed = {
            name
            for name, c in cards.items()
            if name.startswith(project.module + ".") and c.get("proofs")
        }
        if backed and not modeled:
            raise ValueError("Proof links need verification/contract.json")
        if project.root in catalog.DEFAULT:
            allowed = ALLOWED_TEST_HELPERS.get(project.root.name, ())
            helpers = set()
            for name, c in cards.items():
                if name.startswith(project.module + ".") and c.get("test_helper"):
                    if not name.startswith(allowed):
                        raise ValueError(f"{name}: test_helper is not allowed outside {allowed}")
                    helpers.add(name)
            functions = {
                row["name"]
                for row in rows
                if row["pome"] == project and row["kind"] == "fn" and row["name"] not in helpers
            }
            if backed != functions:
                raise ValueError(f"Missing proof or API: {functions ^ backed}")
            if modeled:
                expected_backed = {
                    project.module + "." + k for k in evidence.contract(project)["cases"]
                }
                if backed != expected_backed:
                    raise ValueError(
                        f"Proof cards and case sets differ: {backed ^ expected_backed}"
                    )
        consumer = project.root == CONSUMER
        for path in [project.root] + (
            [project.verification / "runner"] if modeled and not consumer else []
        ):
            output([emela, "fmt", "--check"], path)
            output([emela, "check"], path)
        verify_model = modeled and not args.quick
        if verify_model:
            refs, reference, totals = proofs(project, cards, args.fresh)
        counts = {}
        for target in targets:
            counts[target] = test(emela, project.root, target)
            if consumer:
                demo(emela, project, target, counts[target])
            if project.root in catalog.DEFAULT and counts[target] == 0:
                raise ValueError(f"{project.module}: no tests")
            message = f"{project.module} · {target} · {counts[target]} tests"
            if verify_model:
                values = (
                    read_row_cases(emela, project, target, read_row_source(project))
                    if consumer
                    else cases(
                        output([emela, "run", "--target", target], project.verification / "runner"),
                        target,
                    )
                )
                compare(reference, values, target)
                message += f", {len(values)} Lean cases matched"
            log(message)
        if verify_model:
            check_faults = consumer_fault if consumer else mutations
            faults = check_faults(emela, project, reference) if args.mutations else None
            pending.append(
                (
                    project,
                    fingerprints[project],
                    version,
                    targets,
                    refs,
                    totals,
                    counts,
                    args.fresh,
                    faults,
                )
            )
    if args.record:
        for project, fingerprint, *_ in pending:
            if evidence.snapshot(project) != fingerprint:
                raise ValueError(f"{project.module} changed during verification. Retry ./check")
        for info in pending:
            evidence.record(*info)
        log(f"Recorded {len(pending)} model checks")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pome", action="append", metavar="DIR")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--quick", action="store_true", help="JS tests only, no Lean")
    mode.add_argument("--target", choices=evidence.BACKENDS)
    parser.add_argument(
        "--mutations", action="store_true", help="inject independent mistakes into copies"
    )
    parser.add_argument("--fresh", action="store_true", help="replay imported declarations too")
    parser.add_argument("--record", action="store_true", help="save successful checks for ./api")
    args = parser.parse_args()
    if args.quick and (args.record or args.fresh or args.mutations):
        parser.error("--quick skips model checks, fresh replay and fault detection")
    try:
        verify(args)
    except (OSError, TypeError, ValueError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
