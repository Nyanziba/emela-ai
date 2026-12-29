"""Export or replay the kernel proofs of Data, Grid and their consumer."""

from __future__ import annotations

import argparse
import gzip
import json
import os
import shutil
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import catalog
import evidence
import verify

ROOT = catalog.ROOT
APP = ROOT / "examples/verification"
OUT = ROOT / "certificates"
BLOB = OUT / "emela.ndjson.gz"
INFO = OUT / "manifest.json"
ALLOWED = {"propext", "Classical.choice", "Quot.sound"}


def inventory():
    pins = catalog.read_json(ROOT / "docs/upstream.json")
    models, roots = {}, []
    for p in [*catalog.select(), catalog.Pome.open(APP.parent)]:
        cfg = evidence.contract(p)
        state = catalog.read_json(p.verification / "results.json")
        if cfg["spec"] != pins["spec"] or not evidence.bound(p):
            raise ValueError(f"{p.module}: review source and specification")
        if evidence.snapshot(p) != state["fingerprint"]:
            raise ValueError(f"{p.module}: verification inputs have changed")
        names = sorted(state["theorems"])
        if not names or any(not n.startswith(cfg["module"] + ".") for n in names):
            raise ValueError(f"{p.module}: missing or inconsistent theorem list")
        models[cfg["module"]] = {"inputs": state["fingerprint"], "theorems": names}
        roots.extend(names)
    if len(roots) != len(set(roots)):
        raise ValueError("Repeated theorem root")
    return models, sorted(roots)


def checked_manifest():
    """Bind the recorded roots and archive to this checkout without rerunning the kernel."""
    expected, _ = inventory()
    raw = INFO.read_bytes()
    info = json.loads(raw)
    if (
        not isinstance(info, dict)
        or info.get("models") != expected
        or info.get("sha256") != sha256(BLOB.read_bytes()).hexdigest()
    ):
        raise ValueError("Changed library certificate. Run ./certificate --write after rechecking.")
    return sha256(raw).hexdigest()


def inspect(path: Path, roots):
    """Resolve theorem declarations in Lean's export, not arbitrary string occurrences."""
    names = {0: ()}
    theorems, axioms = set(), set()
    with path.open("rb") as fp:
        for line in fp:
            item = json.loads(line)
            if not isinstance(item, dict):
                raise TypeError("Expected a Lean export record")
            if "in" in item:
                node = item.get("str", item.get("num"))
                prefix = names[node["pre"]]
                leaf = node["str"] if "str" in node else node["i"]
                if item["in"] in names:
                    raise ValueError("Conflicting name in export")
                names[item["in"]] = (*prefix, leaf)
            elif "thm" in item:
                theorems.add(names[item["thm"]["name"]])
            elif "axiom" in item:
                axioms.add(names[item["axiom"]["name"]])
    missing = [name for name in roots if tuple(name.split(".")) not in theorems]
    if not roots or missing:
        raise ValueError(f"Missing theorem declarations: {missing[:4]}")
    extra = axioms - {tuple(name.split(".")) for name in ALLOWED}
    if extra:
        raise ValueError(f"Unexpected axioms: {extra}")
    return sorted(".".join(name) for name in axioms)


def kernel(path, roots):
    axioms = inspect(path, roots)
    subprocess.run(
        ["lake", "env", "leanchecker-paranoid", "--from-export", path],
        cwd=APP,
        check=True,
        stdin=subprocess.DEVNULL,
        timeout=900,
    )
    print(f"Kernel accepted {len(roots)} theorem roots. Axioms: {', '.join(axioms)}")
    return axioms


def export(tmp, model, roots):
    catalog.output(["lake", "build", "ExampleProof"], APP, timeout=600)
    for p in [*catalog.select(), catalog.Pome.open(APP.parent)]:
        name = evidence.contract(p)["module"]
        if sorted(verify.declarations(p, name)) != model[name]["theorems"]:
            raise ValueError("Regenerate proof records from the loaded declarations")
    raw = tmp / "proof.ndjson"
    with raw.open("wb") as output:
        subprocess.run(
            ["lake", "env", "leanexport", "ExampleProof", "--", *roots],
            cwd=APP,
            check=True,
            stdin=subprocess.DEVNULL,
            stdout=output,
            timeout=900,
        )
    axioms = kernel(raw, roots)
    archive = tmp / BLOB.name
    with (
        raw.open("rb") as src,
        archive.open("wb") as dest,
        gzip.GzipFile(filename="", mode="wb", fileobj=dest, mtime=0, compresslevel=7) as compressed,
    ):
        shutil.copyfileobj(src, compressed)
    if inventory() != (model, roots):
        raise ValueError("Inputs changed during export")
    manifest = {
        "models": model,
        "toolchain": (APP / "lean-toolchain").read_text().strip(),
        "axioms": axioms,
        "bytes": raw.stat().st_size,
        "sha256": sha256(archive.read_bytes()).hexdigest(),
    }
    OUT.mkdir(exist_ok=True)
    os.replace(archive, BLOB)
    catalog.write_json(INFO, manifest)
    print(f"Wrote {BLOB.relative_to(ROOT)}")


def replay(tmp, models, roots):
    info = catalog.read_json(INFO)
    if (
        info["models"] != models
        or info["toolchain"] != (APP / "lean-toolchain").read_text().strip()
    ):
        raise ValueError("A different proof set is recorded. Recheck before exporting.")
    if sha256(BLOB.read_bytes()).hexdigest() != info["sha256"]:
        raise ValueError("Damaged or outdated proof archive")
    raw = tmp / "proof.ndjson"
    with gzip.open(BLOB, "rb") as src, raw.open("wb") as dest:
        shutil.copyfileobj(src, dest)
    if raw.stat().st_size != info["bytes"] or kernel(raw, roots) != info["axioms"]:
        raise ValueError("Inconsistent proof metadata")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write", action="store_true", help="replace the export after successful verification"
    )
    args = parser.parse_args()
    try:
        models, roots = inventory()
        catalog.TARGET.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=catalog.TARGET) as tmp:
            action = export if args.write else replay
            action(Path(tmp), models, roots)
    except (
        OSError,
        ValueError,
        TypeError,
        RuntimeError,
        KeyError,
        subprocess.SubprocessError,
    ) as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
