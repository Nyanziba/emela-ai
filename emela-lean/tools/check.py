"""Recheck the pinned Emela pairs. This script does not modify upstream repositories."""
import argparse
import gzip
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import bundle
import catalog
import sources
from extract import ROOT, require


def call(*args, **opts):
    subprocess.run(list(args), cwd=ROOT, check=True, **opts)


def replay(proof, names):
    bundle.inspect_export(proof, names)
    call("lake", "env", "leanchecker-paranoid", "--from-export", proof)
    call("lake", "env", "lean4lean", "--import", proof)


def replay_bundle():
    compressed = bundle.verify_files()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "proofs.ndjson"
        with gzip.GzipFile(fileobj=io.BytesIO(compressed), mode="rb") as src, path.open("wb") as out:
            shutil.copyfileobj(src, out)
        replay(path, catalog.theorem_sources()[0])
    print("Bundled proof replay passed. Upstream sources were not checked.")


def proofs(export=False, packaging=False, render=False, offline=False):
    names, imports = catalog.theorem_sources()
    require((ROOT / "Emela.lean").read_text() == imports, "Emela.lean import list is stale")
    require((ROOT / "docs/theorems.txt").read_text().splitlines() == sorted(names),
            "stale theorem registry")
    call("lean", "--version")
    call("lake", "build")
    # Replay one module at a time to bound concurrent standard-library reads.
    call("lake", "env", "leanchecker", "Emela", env=dict(os.environ, LEAN_NUM_THREADS="1"))
    with tempfile.TemporaryDirectory() as tmp:
        edges = Path(tmp) / "edges.json"
        call("lake", "env", "lean", "-DwarningAsError=true", "Audit.lean",
             env=dict(os.environ, EMELA_LEAN_GRAPH=str(edges)))
        catalog.check_proof_docs(edges, write=render, offline=offline)
    for oracle in sorted((ROOT / "tests").glob("*Oracle.lean")):
        call("lake", "env", "lean", "-DwarningAsError=true", str(oracle.relative_to(ROOT)))
    if not export:
        return
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dist) as tmp:
        proof = Path(tmp) / "proofs.ndjson"
        with proof.open("wb") as out:
            call("lake", "env", "leanexport", "Emela", "--", *sorted(names), stdout=out)
        require(proof.stat().st_size > 0, "empty proof export")
        replay(proof, names)
        name = Path(bundle.PROOF).name
        with proof.open("rb") as src, gzip.GzipFile(filename=str(Path(tmp) / name),
                                                    mode="wb", mtime=0) as dest:
            shutil.copyfileobj(src, dest)
        if packaging:
            return (Path(tmp) / name).read_bytes()
        (Path(tmp) / name).replace(dist / name)
        print("Exported and replayed", dist / name)


def main():
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--proofs-only", action="store_true", help="offline Lean build and audit only")
    mode.add_argument("--render", action="store_true", help="regenerate declarations and ledger, then verify")
    mode.add_argument("--preview-main", action="store_true", help="make an isolated review copy for current heads")
    mode.add_argument("--bundle", action="store_true", help="run --full --main --export and package verified files")
    mode.add_argument("--bundle-pinned", action="store_true",
                      help="package the reviewed snapshot even if the live main branches move")
    mode.add_argument("--replay", action="store_true", help="offline check of bundled files and exported proofs")
    mode.add_argument("--check-files", action="store_true", help="check bundle inputs and hashes offline")
    parser.add_argument("--main", action="store_true", help="require official main heads to match the pins")
    parser.add_argument("--full", action="store_true", help="build Emela, check official index, test JS/WASM/native")
    parser.add_argument("--export", action="store_true", help="export and replay all registered proofs")
    args = parser.parse_args()
    if args.replay or args.check_files:
        if args.main or args.full or args.export:
            parser.error("use --replay or --check-files on its own")
        if args.check_files:
            bundle.verify_files()
        else:
            replay_bundle()
        return
    if args.bundle or args.bundle_pinned:
        if args.bundle_pinned and args.main:
            parser.error("use --bundle to require the current main branches")
        args.main = args.bundle
        args.full = args.export = True
        before = bundle.digests(bundle.project_files())
    if args.proofs_only and (args.main or args.full):
        parser.error("--proofs-only is independent of upstream and the Emela runtime")
    if args.preview_main and (args.main or args.full or args.export):
        parser.error("use --preview-main on its own")
    if not args.proofs_only:
        sources.prepare()
        if args.preview_main:
            sources.preview()
            return
        if args.main:
            sources.compare_main()
        catalog.check_catalog(args.render)
    compressed = proofs(args.export, args.bundle or args.bundle_pinned, args.render, args.proofs_only)
    if args.full:
        import targets
        compiler = sources.build()
        sources.official_index(compiler)
        targets.verify()
        import core_checks
        core_checks.verify()
        import source_checks
        source_checks.verify()
        import position_checks
        position_checks.verify()
        import diagnostic_checks
        diagnostic_checks.verify()
        import candidates
        candidates.verify()
        call(sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v")
        sources.prepare()
        catalog.check_catalog()
        if args.main:
            sources.compare_main()
        if args.bundle or args.bundle_pinned:
            bundle.seal(before, compressed, compiler, main=args.main)
    if args.proofs_only:
        print("Lean verification passed. Upstream sources were not checked.")
    else:
        print("Verified the registered claims for the pinned sources.")
        findings = [c for c in catalog.CLAIMS if c.kind in ("反例", "版による差")]
        if findings:
            print("Counterexamples and version differences checked by Lean. See docs/FINDINGS.md")
            for claim in findings:
                print(f"  {claim.key}: {claim.goal}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as err:
        print(f"Verification failed: {err}", file=sys.stderr)
        sys.exit(1)
