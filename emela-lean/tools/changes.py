"""Inspect upstream inputs without compiling or executing either checkout."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import catalog
import dependencies
import review
import sources
from extract import ROOT, require


def checkout(name, sha, cache):
    require(re.fullmatch("[a-f0-9]{40}", sha), f"bad {name} revision")
    local = sources.REPOS[name]
    if local.is_dir() and catalog.git(local, "rev-parse", "HEAD").strip() == sha:
        path = local
    else:
        path = cache / name / sha
        if not path.exists():
            sources.fetch(name, path, sha)
    sources.clean_checkout(path, sha)
    return path


def differences(old, new, pairs, groups, sections):
    changes, direct = review.impact(old, new, pairs)
    paired = {s for p in pairs for s in p["sections"]}
    bound = {p["path"] for pair in pairs for p in pair["implementation"]}
    missing = sorted(k for k, row in sections.items() if row["kind"] == "対象" and k not in paired)
    code = set()
    for key in new["implementation"]:
        parts = key.split("/")
        if len(parts) > 2 and parts[0] == "crates" and parts[2] in catalog.SOURCE_ROOTS:
            code.add(key)
    todo = sorted(changes["implementation"] & (code - bound))
    return {
        "changed": {k: sorted(v) for k, v in changes.items()},
        "direct": {k: {"sections": s, "files": f} for k, (s, f) in direct.items()},
        "dependent": dependencies.downstream(groups, direct),
        "unpaired_changed_sections": sorted(changes["sections"].intersection(missing)),
        "unpaired_changed_sources": todo,
        "unpaired_sections": missing,
        "unpaired_sources": sorted(code - bound),
        "removed_sections": sorted(set(old["sections"]) - set(new["sections"])),
        "removed_files": sorted(set(old["implementation"]) - set(new["implementation"])),
    }


def inspect(emela_sha, spec_sha, cache):
    emela = checkout("emela", emela_sha, cache)
    mirrored = (emela / "spec/.source").read_text().strip()
    require(re.fullmatch("[a-f0-9]{40}", mirrored), "invalid spec/.source")
    spec_sha = spec_sha or mirrored
    spec = checkout("spec", spec_sha, cache)
    left = set(catalog.tracked(spec, "spec"))
    right = set(catalog.tracked(emela, "spec")) - {"spec/.source"}
    mismatch = sorted(
        (left ^ right) | {k for k in left & right if (spec / k).read_bytes() != (emela / k).read_bytes()}
    )
    docs = ROOT / "docs"
    db = json.loads((docs / "catalog.json").read_text())
    graph = json.loads((docs / "dependencies.json").read_text())
    require(db["sources"] == sources.pins(), "regenerate the pinned catalog with ./check --render")
    require(graph["inputs"] == dependencies.hashes(), "stale proof graph, run ./check --render")
    before = json.loads((docs / "inputs.json").read_text())
    sections = catalog.sections(spec)
    after = review.inputs(spec, emela, sections, catalog.tracked(emela, "crates"))
    return {
        "sources": {"emela": emela_sha, "spec": spec_sha},
        "base": db["sources"],
        "mirror": {"source": mirrored, "files": len(left), "different": mismatch},
        "paths": {"emela": str(emela), "spec": str(spec)},
        "impact": differences(before, after, db["pairs"], graph["groups"], sections),
    }


def repin(page, revisions, cache):
    previous = sources.pins()
    before = {name: checkout(name, sha, cache) for name, sha in previous.items()}
    after = {name: checkout(name, sha, cache) for name, sha in revisions.items()}
    return sources.repin_paths(page, before, after, previous, revisions)


def previous(commit):
    """Use the previous graph so newly added evidence cannot hide earlier gaps."""
    require(re.fullmatch("[a-f0-9]{40}", commit), "invalid comparison commit")

    def then(name):
        return json.loads(catalog.git(ROOT, "show", f"{commit}:./docs/{name}.json"))

    def now(name):
        return json.loads((ROOT / f"docs/{name}.json").read_text())

    before, after = then("catalog"), now("catalog")
    require(after["sources"] == sources.pins(), "catalog has stale pins")
    require(now("dependencies")["inputs"] == dependencies.hashes(), "stale proof graph")
    impact = differences(
        then("inputs"), now("inputs"), before["pairs"], then("dependencies")["groups"], after["sections"]
    )
    return {"base": before["sources"], "sources": after["sources"], "impact": impact}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emela")
    parser.add_argument("--spec")
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--previous", help="compare committed and current ledgers offline")
    parser.add_argument("--repin", type=Path, help="update the findings in a separate draft")
    options = parser.parse_args()
    try:
        if options.previous:
            data = previous(options.previous)
        elif not options.emela or not options.cache:
            parser.error("--emela and --cache are required for upstream inspection")
        elif options.repin:
            require(options.spec, "repinning needs both revisions")
            data = repin(
                options.repin, {"spec": options.spec, "emela": options.emela}, options.cache.resolve()
            )
        else:
            data = inspect(options.emela, options.spec, options.cache.resolve())
        print(json.dumps(data))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as err:
        print(f"Could not inspect sources: {err}", file=sys.stderr)
        sys.exit(1)
