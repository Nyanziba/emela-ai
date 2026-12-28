"""Content-based impact report for a proposed change to the two official pins."""
from hashlib import sha256
import re
import subprocess

import dependencies


def digest(data):
    return sha256(data).hexdigest()


def section_blocks(spec, sections):
    """Include lower-level subsections, just as tools/spec show does.
    Lines moving in the file do not by themselves mark a block as changed.
    """
    paths = sorted({s["path"] for s in sections.values()})
    blocks = {}
    for path in paths:
        lines = (spec / path).read_bytes().splitlines(keepends=True)
        levels, fenced = [], False
        for i, raw in enumerate(lines):
            if raw.startswith(b"```"):
                fenced = not fenced
            match = re.match(rb"^(#{1,6}) ", raw)
            if match and not fenced:
                levels.append((i, len(match[1])))
        end = {}
        stack = []
        for line, depth in levels + [(len(lines), 0)]:
            while stack and stack[-1][1] >= depth:
                end[stack.pop()[0]] = line
            stack.append((line, depth))
        for key, item in sections.items():
            if item["path"] == path:
                start = item["line"] - 1
                blocks[key] = digest(b"".join(lines[start:end[start]]))
    return dict(sorted(blocks.items()))


def tree(repo, prefix, exclude=()):
    """Keep file modes and object IDs for proposals, preambles and tools outside the compiler."""
    out = subprocess.check_output(["git", "-C", repo, "ls-tree", "-rz", "HEAD"], timeout=90)
    tracked = {}
    for entry in out.split(b"\0"):
        if not entry:
            continue
        meta, raw = entry.split(b"\t", 1)
        name = raw.decode()
        if name not in exclude:
            tracked[prefix + "/" + name] = meta.decode("ascii")
    return tracked


def inputs(spec, emela, sections, files):
    paths = set(files) | {"Cargo.toml", "Cargo.lock", "rust-toolchain.toml"}
    return {
        "sections": section_blocks(spec, sections),
        "implementation": {p: digest((emela / p).read_bytes()) for p in sorted(paths)},
        "other": {**tree(spec, "spec"), **tree(emela, "emela", paths)},
    }


def delta(before, after):
    return {k for k in before.keys() | after.keys() if before.get(k) != after.get(k)}


def impact(old, new, pairs):
    touched = {k: delta(old[k], new[k]) for k in ("sections", "implementation")}
    touched["other"] = delta(old.get("other", {}), new.get("other", {}))
    affected = {}
    for pair in pairs:
        secs = touched["sections"].intersection(pair["sections"])
        files = touched["implementation"].intersection(r["path"] for r in pair["implementation"])
        if pair["id"] == "process-parens" and "Cargo.toml" in touched["implementation"]:
            files.add("Cargo.toml")
        if files or secs:
            affected[pair["id"]] = (sorted(secs), sorted(files))
    return touched, affected


def report(old, new, pairs, pins, heads, groups):
    changed, affected = impact(old, new, pairs)
    lines = ["# main の更新候補", ""]
    for repo in ("spec", "emela"):
        lines += [f"- {repo}  `{pins[repo]}` → `{heads[repo]}`"]
    lines += ["", f"既存の対応のうち {len(affected)} 件で、直接参照する節または実装ファイルに差がある。",
              "節は子見出しを含め、実装はファイル単位で比較した。行番号の移動だけでは節の変更には数えない。", "",
              "| 対応 | 変更された節 | 変更された実装 |", "|---|---|---|"]
    for key, (secs, files) in sorted(affected.items()):
        lines.append(f"| [{key}](docs/PAIRS.md#{key}) | {', '.join(secs)} | {', '.join(files)} |")
    downstream = dependencies.downstream(groups, affected)
    lines += ["", f"## 変更箇所に対応する定理を参照する組 {len(downstream)} 件", "",
              "更新前の Lean の型と証明をたどり、直接変更のない組を挙げた。共通の定義を使うだけの組、"
              "Rust の呼出し関係、テストへの波及は別途確認が必要になる。", ""]
    for key, upstream in downstream.items():
        lines.append(f"- [{key}](docs/PAIRS.md#{key}) ← " + ", ".join(upstream))
    lines += ["", "仕様ファイル全体と提案、ツール、エディター拡張などの差分は末尾に載せた。"
              "節外の変更も含めて確認できるように、ここには仕様の本文とそのミラーも含めている。"]
    for kind, label in [("sections", "仕様の節"), ("implementation", "実装・テスト・ビルド入力"),
                        ("other", "仕様ファイル全体とその他の追跡ファイル")]:
        lines += ["", f"## {label}の差分 {len(changed[kind])} 件", ""]
        for name in sorted(changed[kind]):
            state = "追加" if name not in old[kind] else "削除" if name not in new[kind] else "変更"
            lines.append(f"- {state}　`{name}`")
    return "\n".join(lines) + "\n", changed, affected
