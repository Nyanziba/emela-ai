"""Build a selected revision and preserve only evidence from a completed run."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import catalog
import certificate
import evaluate
import evidence
import grade
import proofdocs
import split_plan

ROOT = catalog.ROOT
LEAN = ROOT / "emela-lean"
CACHE = ROOT / "target/upstream"
HISTORY = ROOT / "history"
ANSWERS = ROOT / "bench/updates"
PAIRS = LEAN / "dist/VERIFICATION.json"
OPTIONAL = {f"Std.{kind}.{op}" for kind in ("Map", "Set") for op in ("any", "all")}


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(*args, cwd=ROOT, env=None):
    print("+", " ".join(map(str, args)), flush=True)
    subprocess.run(args, cwd=cwd, env=env, check=True, stdin=subprocess.DEVNULL)


def inputs():
    return {
        p.module: evidence.snapshot(p) for p in [*catalog.select(), catalog.Pome.open(ROOT / "examples")]
    }


def assessment_inputs():
    """Bind the comparison programs, prompts and grading rules to the measured run."""
    paths = [
        ROOT / "tools" / name
        for name in (
            "evaluate.py",
            "split_plan.py",
            "certificate.py",
            "proofdocs.py",
            "forms.py",
            "search.py",
            "grade.py",
            "vocabulary.py",
            "std.json",
            "diagnostics.py",
            "version_checks.py",
        )
    ]
    paths.extend(
        LEAN / name
        for name in (
            "Emela/Structural.lean",
            "Emela/Extracted.lean",
            "tests/structural.emel",
            "tests/bindings.emel",
            "tests/duplicate.toml",
            "tests/StructuralOracle.lean",
            "tools/targets.py",
        )
    )
    paths.append(grade.SUITES["updates"])
    hashes = catalog.hashes(ROOT, paths)
    require(len(hashes) == len(paths), "Missing comparison input")
    return digest(json.dumps(hashes, sort_keys=True).encode())


def models(compiler):
    out = {}
    for p in [*catalog.select(), catalog.Pome.open(ROOT / "examples")]:
        state, verified = proofdocs.verified(p)
        require(compiler in verified, f"{p.module} has no full run on {compiler}")
        run_info = state["runs"][compiler]
        require(
            set(run_info["tests"]) == set(evidence.BACKENDS)
            and all(n > 0 for n in run_info["tests"].values()),
            f"Missing tests on {p.module}",
        )
        require(state["cases"] == evidence.contract(p)["cases"], f"Unexpected input counts in {p.module}")
        out[p.module] = {
            "inputs": state["fingerprint"],
            "theorems": len(state["theorems"]),
            "cases": sum(state["cases"].values()),
            "tests": run_info["tests"],
            "mutations": sum(len(v) for v in run_info["counterexamples"].values()),
        }
    return out


def check_artifacts(companion=True):
    manifest = certificate.checked_manifest()
    if companion:
        catalog.output([LEAN / "check", "--check-files"])
    return manifest


def companion_record(pins, compiler):
    report = catalog.read_json(PAIRS)
    require(report["sources"] == pins and report["versions"]["emela"] == compiler, "Mismatched bundle")
    return {
        "counts": report["counts"],
        "counterexamples": report["counterexamples"],
        "version_differences": report["version_differences"],
        "bundle_manifest": digest(PAIRS.read_bytes()),
    }


def confirm(record):
    """Before appending, recheck the inputs after the final network operation."""
    require(assessment_inputs() == record["assessment_inputs"], "Comparison programs changed")
    require(record["models"] == models(record["compiler"]), "Recorded checks have changed")
    main = record["release"] is None
    require(check_artifacts(main) == record["certificate_manifest"], "Library certificate changed")
    if main:
        require(
            record["companion"] == companion_record(record["sources"], record["compiler"]),
            "Companion changed during verification",
        )
    scores = record["assessment"]
    require(
        scores["task_digest"] == digest(grade.SUITES["updates"].read_bytes()), "Evaluation tasks changed"
    )
    for answer in scores["answers"]:
        require(answer == answer_record(ROOT / answer["file"]), "Evaluation answers changed")


def build(info, release):
    if release:
        tree = Path(info["paths"]["emela"])
        env = dict(
            os.environ,
            CARGO_INCREMENTAL="0",
            CARGO_PROFILE_DEV_DEBUG="0",
            CARGO_TARGET_DIR=str(tree / "target"),
        )
        run("cargo", "build", "--locked", "-p", "emela-cli", cwd=tree, env=env)
    else:
        run(LEAN / "check", "--bundle-pinned")
        tree = LEAN / ".sources/emela"
    exe = tree / "target/debug/emela"
    compiler = catalog.output([exe, "--version"]).strip()
    require(compiler.endswith("+" + info["sources"]["emela"][:7]), f"Wrong compiler: {compiler}")
    if release:
        require(compiler.split("+")[0] == "emela " + release["tag"][1:], "Release version mismatch")
    return exe, compiler


def binding_evidence(status, stderr):
    """The stable release has no compiler check JSON interface."""
    codes = re.findall(r"^error\[(E\d+)\]: (.*)$", stderr, re.MULTILINE)
    spots = [[int(a), int(b)] for a, b in re.findall(r"src/main\.emel:(\d+):(\d+)", stderr)]
    occurrences = [[6, 3], [7, 4], [7, 10]]
    require(
        status == 1
        and spots in ([[8, 3]], [*occurrences, [8, 3]])
        and len(codes) == len(spots)
        and all(code == "E3108" for code, _ in codes)
        and codes[-1][1].startswith("refutable pattern in binding")
        and all(msg.startswith("cannot write const `UNIT`") for _, msg in codes[:-1]),
        f"Unexpected binding diagnostics: {stderr[:360]}",
    )
    return {"code": "E3108", "const_starts": spots[:-1], "pattern_start": spots[-1]}


def observe(exe):
    """Record the real CLI result, including compilers without a JSON command."""
    _, rows, _ = catalog.catalog(str(exe), [], refresh=True)
    api = {r["name"] for r in rows if r["kind"] == "fn"}
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        project = Path(tmp).resolve()
        (project / "src").mkdir()
        (project / "src/main.emel").write_text("fn main() { () }\n")
        shutil.copyfile(LEAN / "tests/duplicate.toml", project / "Pome.toml")
        env = dict(os.environ, NO_COLOR="1", HOME=str(project), GIT_ALLOW_PROTOCOL="file")

        def check_project():
            return subprocess.run(
                [exe, "check", project],
                cwd=project,
                env=env,
                capture_output=True,
                text=True,
                timeout=90,
                check=False,
            )

        result = check_project()
        require(
            result.returncode == 1
            and "is in both [dependencies] and [dev-dependencies]" in result.stderr,
            f"Unexpected duplicate dependency result: {result.stderr[:260]}",
        )
        require("Pome.toml" in result.stderr, "Missing manifest path")
        codes = re.findall(r"error\[(E\d+)\]", result.stderr)
        require(codes in ([], ["E2308"]), f"Unexpected manifest code {codes}")
        (project / "Pome.toml").write_text("")
        shutil.copyfile(LEAN / "tests/bindings.emel", project / "src/main.emel")
        binding = check_project()
        bindings = binding_evidence(binding.returncode, binding.stderr)
    structural = json.loads(
        catalog.output(
            [sys.executable, "-B", LEAN / "tools/targets.py", "--structural", exe], timeout=1200
        )
    )
    return {
        "map_set": sorted(OPTIONAL & api),
        "duplicate_dependency": codes[0] if codes else None,
        "binding_const": bindings,
        "structural_self": structural,
    }


def answer_record(path):
    path = path.resolve()
    require(path.is_relative_to(ANSWERS) and path.suffix == ".json", f"Save logs under {ANSWERS}")
    data = catalog.read_json(path)
    header = data["header"]
    require(header.get("suite") == "updates", "Use the updates suite")
    return {
        "file": str(path.relative_to(ROOT)),
        "sha256": digest(path.read_bytes()),
        "generated_with": header["compiler"],
        "model": header["model"],
        "constraint": "typed"
        if "types" in header
        else "vocabulary"
        if "vocabulary" in header
        else "free",
        "metrics": evaluate.metrics(data),
    }


def measurement_label(name, archived):
    """Never ask --resume to replace a published run made with different inputs."""
    original = {str((ANSWERS / f"{name}{suffix}.json").relative_to(ROOT)) for suffix in ("", "-typed")}
    current, method = inputs(), assessment_inputs()
    for record in archived:
        if not any(a["file"] in original for a in record["assessment"]["answers"]):
            continue
        if (
            record["assessment_inputs"] != method
            or {m: v["inputs"] for m, v in record["models"].items()} != current
        ):
            key = digest(json.dumps([current, method], sort_keys=True).encode())[:12]
            return name + "-" + key
    return name


def assessment(exe, env, paths, measure, port, name):
    tasks = grade.load("updates")
    result = {
        "tasks": len(tasks),
        "examples": grade.references(exe, tasks),
        "split_plan": split_plan.assess(exe, tasks),
        "task_digest": digest(grade.SUITES["updates"].read_bytes()),
        "answers": [],
    }
    if measure:
        paths = []
        name = measurement_label(name, records())
        for suffix, flags in [
            ("", ["--guided", "--modes", "brief", "hint", "usage"]),
            ("-typed", ["--typed", "--modes", "brief", "plan", "example-plan"]),
        ]:
            path = ANSWERS / (name + suffix + ".json")
            run(
                "./evaluate",
                "--suite",
                "updates",
                "--run",
                "--concise",
                "--attempts",
                "1",
                "--port",
                str(port),
                *flags,
                "--output",
                path,
                "--resume",
                env=env,
            )
            paths.append(path)
    require(len({p.resolve() for p in paths}) == len(paths), "Duplicate answer log")
    for path in sorted(paths):
        log = answer_record(path)
        report = catalog.read_json(path)
        evaluate.validate(report, tasks)
        if log["generated_with"] == catalog.output([exe, "--version"]).strip():
            run("./evaluate", "--prompts", path, env=env)
        evaluate.replay(report, tasks, exe)
        result["answers"].append(log)
    return result


def verify(info, release, answers, measure, port):
    pins = info["sources"]
    model_pins = proofdocs.check_pins()
    require(
        all(model_pins[k] == v for k, v in info["base"].items()), "Different library and companion pins"
    )
    before = inputs()
    method = assessment_inputs()
    exe, compiler = build(info, release)
    if release:
        run("lake", "build", "Emela.Structural", cwd=LEAN)
        run("lake", "env", "leanchecker", "Emela.Structural", cwd=LEAN)
    env = dict(os.environ, EMELA=str(exe))
    observations = observe(exe)
    run("./check", "--fresh", "--mutations", "--record", env=env)
    require(method == assessment_inputs(), "Comparison programs changed. Retry before measuring.")
    require(before == inputs(), "Library changed during verification")
    verified = models(compiler)
    current, _ = certificate.inventory()
    if not certificate.INFO.exists() or catalog.read_json(certificate.INFO)["models"] != current:
        run("./certificate", "--write", env=env)
    else:
        run("./certificate", env=env)
    companion = None
    if not release:
        companion = companion_record(pins, compiler)
        run("./tools/run", "tools/proofdocs.py", "--spec", info["paths"]["spec"], env=env)
    elif all(
        any(v.endswith("+" + model_pins["emela"][:7]) for v in proofdocs.verified(p)[1])
        for p in [*catalog.select(), catalog.Pome.open(ROOT / "examples")]
    ):
        run("./tools/run", "tools/proofdocs.py", env=env)
    name = release["tag"] if release else "main-" + pins["emela"][:12]
    scores = assessment(exe, env, answers, measure, port, name)
    require(before == inputs() and verified == models(compiler), "Library changed during verification")
    for key, path in info["paths"].items():
        require(
            catalog.output(["git", "rev-parse", "HEAD"], path).strip() == pins[key], "Checkout changed"
        )
        require(not catalog.output(["git", "status", "--porcelain"], path), f"Modified {key} checkout")
    return {
        "format": 1,
        "assessment_inputs": method,
        "release": release,
        "sources": pins,
        "compiler": compiler,
        "mirrored_files": info["mirror"]["files"],
        "library_spec": model_pins["spec"],
        "changed_library_sections": sorted(
            set(info["impact"]["changed"]["sections"]) & proofdocs.LINKS.keys()
        ),
        "models": verified,
        "targets": list(evidence.BACKENDS),
        "observed": observations,
        "certificate_manifest": digest(certificate.INFO.read_bytes()),
        "companion": companion,
        "assessment": scores,
    }


def record_path(record):
    release, pins = record["release"], record["sources"]
    name = release["tag"] if release else "main"
    require(re.fullmatch(r"main|v[0-9]+\.[0-9]+\.[0-9]+", name), "Invalid record label")
    require(
        set(pins) == {"spec", "emela"} and all(re.fullmatch("[a-f0-9]{40}", s) for s in pins.values()),
        "Invalid recorded source",
    )
    key = digest(json.dumps(record, sort_keys=True, separators=(",", ":")).encode())[:16]
    return HISTORY / f"{name}-{pins['emela'][:10]}-{key}.json"


def records():
    logs = []
    for path in sorted(HISTORY.glob("*.json")):
        record = catalog.read_json(path)
        require(
            record_path(record) == path and record["format"] == 1, f"Changed verification record: {path}"
        )
        pins, release = record["sources"], record["release"]
        require(record["compiler"].endswith("+" + pins["emela"][:7]), f"Wrong revision in {path}")
        require(record["targets"] == list(evidence.BACKENDS), f"Missing backend in {path}")
        require(set(record["models"]) >= {"Data", "Grid", "Examples"}, f"Missing model in {path}")
        for model in record["models"].values():
            require(
                all(model[key] > 0 for key in ("theorems", "cases", "mutations"))
                and set(model["tests"]) == set(record["targets"])
                and all(test > 0 for test in model["tests"].values()),
                f"Incomplete verification in {path}",
            )
        require(bool(record["companion"]) == (release is None), f"Inconsistent scope in {path}")
        if release:
            require(
                release["emela"] == pins["emela"]
                and record["compiler"].split("+")[0] == "emela " + release["tag"][1:],
                f"Wrong release SHA or version in {path}",
            )
        else:
            require(record["library_spec"] == pins["spec"], f"Wrong specification in {path}")
        require(
            record["assessment"]["examples"] >= record["assessment"]["tasks"] > 0,
            f"Missing assessment in {path}",
        )
        for answer in record["assessment"]["answers"]:
            require(answer == answer_record(ROOT / answer["file"]), f"Changed AI log in {path}")
            report = catalog.read_json(ROOT / answer["file"])
            header = report["header"]
            require(
                header["task_digest"] == record["assessment"]["task_digest"], f"Wrong suite in {path}"
            )
            if "example-plan" in header.get("modes", []):
                if header["compiler"] == record["compiler"]:
                    require(
                        header["selection"]["manifest"] == record["certificate_manifest"],
                        f"Different selection evidence in {path}",
                    )
                if record["assessment_inputs"] == assessment_inputs():
                    evaluate.validate(report, grade.load("updates"))
        logs.append(record)
    return logs


def save(record):
    path = record_path(record)
    HISTORY.mkdir(exist_ok=True)
    if path.exists():
        require(catalog.read_json(path) == record, "Refusing to replace existing evidence")
        return path
    # Link only complete files. A concurrent writer cannot overwrite earlier history.
    with tempfile.TemporaryDirectory(dir=HISTORY) as folder:
        staged = Path(folder) / path.name
        catalog.write_json(staged, record)
        staged.chmod(0o644)
        try:
            os.link(staged, path)
        except FileExistsError:
            require(catalog.read_json(path) == record, "Conflicting verification record")
    return path


def check_history():
    saved = records()
    require(saved, "No recorded verification runs")
    current = inputs()
    pinned = catalog.read_json(LEAN / "sources.json")
    docs = proofdocs.check_pins()
    require(all(docs[k] == v for k, v in pinned.items()), "Different library and companion pins")
    manifest = check_artifacts()
    matching = []
    for record in saved:
        if {m: v["inputs"] for m, v in record["models"].items()} != current:
            continue
        require(
            models(record["compiler"]) == record["models"], "Run data differs from saved verification"
        )
        if (
            record["companion"]
            and record["sources"] == pinned
            and record["assessment_inputs"] == assessment_inputs()
            and record["certificate_manifest"] == manifest
            and record["assessment"]["task_digest"] == digest(grade.SUITES["updates"].read_bytes())
            and record["companion"] == companion_record(pinned, record["compiler"])
        ):
            matching.append(record)
    require(matching, "No matching main verification. Run ./update --verify pinned.")
    proofdocs.write(ROOT / "docs/PROOFS.md", proofdocs.render(), True)
    print(f"{len(saved)} version records, {len(matching)} match the current main pair and library.")


def prepare(report, release, observed):
    """Create a separate Git worktree so even a failed render leaves a reviewable candidate."""
    pins = report["sources"]
    folder = CACHE / "drafts" / (pins["spec"][:12] + "-" + pins["emela"][:12])
    require(not folder.exists(), f"Review the existing draft at {folder}")
    commit = catalog.output(["git", "rev-parse", "HEAD"]).strip()
    for name in ("sources.json", "docs/catalog.json", "docs/inputs.json", "docs/dependencies.json"):
        previous = catalog.output(["git", "show", f"{commit}:emela-lean/{name}"])
        require(
            previous == (LEAN / name).read_text(),
            "Commit the reviewed ledger before preparing the next pair",
        )
    folder.parent.mkdir(parents=True, exist_ok=True)
    run("git", "worktree", "add", "--detach", folder, commit)
    print(f"Candidate: {folder}", flush=True)
    shutil.copyfile(CACHE / "REVIEW.md", folder / "REVIEW.md")
    anchor = folder / "docs/upstream.json"
    previous = catalog.read_json(anchor)
    require(all(previous[k] == v for k, v in report["base"].items()), "Inconsistent baseline")
    previous.update(
        previous_emela=previous["emela"],
        previous_spec=previous["spec"],
        **pins,
        observed_utc=observed,
        review_base=commit,
        release=f"emela {release['tag'][1:]}+{release['emela'][:7]}",
    )
    catalog.write_json(anchor, previous)
    catalog.write_json(folder / "emela-lean/sources.json", pins)
    for name in ("data", "grid", "examples"):
        contract = folder / name / "verification/contract.json"
        data = catalog.read_json(contract)
        data["spec"] = pins["spec"]
        catalog.write_json(contract, data)
    issues = json.loads(
        catalog.output(
            [
                sys.executable,
                "-B",
                LEAN / "tools/changes.py",
                "--cache",
                CACHE,
                "--emela",
                pins["emela"],
                "--spec",
                pins["spec"],
                "--repin",
                folder / "emela-lean/docs/FINDINGS.md",
            ],
            timeout=360,
        )
    )
    if issues:
        with (folder / "REVIEW.md").open("a", encoding="utf-8") as page:
            page.write("\n## 反例集の手動確認が必要な引用\n\n")
            page.writelines(f"- {link}\n" for link in issues)
        print("Citations moved ambiguously or changed. Review emela-lean/docs/FINDINGS.md.", flush=True)
    run(folder / "emela-lean/check", "--render", cwd=folder)
    print("Review REVIEW.md and emela-lean/docs/FINDINGS.md in the candidate before verification.")
