"""Collect only reviewed project inputs and check the exported Lean declaration names."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from extract import ROOT, require

DIST = ROOT / "dist"
PROOF = "dist/emela-proofs.ndjson.gz"
RECORD = "dist/VERIFICATION.json"
ARCHIVE = "emela-lean.zip"
BASE = (".gitignore", "Audit.lean", "Emela.lean", "README.md", "check",
        "lake-manifest.json", "lakefile.toml", "lean-toolchain", "sources.json")
PATTERNS = ("Emela/*.lean", "candidates/*.diff", "tools/*.py", "tools/report.html", "tests/*.rs", "tests/*.lean",
            "tests/*.emel", "tests/*.mjs", "tests/*.expected", "tests/*.toml", "tests/test_*.py", "docs/*.md", "docs/*.json",
            "docs/files.tsv", "docs/index.html", "docs/theorems.txt", "docs/EMELA-LICENSE.txt")


def project_files():
    paths = {ROOT / key for key in BASE}
    for pattern in PATTERNS:
        matches = list(ROOT.glob(pattern))
        require(matches, "missing bundle input: " + pattern)
        paths.update(matches)
    for p in paths:
        require(p.is_file() and p.resolve() == p, "expected a regular project file: " + str(p))
    return {str(p.relative_to(ROOT)): p.read_bytes() for p in sorted(paths)}


def digests(files):
    return {path: sha256(body).hexdigest() for path, body in files.items()}


def inspect_export(path, expected):
    """Check roots as *theorems*, not mere name mentions. Kernel replay follows."""
    names, theorems, axioms = {0: ""}, set(), set()
    with path.open("rb") as src:
        for raw in src:
            if not any(token in raw for token in (b'"in":', b'"thm":', b'"axiom":')):
                continue
            row = json.loads(raw)
            if "in" in row:
                part = row["str"] if "str" in row else row["num"]
                prefix = names[part["pre"]]
                suffix = part["str"] if "str" in part else str(part["i"])
                names[row["in"]] = prefix + "." + suffix if prefix else suffix
            elif "thm" in row:
                theorems.add(names[row["thm"]["name"]])
            elif "axiom" in row:
                axioms.add(names[row["axiom"]["name"]])
    missing = set(expected) - theorems
    require(expected and not missing, f"missing exported theorems: {sorted(missing)[:6]}")
    extra = axioms - {"propext", "Classical.choice", "Quot.sound"}
    require(not extra, f"unexpected axioms in export: {sorted(extra)}")
    print(f"Export contains {len(expected)} registered theorem roots and axioms {sorted(axioms)}.")


def metadata(files):
    data = json.loads(files["docs/catalog.json"])
    pairs = data["pairs"]
    graph = json.loads(files["docs/dependencies.json"])
    sections = {s for p in pairs for s in p["sections"]}
    impl = {r["path"] for p in pairs for r in p["implementation"]}
    return {
        "format": 1,
        "scope": "Partial formalization. Includes counterexamples. Execution checks cover samples.",
        "sources": data["sources"],
        "toolchain": files["lean-toolchain"].decode().strip(),
        "counts": {"sections": len(data["sections"]), "paired_sections": len(sections),
                   "paired_files": len(impl), "groups": len(pairs), "theorems": len(data["theorems"]),
                   "execution_checks": len(data["checks"]), "diagnostics": len(data["diagnostics"]),
                   "codes_with_bindings": sum(bool(row["bindings"]) for row in data["diagnostics"].values()),
                   "theorems_referring_to_generated_definitions": sum(
                       bool(fact["extracted"]) for fact in graph["theorems"].values())},
        "counterexamples": [p["id"] for p in pairs if p["kind"] == "反例"],
        "version_differences": [p["id"] for p in pairs if p["kind"] == "版による差"],
        "sha256": digests(files),
    }


def versions(compiler):
    commands = {"lean": ["lean"], "rustc": ["rustc"], "cargo": ["cargo"],
                "emela": [compiler], "node": ["node"], "wasmtime": ["wasmtime"], "cc": ["cc"]}
    return {key: subprocess.check_output(cmd + ["--version"], text=True, timeout=30).splitlines()[0]
            for key, cmd in commands.items()}


def write_archive(path, files):
    with ZipFile(path, "w") as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo("emela-lean/" + name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if name == "check" else 0o100644) << 16
            archive.writestr(info, data, compress_type=ZIP_STORED if name == PROOF else ZIP_DEFLATED)
    with ZipFile(path) as archive:
        require(archive.testzip() is None, "damaged ZIP")
        require(len(archive.namelist()) == len(files), "wrong archive size")
        for name, data in files.items():
            require(archive.read("emela-lean/" + name) == data, f"archived bytes differ: {name}")


def seal(before, compressed, compiler, *, main=True):
    files = project_files()
    require(digests(files) == before, "project changed during verification, repeat ./check --bundle")
    files[PROOF] = compressed
    report = metadata(files)
    report["versions"] = versions(compiler)
    report["passed"] = (["./check --full --main --export", "main refs checked again after tests"]
                        if main else ["./check --full --export", "pinned source snapshots rechecked"])
    files[RECORD] = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    with tempfile.TemporaryDirectory(dir=DIST) as tmp:
        stage = Path(tmp)
        write_archive(stage / ARCHIVE, files)
        for key in (PROOF, RECORD):
            name = Path(key).name
            (stage / name).write_bytes(files[key])
            (stage / name).replace(ROOT / key)
        (stage / ARCHIVE).replace(DIST / ARCHIVE)
    print(f"Bundle verified: dist/{ARCHIVE}  SHA-256 {sha256((DIST / ARCHIVE).read_bytes()).hexdigest()}")


def verify_files():
    files = project_files()
    files[PROOF] = (ROOT / PROOF).read_bytes()
    record = json.loads((ROOT / RECORD).read_bytes())
    for field, value in metadata(files).items():
        require(record.get(field) == value, "bundle mismatch: " + field)
    print("Bundle contents match dist/VERIFICATION.json.")
    return files[PROOF]
