"""Inspect both official main branches and verify a selected Emela snapshot."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import catalog
import progress
import version_checks as checks

ROOT = catalog.ROOT
LEAN = ROOT / "emela-lean"
CACHE = ROOT / "target/upstream"
FIRST_RELEASE = "v0.29.3"
TAG = re.compile(r"v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")
SHA = re.compile("[a-f0-9]{40}")


def version(tag):
    m = TAG.fullmatch(tag)
    if not m:
        raise ValueError(f"Expected vMAJOR.MINOR.PATCH, got {tag!r}")
    return tuple(map(int, m.groups()))


def remote_refs(name):
    url = f"https://github.com/emela-lang/{name}.git"
    args = ["git", "ls-remote", "--exit-code", url, "refs/heads/main"]
    if name == "emela":
        args.append("refs/tags/v*")
    refs = {}
    for line in catalog.output(args).splitlines():
        sha, ref = line.split()
        if ref in refs or not SHA.fullmatch(sha):
            raise ValueError(f"Invalid {name} reference {ref!r}")
        refs[ref] = sha
    if "refs/heads/main" not in refs:
        raise ValueError(f"Missing {name}/main")
    return refs


def release_pages():
    page = 1
    while True:
        url = f"https://api.github.com/repos/emela-lang/emela/releases?per_page=100&page={page}"
        request = Request(
            url, headers={"Accept": "application/vnd.github+json", "User-Agent": "emela-ai-upstream"}
        )
        with urlopen(request, timeout=40) as response:
            rows = json.load(response)
        if not isinstance(rows, list):
            raise TypeError("Expected an array from the public Releases API")
        yield from rows
        if len(rows) < 100:
            return
        page += 1


def stable_releases(rows, refs):
    releases = {}
    for row in rows:
        tag = row["tag_name"]
        if row["draft"] or row["prerelease"] or not row["published_at"] or not TAG.fullmatch(tag):
            continue
        if version(tag) < version(FIRST_RELEASE):
            continue
        ref = "refs/tags/" + tag
        if tag in releases or ref not in refs:
            raise ValueError(f"Missing or duplicate release ref for {tag}")
        releases[tag] = {
            "tag": tag,
            "id": row["id"],
            "published_at": row["published_at"],
            "tag_object": refs[ref],
            "emela": refs.get(ref + "^{}", refs[ref]),
        }
    if FIRST_RELEASE not in releases:
        raise ValueError(f"Missing starting release {FIRST_RELEASE}. Check the public release list.")
    return dict(sorted(releases.items(), key=lambda item: version(item[0])))


def discover():
    # A temporary DNS failure at the final read should not discard a long verification.
    for attempt in range(3):
        try:
            refs = remote_refs("emela")
            heads = {"emela": refs["refs/heads/main"], "spec": remote_refs("spec")["refs/heads/main"]}
            return heads, stable_releases(release_pages(), refs)
        except (RuntimeError, URLError, TimeoutError, ConnectionError) as err:
            if attempt == 2 or (isinstance(err, HTTPError) and err.code < 500):
                raise
            print(f"Retrying upstream lookup: {err}", file=sys.stderr)
            time.sleep(2**attempt)


def inspect_sources(emela, spec=None):
    CACHE.mkdir(parents=True, exist_ok=True)
    args = [sys.executable, "-B", LEAN / "tools/changes.py", "--cache", CACHE, "--emela", emela]
    if spec:
        args.extend(["--spec", spec])
    # Each project has a different catalog.py. Run the companion in its own interpreter.
    return json.loads(catalog.output(args, timeout=360))


def queue(releases, records):
    recorded = {}
    for record in records:
        release = record["release"]
        if release:
            tag = release["tag"]
            if releases.get(tag) != release:
                raise ValueError(
                    f"Release {tag} disappeared or changed. Keep its history and review the ref."
                )
            recorded[tag] = release
    return [tag for tag in releases if tag not in recorded]


def rechecks(releases, records):
    """An older verified release stays archived even after local model changes."""
    if not records:
        return []
    inputs = checks.inputs()
    method = checks.assessment_inputs()
    outdated, current = set(), set()
    for record in records:
        if record["release"] is None:
            continue
        tag = record["release"]["tag"]
        if (
            record["assessment_inputs"] == method
            and {m: model["inputs"] for m, model in record["models"].items()} == inputs
        ):
            current.add(tag)
        else:
            outdated.add(tag)
    return [tag for tag in releases if tag in outdated - current]


def summary(report, pending, stale):
    impact = report["impact"]
    changed = impact["changed"]
    return {
        "base": report["base"],
        "main": report["sources"],
        "mirror_differences": report["mirror"]["different"],
        "changed": {k: len(v) for k, v in changed.items()},
        "direct": list(impact["direct"]),
        "dependent": list(impact["dependent"]),
        "new_work": {
            "sections": impact["unpaired_changed_sections"],
            "sources": impact["unpaired_changed_sources"],
        },
        "pending_releases": pending,
        "recheck_releases": stale,
        "report": "target/upstream/REVIEW.md",
    }


def review_text(report, releases, pending, stale):
    d = report["impact"]
    lines = [
        "# 公式 main の変更と正式版の検査待ち",
        "",
        (
            "本文の変更は仕様の節単位、実装はファイル単位で比較します。"
            "Lean の依存は以前の証明からたどります。対応がある節にも未証明の規則が残ります。"
        ),
        "",
    ]
    for name, sha in report["sources"].items():
        base = report["base"][name]
        link = f"https://github.com/emela-lang/{name}/compare/{base}...{sha}"
        lines.append(f"- [{name} {base[:10]} → {sha[:10]}]({link})")
    lines += ["", "## 正式版", ""]
    for tag, item in reversed(releases.items()):
        state = f"未検証　`./update --verify {tag}`" if tag in pending else "履歴あり"
        if tag in stale:
            state = f"以前の構成で検証済み。今の構成で再確認するには `./update --verify {tag}`"
        lines.append(f"- {tag}　`{item['emela']}`　{state}")
    if report["mirror"]["different"]:
        lines += ["", "同梱仕様に差があります。対応の採用を保留してください。"]
    for label, values in [
        ("同梱仕様との差", report["mirror"]["different"]),
        (
            "直接確認が必要な組",
            [f"{key}  {' '.join(v['sections'] + v['files'])}" for key, v in d["direct"].items()],
        ),
        ("その定理を参照する組", [f"{k} ← {' '.join(v)}" for k, v in d["dependent"].items()]),
        ("変更された未対応の節", d["unpaired_changed_sections"]),
        ("変更された未対応の実装", d["unpaired_changed_sources"]),
        ("削除された節", d["removed_sections"]),
        ("削除されたファイル", d["removed_files"]),
        ("変更した節", d["changed"]["sections"]),
        ("変更した実装・テスト", d["changed"]["implementation"]),
        ("変更したその他のファイル", d["changed"]["other"]),
        ("直接の対応がない対象節", d["unpaired_sections"]),
        ("直接の対応がない実装", d["unpaired_sources"]),
    ]:
        lines += ["", f"## {label}（{len(values)}）", ""]
        lines.extend(f"- `{value}`" for value in values)
    return "\n".join(lines) + "\n"


def review_identity(report, observed):
    """Bind the exact diff and observation time, independent of local paths and the release queue."""
    raw = json.dumps([observed, report], sort_keys=True, separators=(",", ":")).encode()
    return {"observed_utc": observed, "review_sha256": checks.digest(raw)}


def read_review(path):
    """Accept the compact scan or the full report. Recompute the actual diff before use."""
    saved = catalog.read_json(path)
    if not isinstance(saved, dict) or saved.get("base") != catalog.read_json(LEAN / "sources.json"):
        raise ValueError("Saved review has a different baseline. Run ./update --json again.")
    observed = saved.get("observed_utc")
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    if not isinstance(observed, str) or datetime.strptime(observed, fmt).strftime(fmt) != observed:
        raise ValueError("Expected a timestamp from ./update --json")
    if "sources" in saved:
        report = {k: saved[k] for k in ("base", "sources", "mirror", "impact")}
        identity = review_identity(report, observed)
        if identity["review_sha256"] != saved.get("review_sha256"):
            raise ValueError("Saved review contents changed")
        saved = {**summary(report, [], []), **identity}
    heads = saved.get("main")
    if (
        not isinstance(heads, dict)
        or set(heads) != {"emela", "spec"}
        or not all(isinstance(s, str) and SHA.fullmatch(s) for s in heads.values())
    ):
        raise ValueError("Invalid official revisions in saved review")
    return saved


def scan(heads, releases, pending, stale, compact, observed, saved=None):
    report = inspect_sources(**heads)
    del report["paths"]
    identity = review_identity(report, observed)
    data = {**summary(report, pending, stale), **identity}
    if saved is not None:
        # Release status can advance independently. Never reuse saved release data or local paths.
        fields = data.keys() - {"pending_releases", "recheck_releases", "report"}
        if any(saved.get(k) != data[k] for k in fields):
            raise ValueError(
                "Saved review does not match the recomputed diff. Run ./update --json again."
            )
    catalog.write_json(
        CACHE / "review.json",
        {**report, **identity, "releases": releases, "pending": pending, "recheck": stale},
    )
    (CACHE / "REVIEW.md").write_text(review_text(report, releases, pending, stale), encoding="utf-8")
    if compact:
        print(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    else:
        print(
            "  ".join(f"{name} {report['base'][name][:10]} → {sha[:10]}" for name, sha in heads.items())
        )
        delta, work = data["changed"], data["new_work"]
        print(
            f"仕様 {delta['sections']} 節、実装・テスト {delta['implementation']} ファイルに差。"
            f"直接 {len(data['direct'])} 組、依存 {len(data['dependent'])} 組を確認。"
        )
        print(f"変更された未対応箇所は {len(work['sections'])} 節、{len(work['sources'])} 実装。")
        print(f"正式版は {next(reversed(releases))} まで取得。未検証 {len(pending)} 件。")
        for tag in pending:
            print(f"  ./update --verify {tag}")
        if stale:
            print(f"以前の構成でのみ検証済み　{', '.join(stale)}")
        print(data["report"])
        if data["mirror_differences"]:
            print("同梱仕様と公式仕様に差があります。", file=sys.stderr)
        elif heads != report["base"] and saved is None:
            print("  ./update --prepare")
    return report


def verify(target, heads, releases, args):
    release = None
    if target in {"main", "pinned"}:
        selected = catalog.read_json(LEAN / "sources.json")
        if target == "main" and selected != heads:
            raise ValueError(
                "main moved. Run ./update --prepare or replay the reviewed pair with --verify pinned."
            )
    else:
        version(target)
        release = releases.get(target)
        if not release:
            raise ValueError(f"{target} is not a tracked, published stable release")
        selected = {"emela": release["emela"]}

    info = inspect_sources(**selected)
    if info["mirror"]["different"]:
        raise ValueError("The chosen spec and the compiler mirror differ, review before pairing.")
    record = checks.verify(info, release, args.answers, args.measure, args.port)
    after, current = discover()
    if release and current.get(target) != release:
        raise ValueError(f"{target} moved during verification. No new history entry.")
    if after != info["sources"] and not release:
        print("The official branches advanced. Recording only the tested snapshot.", file=sys.stderr)
    checks.confirm(record)
    path = checks.save(record)
    print(f"検証記録 {path.relative_to(ROOT)}")
    if after != heads or current != releases:
        print("Upstream moved during verification. Run ./update to review the next changes.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="check published history offline")
    mode.add_argument(
        "--progress", action="store_true", help="compare theorem names with the previous reviewed commit"
    )
    mode.add_argument("--prepare", action="store_true", help="create an isolated candidate for main")
    mode.add_argument(
        "--verify", metavar="TAG|main|pinned", help="build, recheck and append successful evidence"
    )
    parser.add_argument("--json", action="store_true", help="compact scan output for tools")
    parser.add_argument(
        "--from-review",
        type=Path,
        metavar="FILE",
        help="with --prepare, use a saved ./update --json scan or target/upstream/review.json",
    )
    parser.add_argument(
        "--answers",
        type=Path,
        action="append",
        default=[],
        help="replay an updates-suite answer log (repeatable)",
    )
    parser.add_argument(
        "--measure",
        action="store_true",
        help="measure vocabulary and typed modes including example-plan locally",
    )
    parser.add_argument("--port", type=int, default=11434, help="local Ollama port for --measure")
    args = parser.parse_args()
    if args.from_review and not args.prepare:
        parser.error("--from-review requires --prepare")
    if args.json and (args.prepare or args.verify or args.check or args.progress):
        parser.error("--json is for scans")
    if (args.answers or args.measure) and not args.verify:
        parser.error("use --answers or --measure with --verify")
    if args.measure and args.answers:
        parser.error("choose --measure or --answers")
    if not 1 <= args.port <= 65535:
        parser.error("invalid port")
    if args.check:
        checks.check_history()
        return 0
    if args.progress:
        print(progress.report(), end="")
        return 0
    saved = read_review(args.from_review) if args.from_review else None
    heads, releases = discover()
    observed = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    records = checks.records()
    pending = queue(releases, records)
    if args.verify:
        verify(args.verify, heads, releases, args)
        return 0
    if saved is not None:
        if heads != saved["main"]:
            print("Official main moved. Preparing only the pair in the saved scan.", file=sys.stderr)
        heads, observed = saved["main"], saved["observed_utc"]
    report = scan(heads, releases, pending, rechecks(releases, records), args.json, observed, saved)
    if report["mirror"]["different"]:
        return 2
    if args.prepare:
        if heads == report["base"]:
            print("The reviewed pair is already current.")
        else:
            checks.prepare(
                report,
                next(reversed(releases.values())),
                observed,
            )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, subprocess.SubprocessError) as err:
        print(f"update: {err}", file=sys.stderr)
        sys.exit(1)
