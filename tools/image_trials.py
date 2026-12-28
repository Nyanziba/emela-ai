"""Test public-example selection first. Ask the local model only for unresolved tasks."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import catalog
import evaluate
import forms
import grade
import image_plan

FOLDER = grade.SUITES["images"].parent


def public_input(parameters, first):
    def literal(field):
        if field.startswith("Array.from_list(") and field.endswith(")"):
            return json.loads(field[16:-1])
        if field.startswith("(") and field.endswith(")"):
            return json.loads("[" + field[1:-1] + "]")
        return json.loads(field)

    args, want = first
    names = forms.parameters(parameters)
    values = {k: literal(v) for k, v in zip(names, forms.fields(args), strict=True)}
    return json.dumps({**values, "expect": literal(want)}, separators=(",", ":"))


def choose(emela, sigs, parameters, first):
    # The selector does not receive the reference expression or hidden examples.
    example = public_input(parameters, first)
    try:
        remaining, tried = image_plan.select(emela, sigs, [example])
    except image_plan.UnknownRoles:
        return {"status": "unknown", "tried": 0}
    if len(remaining) != 1:
        return {
            "status": "ambiguous" if remaining else "none",
            "tried": tried,
            "choices": remaining,
        }
    return {"status": "direct", "tried": tried, "candidate": remaining[0]}


def experiment(out, port):
    tasks = grade.load("images")
    emela = catalog.compiler()
    sigs = image_plan.signatures(emela)
    selections = {t["id"]: choose(emela, sigs, t["parameters"], t["cases"][0]) for t in tasks}
    fallback = [t for t in tasks if selections[t["id"]]["status"] != "direct"]
    print(
        f"{len(tasks) - len(fallback)} selected by public tests, {len(fallback)} for the model",
        flush=True,
    )
    if not fallback:
        raise ValueError("This experiment expects an unresolved subset")
    raw = out / "fallback.json"
    saved = out / "selection.json"
    if port is not None:
        if raw.exists() or saved.exists():
            raise ValueError("Choose an empty output directory for new inferences")
        subprocess.run(
            [
                catalog.ROOT / "evaluate",
                "--suite",
                "images",
                "--typed",
                "--concise",
                "--run",
                "--port",
                str(port),
                "--output",
                raw,
                "--modes",
                "plan",
                *(arg for t in fallback for arg in ("--task", t["id"])),
            ],
            check=True,
            cwd=catalog.ROOT,
        )
    report = catalog.read_json(raw)
    evaluate.validate(report, fallback)
    baseline = catalog.read_json(FOLDER / "plan.json")
    evaluate.validate(baseline, tasks)
    evaluate.verify_sources(baseline["header"])
    stable = (
        "compiler",
        "model",
        "seed",
        "options",
        "modes",
        "attempts",
        "task_digest",
        "sources",
        "format",
        "types",
        "concise",
    )
    if any(report["header"][k] != baseline["header"][k] for k in stable):
        raise ValueError("The fallback and the baseline must use the same settings")
    primary = {r["task"]: r["attempts"][0]["prompt_hash"] for r in baseline["runs"]}
    if any(r["attempts"][0]["prompt_hash"] != primary[r["task"]] for r in report["runs"]):
        raise ValueError("Different first messages")
    evaluate.replay(report, fallback, emela)
    scores = {r["task"]: r["attempts"][-1]["outcome"] for r in report["runs"]}
    for t in tasks:
        key = t["id"]
        pick = selections[key]
        if pick["status"] == "direct":
            pick["outcome"] = grade.grade(t, pick["candidate"], emela)["outcome"]
        else:
            pick["outcome"] = scores[key]
    counts = evaluate.metrics(report)["plan"]
    result = {
        "selection": selections,
        "tested": sum(x["tried"] for x in selections.values()),
        "direct": len(tasks) - len(fallback),
        "model": len(fallback),
        "model_calls": sum(len(r["attempts"]) for r in report["runs"]),
        "passed": sum(x["outcome"] == "pass" for x in selections.values()),
        "input": counts["input"],
        "output": counts["output"],
        "total": counts["total"],
    }
    if port is not None:
        catalog.write_json(saved, result)
    elif result != catalog.read_json(saved):
        raise ValueError("The verified selections differ from the record")
    print(json.dumps({k: v for k, v in result.items() if k != "selection"}))


def inspect_probes():
    """A follow-up test with the fourth variable convention supplied by the caller."""
    emela = catalog.compiler()
    sigs = image_plan.signatures(emela)
    aliases = "h=ny,w=nx,x=u,y=v,i=k"
    roles = image_plan.role_map(aliases)
    passed, tested, ambiguous = [], 0, {}
    tasks = grade.load("images")
    for task in tasks:
        key = task["id"]
        params = task["parameters"]
        example = public_input(params, task["cases"][0])
        options, count = image_plan.select(emela, sigs, [example], roles)
        tested += count
        if len(options) == 1:
            if grade.grade(task, options[0], emela)["outcome"] != "pass":
                raise ValueError(f"{key}: selected expression failed an additional case")
            passed.append(key)
        elif options:
            # Both examples must work when added to the original, without using the answer.
            probes = image_plan.probe(emela, sigs, params, task["type"], options, roles)
            for entry in probes:
                extra = json.dumps(entry["example"])
                kept, _ = image_plan.select(emela, sigs, [example, extra], roles)
                if kept != [entry["expr"]]:
                    raise ValueError(f"{key}: the probe did not isolate a single candidate")
            ambiguous[key] = probes
        else:
            raise ValueError(f"{key}: no solution from the public example")
    print(
        json.dumps(
            {
                "roles": aliases,
                "tasks": len(tasks),
                "initial_tests": tested,
                "selected_and_passed": len(passed),
                "undecided": ambiguous,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--run", action="store_true", help="new inference in a separate directory")
    mode.add_argument(
        "--probe",
        action="store_true",
        help="inspect ambiguous examples with explicit roles and no model",
    )
    parser.add_argument("--out", type=Path)
    parser.add_argument("--port", type=int, default=11434)
    args = parser.parse_args()
    if args.run and not args.out:
        parser.error("Choose a new output directory with --out")
    try:
        if args.probe:
            inspect_probes()
        else:
            experiment((args.out or FOLDER).resolve(), args.port if args.run else None)
    except (
        OSError,
        RuntimeError,
        ValueError,
        TypeError,
        KeyError,
        subprocess.CalledProcessError,
    ) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
