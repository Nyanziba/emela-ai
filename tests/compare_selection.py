"""Compare the Lean selector and its inputs to actual Emela tests and Python decisions."""

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import catalog
import split_plan


def main():
    emela = catalog.compiler()
    version = catalog.output([emela, "--version"]).strip()
    split_plan.verified(version)
    folder = catalog.ROOT / "examples/verification"
    catalog.output(["lake", "build", "ExampleProof"], folder, timeout=600)
    oracle = Path(__file__).with_name("SelectionOracle.lean").resolve()
    raw = catalog.output(["lake", "env", "lean", "--run", oracle], folder, timeout=240)
    rows = [json.loads(line) for line in raw.splitlines()]
    examples = [json.dumps(row.pop("example"), sort_keys=True) for row in rows]
    sizes = Counter(len(row["choices"]) for row in rows)
    if len(set(examples)) != 60 or sizes != {0: 20, 1: 31, 2: 6, 3: 3}:
        raise ValueError(f"Incomplete selection oracle: {sizes}")

    sigs = split_plan.signatures(emela)
    for start in range(0, len(rows), 10):
        batch = examples[start : start + 10]
        actual = split_plan.select_many(emela, sigs, [[example] for example in batch])
        for ex, got, expected in zip(batch, actual, rows[start : start + 10], strict=True):
            # Only membership, multiplicity and the final decision matter.
            for result in (got, expected):
                result["choices"].sort()
            if got != expected:
                raise ValueError(f"{ex}: Emela {got}, Lean {expected}")
    print(
        f"{version}: {len(rows)} examples match Lean, {sizes[1]} unique, {sizes[0]} empty, "
        f"{sizes[2] + sizes[3]} ambiguous"
    )


if __name__ == "__main__":
    main()
