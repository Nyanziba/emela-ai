"""Connect reviewed sources to checked models. A lookup never runs project code."""

from __future__ import annotations

import json
import os
import re
from hashlib import sha256
from pathlib import Path

import catalog

BACKENDS = ("js", "native", "wasm")
TOOLS = catalog.ROOT / "tools"


def contract(project):
    path = project.verification / "contract.json"
    cfg = catalog.read_json(path)
    if not re.fullmatch(r"[A-Z][a-zA-Z0-9_]*", str(cfg.get("module", ""))):
        raise ValueError(f"{path}: expected one Lean module and namespace")
    if type(cfg.get("bridge", False)) is not bool:
        raise ValueError(f"{path}: bridge must be a boolean")
    cases = cfg.get("cases")
    if (
        not isinstance(cases, dict)
        or not cases
        or any(type(n) is not int or n < 1 for n in cases.values())
    ):
        raise ValueError(f"{path}: expected positive case counts per function")
    if not re.fullmatch("[a-f0-9]{40}", str(cfg.get("spec", ""))):
        raise ValueError(f"{path}: expected a pinned specification revision")
    return cfg


def bind(project):
    """Called only by the author after reviewing the correspondence."""
    contract(project)
    if not project.sources:
        raise ValueError("No Emela sources")
    catalog.write_json(project.verification / "sources.json", project.source_hashes())


def bound(project):
    path = project.verification / "sources.json"
    return path.is_file() and project.source_hashes() == catalog.read_json(path)


def snapshot(project):
    ver = project.verification
    paths = [
        project.cards_file,
        *project.sources,
        project.root / "Pome.toml",
        project.root / "Pome.lock",
        *(project.root / "test").rglob("*.emel"),
    ]
    for folder, subdirs, filenames in os.walk(ver):
        subdirs[:] = [s for s in subdirs if s not in {".lake", "target", "__pycache__", ".git"}]
        for filename in filenames:
            if filename.endswith((".lean", ".emel", ".py", ".toml", ".lock")) or filename in {
                "lean-toolchain",
                "lake-manifest.json",
                "sources.json",
                "contract.json",
            }:
                paths.append(Path(folder) / filename)
    tools = [
        TOOLS / name
        for name in ("Audit.lean.in", "catalog.py", "evidence.py", "verify.py", "local.lock")
    ]
    inputs = [catalog.hashes(project.root, paths), catalog.hashes(TOOLS, tools)]
    if project.root == catalog.ROOT / "examples":
        inputs.append([snapshot(p) for p in catalog.select()])
    return sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()


def record(project, fingerprint, version, targets, theorems, cases, tests, fresh, faults=None):
    if not bound(project) or snapshot(project) != fingerprint:
        raise ValueError(f"{project.module} changed during verification. Retry ./check")
    path = project.verification / "results.json"
    previous = catalog.read_json(path) if path.is_file() else {}
    if previous.get("fingerprint") != fingerprint:
        previous = {}
    runs = previous.get("runs", {})
    prior = runs.get(version, {})
    confirmed = set(prior.get("targets", [])) | set(targets)
    runs[version] = {
        "targets": [t for t in BACKENDS if t in confirmed],
        "tests": {**prior.get("tests", {}), **tests},
        "fresh": bool(prior.get("fresh") or fresh),
        "counterexamples": faults if faults is not None else prior.get("counterexamples", {}),
    }
    catalog.write_json(
        path,
        {
            "fingerprint": fingerprint,
            "runs": runs,
            "theorems": dict(sorted(theorems.items())),
            "cases": dict(sorted(cases.items())),
        },
    )


def describe(project, version, key, card, detailed=False):
    """Records are local regression evidence, never a signature or remote attestation."""
    cfg = contract(project)
    result = {"checked": False, "proof": "Lean model · 未検証"}
    path = project.verification / "results.json"
    if not bound(project):
        result["proof"] = "実装変更 · 要照合"
        return result
    if not path.is_file():
        return result
    state = catalog.read_json(path)
    if snapshot(project) != state.get("fingerprint"):
        result["proof"] = "検証入力の変更 · 要照合"
        return result
    name = key.removeprefix(project.module + ".")
    if state.get("cases") != cfg["cases"] or name not in cfg["cases"]:
        raise ValueError(f"Invalid recorded coverage for {key}")
    refs = {}
    for short in card["proofs"]:
        full = cfg["module"] + "." + short
        if full not in state.get("theorems", {}):
            raise ValueError(f"Missing theorem {full}. Run ./check")
        refs[full] = state["theorems"][full]
    run = state.get("runs", {}).get(version, {})
    targets = run.get("targets", [])
    if not isinstance(targets, list) or not set(targets).issubset(BACKENDS):
        raise ValueError(f"Invalid backend record for {key}")
    if not targets:
        result["proof"] = "Lean model · このEmela版は未照合"
    else:
        result["checked"] = True
        result["proof"] = f"Lean model · {'/'.join(targets)}"
    if detailed:
        result.update(
            source=os.path.relpath(project.root, catalog.ROOT) + "/" + project.find_symbol(key),
            spec=cfg["spec"],
            based_on=card["sections"],
            scope=card["scope"],
            theorems={
                k: os.path.relpath(project.root, catalog.ROOT) + "/" + v for k, v in refs.items()
            },
            compared=cfg["cases"][name] if targets else 0,
            counterexamples=run.get("counterexamples", {}).get(name, []),
            targets=targets,
        )
    return result
