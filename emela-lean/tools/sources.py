"""Isolate source snapshots from all user worktrees."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from catalog import DOCS, PIN_FILE, check_catalog, git, sections, tracked
import review
import dependencies
from extract import ROOT, EMELA, SPEC, require

REPOS = {"spec": SPEC, "emela": EMELA}


def remote(name):
    require(name in REPOS, "unknown project " + name)
    return f"https://github.com/emela-lang/{name}.git"


def pins():
    data = json.loads(PIN_FILE.read_text())
    require(set(data) == set(REPOS), "need spec and emela pins")
    for key, rev in data.items():
        require(re.fullmatch("[a-f0-9]{40}", rev), f"{key}: use a full commit id")
    return data


def heads():
    result = {}
    for name in REPOS:
        output = git(ROOT, "ls-remote", "--exit-code", remote(name), "refs/heads/main")
        sha, ref = output.strip().split()
        require(ref == "refs/heads/main" and re.fullmatch("[a-f0-9]{40}", sha),
                f"{name}: malformed upstream reply")
        result[name] = sha
    return result


def compare_main():
    upstream = heads()
    diff = [f"{k} {sha} -> {upstream[k]}" for k, sha in pins().items() if sha != upstream[k]]
    require(not diff, "main moved, review with ./check --preview-main\n" + "\n".join(diff))
    print("Both official main refs match sources.json.")


def fetch(name, path, rev):
    path.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        checkout = Path(tmp) / name
        git(ROOT, "init", "-q", str(checkout))
        git(checkout, "remote", "add", "origin", remote(name))
        git(checkout, "fetch", "--no-tags", "--depth=1", "origin", rev)
        git(checkout, "checkout", "-q", "--detach", "FETCH_HEAD")
        require(git(checkout, "rev-parse", "HEAD").strip() == rev, "checkout mismatch")
        require(not path.exists(), "refusing to replace " + str(path))
        checkout.rename(path)


def clean_checkout(path, rev):
    require((path / ".git").is_dir(), f"not a private checkout: {path}")
    actual = git(path, "rev-parse", "HEAD").strip()
    require(actual == rev, f"{path} is at {actual}, expected {rev}. Keep it and use a fresh directory.")
    changes = git(path, "status", "--porcelain", "--untracked-files=all")
    require(not changes, f"changes in {path}:\n{changes[:1500]}")


def mirror():
    # Compare the actual spec files. The .source revision may differ only in proposals.
    left, right = set(tracked(SPEC, "spec")), set(tracked(EMELA, "spec")) - {"spec/.source"}
    changed = sorted((left ^ right) | {p for p in left & right
                                       if (SPEC / p).read_bytes() != (EMELA / p).read_bytes()})
    require(not changed, "the two spec trees disagree, review before pairing:\n" + "\n".join(changed))
    print(f"mirror: {len(left)} files identical, .source = {(EMELA/'spec/.source').read_text().strip()}")


def prepare():
    for name, rev in pins().items():
        path = REPOS[name]
        if not path.exists():
            fetch(name, path, rev)
        clean_checkout(path, rev)
        print(f"{name} {rev}")
    mirror()


def build_env():
    return dict(os.environ, CARGO_PROFILE_DEV_DEBUG="0", CARGO_INCREMENTAL="0", INSTA_UPDATE="no",
                CARGO_TARGET_DIR=str(EMELA / "target"))


def build():
    env = build_env()
    packages = ["emela-cli", "emela-core", "emela-types", "emela-syntax", "emela-resolve", "emela-lsp", "emela-driver", "emela-pome"]
    args = [arg for name in packages for arg in ("-p", name)]
    subprocess.run(["cargo", "build", "--locked", *args], cwd=EMELA, env=env, check=True)
    exe = EMELA / "target/debug/emela"
    version = subprocess.check_output([exe, "--version"], text=True).strip()
    require(pins()["emela"][:7] in version, f"unexpected Emela build: {version}")
    print(version)
    return exe


def official_index(compiler):
    # When the older spelling is rejected, make the one-line adaptation
    # in a temporary tool only. Never touch either source snapshot.
    with tempfile.TemporaryDirectory(prefix="emela-spec-tool-") as tmp:
        tool = Path(tmp) / "spec"
        shutil.copytree(SPEC / "tools/spec", tool, ignore=shutil.ignore_patterns("target"))
        entry = tool / "src/main.emel"
        probe = subprocess.run([compiler, "check", tool], capture_output=True, text=True, timeout=120)
        if probe.returncode:
            text = entry.read_text()
            old = "with Process {"
            require("E4108" in probe.stderr and text.count(old) == 1, probe.stderr)
            print("Index tool: E4108, using with Process() in the temporary copy.")
            entry.write_text(text.replace(old, "with Process() {"))
        cmd = [compiler, "run", tool, "--", "--root", SPEC]
        subprocess.run(cmd + ["check"], check=True, timeout=180)
        raw = subprocess.check_output(cmd + ["index"], text=True, timeout=180)
        official = []
        for line in raw.splitlines():
            m = re.fullmatch(r"\s*\[([a-z0-9.-]+)\]  (.*?)  \((spec/.*):(\d+)\)", line)
            require(m, "unexpected official index entry: " + line)
            official.append((m[1], m[2], m[3], int(m[4])))
        local = [(key, s["title"], s["path"], s["line"]) for key, s in sections().items()]
        require(sorted(official) == sorted(local), "catalog differs from official tools/spec index")
        print(f"official index: {len(official)} titles, paths and line numbers match")


LINE_LINK = re.compile(
    r"https://github\.com/emela-lang/(spec|emela)/blob/([a-f0-9]{40})/([^#)\s]+)#L(\d+)(?:-L(\d+))?"
)


def new_span(before, after, first, last):
    """Keep identical text at the same location, or follow a unique move."""
    if not 1 <= first <= last <= len(before):
        return None
    block = before[first - 1:last]
    if after[first - 1:last] == block:
        return first, last
    matches = [i for i in range(len(after)) if after[i:i + len(block)] == block]
    if len(matches) == 1:
        return matches[0] + 1, matches[0] + len(block)
    return None


def repin_findings(page, old_root, new_root, old, new):
    """Change a draft only if all cited excerpts can be tracked without guessing."""
    return repin_paths(page, {name: old_root / name for name in old},
                       {name: new_root / name for name in new}, old, new)


def repin_paths(page, previous, current, old, new):
    """Resolve citations even when the private checkouts live in different caches."""
    text = page.read_text()
    problems = []

    def update(match):
        repo, rev, name, first, last = match.groups()
        path = Path(name)
        if rev != old[repo] or path.is_absolute() or ".." in path.parts:
            problems.append(match[0])
            return match[0]
        roots = [previous[repo], current[repo]]
        files = [root / path for root in roots]
        if not all(f.is_file() and f.resolve().is_relative_to(root.resolve())
                   for f, root in zip(files, roots)):
            problems.append(match[0])
            return match[0]
        before, after = (file.read_text().splitlines() for file in files)
        found = new_span(before, after, int(first), int(last or first))
        if found is None:
            problems.append(match[0])
            return match[0]
        lo, hi = found
        tail = f"-L{hi}" if last else ""
        return f"https://github.com/emela-lang/{repo}/blob/{new[repo]}/{name}#L{lo}{tail}"

    updated = LINE_LINK.sub(update, text)
    if not problems:
        for repo, sha in old.items():
            updated = updated.replace(f"/{repo}/tree/{sha}", f"/{repo}/tree/{new[repo]}")
            updated = updated.replace(f"{repo} の {sha[:7]}", f"{repo} の {new[repo][:7]}")
        page.write_text(updated)
    return problems


def preview():
    """Prepare an isolated draft. No proof, source or pin in the current tree changes."""
    check_catalog()
    graph = json.loads((DOCS / "dependencies.json").read_text())
    require(graph["inputs"] == dependencies.hashes(), "outdated proof graph, run ./check --render")
    new = heads()
    parent = ROOT / ".scratch"
    parent.mkdir(exist_ok=True)
    target = Path(tempfile.mkdtemp(dir=parent, prefix="preview-"))
    for src in ROOT.iterdir():
        if src.name.startswith(".") or src.name == "dist":
            continue
        if src.is_dir():
            shutil.copytree(src, target / src.name, ignore=shutil.ignore_patterns("__pycache__"))
        elif src.is_file():
            shutil.copy2(src, target / src.name)
    shutil.copy2(ROOT / ".gitignore", target / ".gitignore")
    (target / "sources.json").write_text(json.dumps(new, indent=2) + "\n")
    print(f"Draft for review: {target}", flush=True)
    for name, sha in new.items():
        print(f"{name} {pins()[name]} -> {sha}")
        fetch(name, target / ".sources" / name, sha)
    # Save the impact report before translating. Even a rejected source shape
    # should leave reviewers the affected pair identifiers.
    spec, emela = target / ".sources/spec", target / ".sources/emela"
    old = json.loads((DOCS / "inputs.json").read_text())
    pairs = json.loads((DOCS / "catalog.json").read_text())["pairs"]
    candidate = review.inputs(spec, emela, sections(spec), tracked(emela, "crates"))
    note, changes, affected = review.report(old, candidate, pairs, pins(), new, graph["groups"])
    issues = repin_findings(target / "docs/FINDINGS.md", ROOT / ".sources", target / ".sources", pins(), new)
    if issues:
        note += "\n## 反例集で再確認する箇所\n\n"
        note += "該当箇所の本文が変わったか、移動先が一意に決まりません。反例集は旧版のままです。\n\n"
        note += "".join(f"- {url}\n" for url in issues)
        print("Review cited text in docs/FINDINGS.md before bundling.")
    (target / "REVIEW.md").write_text(note)
    print(f"Review {len(changes['sections'])} sections and {len(changes['implementation'])} files")
    print("Directly affected groups:", ", ".join(sorted(affected)) or "(none)")
    print("Also referenced by:", ", ".join(dependencies.downstream(graph["groups"], affected)) or "(none)")
    print(f"Additional tracked files changed: {len(changes['other'])}")
    print("Report:", target / "REVIEW.md", flush=True)
    # Do not execute any newly downloaded upstream compiler code here.
    subprocess.run([target / "check", "--render"], cwd=target, check=True)
    print("The draft has not been adopted. Review it before running ./check --full --main there.")
