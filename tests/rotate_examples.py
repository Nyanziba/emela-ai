"""Rotate successful examples after the benchmark. This check never generates model answers."""

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import catalog
import grade
import split_plan

# Expected matches in task order. None marks an error case reserved for grading.
MATCHES = {
    "cut_points": [2, None, 2, 1],
    "cut_reverse_args": [1, 1, 1, 2],
    "cut_count": [1, 1, 1, None],
    "frames_count": [1, 1, None, 3],
    "ranges_for_list": [1, 1, None],
}


def main():
    emela = catalog.compiler()
    version = catalog.output([emela, "--version"]).strip()
    split_plan.verified(version)
    signatures = split_plan.signatures(emela)
    inputs = []
    matches = {}
    skipped = 0
    for task in grade.load("updates"):
        if split_plan.public_example(task) is None:
            continue
        matches[task["id"]] = [None] * len(task["cases"])
        for number, case in enumerate(task["cases"], 1):
            if case[1].startswith("!"):
                skipped += 1
                continue
            # Only this one example enters the selector. Keep all cases for independent grading.
            raw = split_plan.public_example(dict(task, cases=[case]))
            inputs.append((task, number, raw))

    decisions = split_plan.select_many(
        emela, signatures, [[raw] for _, _, raw in inputs]
    )
    totals = Counter()
    scores = {}
    probes = []
    for (task, number, raw), choice in zip(inputs, decisions, strict=True):
        key = task["id"]
        matches[key][number - 1] = len(choice["choices"])
        if expression := choice["candidate"]:
            pair = (key, expression)
            if pair not in scores:
                scores[pair] = grade.grade(task, expression, emela)["outcome"]
            outcome = "passed" if scores[pair] == "pass" else "wrong"
        elif choice["choices"]:
            outcome = "ambiguous"
            witnesses = split_plan.probe(emela, signatures, raw, choice["choices"])
            if Counter(w["expr"] for w in witnesses) != Counter(choice["choices"]):
                raise ValueError(f"{key} #{number}: missing or duplicated follow-up")
            for witness in witnesses:
                probes.append(([raw, json.dumps(witness["example"])], witness["expr"]))
        else:
            outcome = "empty"
        totals[outcome] += 1
        print(f"{key} #{number}: {len(choice['choices'])} matches, {outcome}")

    if matches != MATCHES:
        raise ValueError(f"Review per-example matches: {matches}")
    if totals != {"passed": 11, "ambiguous": 4} or skipped != 4 or len(probes) != 9:
        raise ValueError(
            f"Review selection results: {totals}, {skipped} exclusions, {len(probes)} probes"
        )
    rerun = split_plan.select_many(
        emela, signatures, [examples for examples, _ in probes]
    )
    for (_, expected), result in zip(probes, rerun, strict=True):
        if result["candidate"] != expected:
            raise ValueError(f"Probe for {expected} produced {result}")
    print(
        f"{version}: {len(inputs)} examples, {skipped} error cases excluded, {dict(totals)}"
    )
    print(f"{len(probes)} distinguishing follow-ups confirmed, no model calls")


if __name__ == "__main__":
    main()
