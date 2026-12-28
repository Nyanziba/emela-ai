"""Build the reviewable coverage ledger from git-tracked files and named Lean declarations."""
from collections import Counter, defaultdict
import json
import re
import subprocess
from urllib.parse import quote

from extract import ROOT, EMELA, SPEC, require, generate
from pairs import CLAIMS
import review
import intervals
import digits
import inference
import layout
import checked
import rawlex
import positions
import diagnostic_codes
import checker
import report
import dependencies
import evidence

PIN_FILE = ROOT / "sources.json"
DOCS = ROOT / "docs"
SOURCE_ROOTS = {"src", "lib", "wit", "data", "build.rs"}
CATEGORIES = {
    "syntax": "字句・構文・診断", "resolve": "モジュール・名前解決", "types": "型・効果・網羅性",
    "core": "中間表現・最適化・同梱ライブラリ", "lir": "低水準の中間表現・所有権",
    "codegen-js": "JavaScript出力・ランタイム", "codegen-wasm": "WASM出力・ランタイム",
    "codegen-c": "C出力・ランタイム", "driver": "ビルド・診断・実行制御", "cli": "コマンドライン",
    "pome": "パッケージ管理", "fmt": "整形", "lsp": "言語サーバー", "playground": "ブラウザ向けAPI",
}


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True, timeout=90)


def tracked(repo, subdir):
    return sorted(p for p in git(repo, "ls-files", "-z", "--", subdir).split("\0") if p)


def web(repo, rev, path, line=None):
    suffix = f"#L{line}" if line else ""
    return f"https://github.com/emela-lang/{repo}/blob/{rev}/{quote(path)}{suffix}"


def of_kind(path, title, name):
    if path == "spec/history.md" or "(removed)" in title:
        return "履歴・廃止"
    if path == "spec/open-questions.md":
        return "未決事項"
    if "Informative:" in title:
        return "参考"
    return "対象"


def sections(spec=SPEC):
    """Follow tools/spec/src/sections.emel. Full mode checks against the official index."""
    result = {}
    for path in tracked(spec, "spec"):
        if not path.endswith(".md"):
            continue
        inside = False
        for number, line in enumerate((spec / path).read_text().splitlines(), 1):
            if line.startswith("```"):
                inside = not inside
            if inside:
                continue
            m = re.fullmatch(r"#{1,4} (.*?)\s*`\[([a-z0-9.-]+)\]`\s*", line)
            if not m:
                continue
            title, name = m.groups()
            require(name not in result, "duplicate section " + name)
            result[name] = dict(path=path, line=number, title=title, kind=of_kind(path, title, name))
    require(result, "missing spec index")
    return result


def theorem_sources():
    # Project convention: one Emela.<stem> namespace per theorem file.
    found, imports = {}, []
    for path in sorted((ROOT / "Emela").rglob("*.lean")):
        require(path.parent == ROOT / "Emela", f"register nested module {path}")
        imports.append("import Emela." + path.stem)
        lines = path.read_text().splitlines()
        for number, line in enumerate(lines, 1):
            m = re.match(r"^theorem\s+([a-zA-Z0-9_']+)(?:\s|$)", line)
            if not m:
                continue
            name = f"Emela.{path.stem}.{m[1]}"
            require(name not in found, f"duplicate theorem {name}")
            found[name] = dict(path=str(path.relative_to(ROOT)), line=number)
    require(found, "no Lean theorems")
    return found, "\n".join(imports) + "\n"


def bindings(secs, files, proofs):
    entries, by_file, by_section = [], defaultdict(set), defaultdict(set)
    used, ids = set(), set()
    for c in CLAIMS:
        require(c.key not in ids and re.fullmatch(r"[a-z0-9-]+", c.key), "bad key " + c.key)
        ids.add(c.key)
        prefix = f"Emela.{c.module}."
        names = ([n for n in proofs if n.startswith(prefix)] if c.theorems == "*" else
                 [prefix + n for n in c.theorems.split()])
        require(names and c.sources and c.sections, "empty pair " + c.key)
        for name in names:
            require(name in proofs, "missing theorem " + name)
            require(name not in used, "two owners for " + name)
            used.add(name)
        anchors = []
        for path, needle in c.sources:
            require(path in files, f"{c.key}: missing file {path}")
            lines = (EMELA / path).read_text().splitlines()
            locs = [i for i, text in enumerate(lines, 1) if needle in text]
            require(len(locs) == 1, f"{c.key}: {path} anchor {needle!r} occurs at {locs}")
            anchors.append(dict(path=path, line=locs[0], anchor=needle))
            by_file[path].add(c.key)
        for section in c.sections.split():
            require(section in secs, f"{c.key}: missing specification [{section}]")
            require(secs[section]["kind"] == "対象", f"{c.key}: status of [{section}] changed")
            by_section[section].add(c.key)
        entries.append(dict(id=c.key, kind=c.kind, goal=c.goal, sections=c.sections.split(),
                            implementation=anchors, theorems=names, scope=c.scope))
    require(used == set(proofs), f"unpaired theorems: {sorted(set(proofs) - used)}")
    return entries, by_file, by_section


def links(ids):
    return " · ".join(f"[{x}](PAIRS.md#{x})" for x in sorted(ids)) or "未着手"


def pairs_md(entries, proofs, secs, pins, checks):
    out = ["# 仕様、実装、Lean定理の対応", "",
           "[検索画面](index.html) · [全節](SPEC.md) · [全クレート](COMPILER.md) · [検査方法](../README.md)", "",
           "各行は限定した主張を示す。節やファイル全体の適合を認定するものではない。",
           "「抽出」は固定したソースの一部を変換したもの。「モデル」は人が規則を写したもの。どちらも前提と範囲を各項に記した。",
           "", "| 対応 | 根拠 | 証明する性質 |", "|---|---|---|"]
    for entry in entries:
        k = entry["id"]
        out.append(f"| [{k}](#{k}) | {entry['kind']} | {entry['goal']} |")
    for entry in entries:
        out += ["", f"## {entry['id']}", "", f"**{entry['goal']}**　{entry['kind']}", "",
                entry["scope"], "", "### 仕様", ""]
        for sec in entry["sections"]:
            s = secs[sec]
            u = web("spec", pins["spec"], s["path"], s["line"])
            out.append(f"- [`[{sec}]`]({u})　{s['title']}")
        out += ["", "### 実装", ""]
        for ref in entry["implementation"]:
            path, line = ref["path"], ref["line"]
            url = web("emela", pins["emela"], path, line)
            out.append(f"- [`{path}:{line}`]({url})")
        out += ["", "### 定理", ""]
        for name in entry["theorems"]:
            s = proofs[name]
            out.append(f"- [`{name}`](../{s['path']}#L{s['line']})")
        out += ["", "### 実装との照合", ""]
        if not entry["checks"]:
            out.append("この対応に個別の実行テストは未登録。")
        for test in entry["checks"]:
            check = checks[test]
            refs = " · ".join(f"[`{s['path']}`](../{s['path']}#L{s['line']})" for s in check["sources"])
            out.append(f"- {check['text']} {refs}")
    return "\n".join(out) + "\n"


def spec_md(secs, bindings, rev):
    counts = Counter(s["kind"] for s in secs.values())
    available = counts["対象"]
    out = ["# 仕様の全節", "", "[証明一覧](PAIRS.md) · [コンパイラ](COMPILER.md)", "",
           f"公式索引 {len(secs)} 件。履歴・廃止 {counts['履歴・廃止']} 件、未決事項 {counts['未決事項']} 件、"
           f"参考見出し {counts['参考']} 件を分けた。残る {available} 件のうち {len(bindings)} 件に部分的な対応があり、"
           f"{available-len(bindings)} 件にはまだ対応がない。節内に混在する参考段落や実装依存の選択は個別に読む必要がある。",
           "", "親節への自動的な繰り上げはしない。本文中の要件のうち、証明した部分はリンク先の主張と前提に限る。"]
    prev = ""
    for key, row in secs.items():
        path = row["path"]
        if path != prev:
            out += ["", f"## {path}", "", "| 節 | 見出し | 対応 |", "|---|---|---|"]
            prev = path
        url = web("spec", rev, path, row["line"])
        title = row["title"].replace("|", "\\|")
        state = row["kind"] if row["kind"] != "対象" else links(bindings.get(key, []))
        out.append(f"| [`[{key}]`]({url}) | {title} | {state} |")
    return "\n".join(out) + "\n"


def compiler_index(files, paired, secs, rev):
    by_crate, totals, refs = defaultdict(list), Counter(), {}
    rows = ["path\trole\tpairs\texplicit_section_mentions"]
    for path in files:
        parts = path.split("/")
        crate = parts[1]
        totals[crate] += 1
        if parts[2] in SOURCE_ROOTS:
            role = "source"
            by_crate[crate].append(path)
        elif parts[2] in {"tests", "test_data", "proptest-regressions", "smoke.mjs"}:
            role = "test"
        else:
            role = "other"
        text = (EMELA / path).read_bytes().decode("utf-8", errors="replace") if role == "source" else ""
        refs[path] = sorted(set(re.findall(r"\[([a-z][a-z0-9.-]*)\]", text)).intersection(secs))
        rows.append("\t".join([path, role, " ".join(sorted(paired.get(path, []))), " ".join(refs[path])]))
    count = sum(map(len, by_crate.values()))
    out = ["# コンパイラと同梱ライブラリ", "", "[仕様](SPEC.md) · [証明一覧](PAIRS.md) · [全ファイルTSV](files.tsv)", "",
           f"`crates/` 配下の追跡ファイル {len(files)} 件を調査。{len(totals)} クレートのうち "
           f"`src`、`lib`、`wit`、`data`、`build.rs` の {count} 件を実装側の一覧に載せた。",
           f"実装の {len(paired)} ファイルに対応を付けた。リンクの有無はファイル全体の証明の可否を示さない。",
           "仕様名への言及は検索の手がかりに限る。テストやメタデータもTSVに収録した。", "",
           "| クレート | 担当 | 実装ファイル | 対応あり | 全ファイル |", "|---|---|---:|---:|---:|"]
    for crate in sorted(totals):
        key = crate.removeprefix("emela-")
        ps = by_crate[crate]
        out.append(f"| [{crate}](#{crate}) | {CATEGORIES.get(key, '要分類')} | {len(ps)} | "
                   f"{sum(p in paired for p in ps)} | {totals[crate]} |")
    for crate in sorted(totals):
        out += ["", f"## {crate}", "", "| 実装 | 対応 | 本文に現れる仕様名 |", "|---|---|---|"]
        for path in by_crate[crate]:
            name = path.split("/", 2)[2].replace("|", "\\|")
            mentions = " ".join(f"`{k}`" for k in refs[path])
            out.append(f"| [`{name}`]({web('emela', rev, path)}) | {links(paired.get(path, []))} | {mentions} |")
    return "\n".join(out) + "\n", "\n".join(rows) + "\n"


def diagnostic_md(rows, pins):
    registered = sum(bool(row["bindings"]) for row in rows.values())
    retired = sum(row["retired"] for row in rows.values())
    out = ["# 診断番号からたどる", "", "[番号表の定理](PAIRS.md#diagnostic-codes) · [確認した差](FINDINGS.md)",
           "", f"付録 A の {len(rows)} 件中、{registered} 件が構文解析の `DiagnosticCode` または"
           f"ドライバの `code` に現れる。廃止番号は {retired} 件。番号の重複登録もすべて掲載した。",
           "", "表にある番号も、実際にどの経路で出るかは別途検証が必要。例の欄は対応する主張や"
           "テストがある場合の入口で、番号の全用途を扱ってはいない。番号を選ぶと固定版の仕様が開く。",
           "", "| 仕様の番号 | 2表の登録名 | 関連する例 |", "|---|---|---|"]
    for code, row in rows.items():
        url = web("spec", pins["spec"], diagnostic_codes.SPEC_FILE, row["line"])
        symbols = [f"[`{b['name']}`]({web('emela', pins['emela'], b['path'], b['line'])})" for b in row["bindings"]]
        status = " · ".join(symbols) or ("廃止" if row["retired"] else "2表に未登録")
        examples = [p for p in row["pairs"] if p != "diagnostic-codes"]
        note = row["note"] + ("　" + links(examples) if examples else "")
        out.append(f"| [`{code}`]({url}) | {status} | {note} |")
    return "\n".join(out) + "\n"


def publications():
    pins = json.loads(PIN_FILE.read_text())
    secs = sections()
    files = tracked(EMELA, "crates")
    proofs, imports = theorem_sources()
    entries, by_file, by_section = bindings(secs, set(files), proofs)
    comp, tsv = compiler_index(files, by_file, secs, pins["emela"])
    checks = evidence.attach(entries)
    diagnostics = diagnostic_codes.index({p["id"] for p in entries})
    data = dict(sources=pins, pairs=entries, theorems=proofs, sections=secs, checks=checks,
                diagnostics=diagnostics)
    tree = review.inputs(SPEC, EMELA, secs, files)
    print(f"catalog: {len(secs)} sections, {len(files)} files, {len(entries)} groups, "
          f"{len(proofs)} theorems, {len(by_section)} section links, {len(by_file)} files linked")
    return {ROOT / "Emela.lean": imports, ROOT / "Emela/Extracted.lean": generate(),
            ROOT / "Emela/RangeRules.lean": intervals.generate(),
            ROOT / "Emela/DigitRules.lean": digits.generate(),
            ROOT / "Emela/Checker.lean": checker.generate(),
            ROOT / "Emela/InferenceRules.lean": inference.generate(),
            ROOT / "Emela/LayoutRules.lean": layout.generate(),
            ROOT / "Emela/CheckedRules.lean": checked.generate(),
            ROOT / "Emela/SourceRules.lean": rawlex.generate(),
            ROOT / "Emela/PositionRules.lean": positions.generate(),
            ROOT / "Emela/DiagnosticRules.lean": diagnostic_codes.generate(),
            DOCS / "theorems.txt": "\n".join(sorted(proofs)) + "\n",
            DOCS / "PAIRS.md": pairs_md(entries, proofs, secs, pins, checks),
            DOCS / "SPEC.md": spec_md(secs, by_section, pins["spec"]),
            DOCS / "DIAGNOSTICS.md": diagnostic_md(diagnostics, pins),
            DOCS / "COMPILER.md": comp, DOCS / "files.tsv": tsv,
            DOCS / "EMELA-LICENSE.txt": (EMELA / "LICENSE").read_text(),
            DOCS / "inputs.json": json.dumps(tree, ensure_ascii=False, indent=2) + "\n",
            DOCS / "catalog.json": json.dumps(data, ensure_ascii=False, indent=2) + "\n"}


def check_catalog(write=False):
    verify_outputs(publications(), write)


def check_proof_docs(edge_path, write=False, offline=False):
    outputs = dependencies.build(edge_path, DOCS)
    if not offline:
        data = json.loads((DOCS / "catalog.json").read_text())
        data["graph"] = json.loads(outputs[DOCS / "dependencies.json"])
        outputs[DOCS / "index.html"] = report.render(data, (DOCS / "files.tsv").read_text())
    verify_outputs(outputs, write)


def verify_outputs(outputs, write):
    drift = [p for p, content in outputs.items() if not p.is_file() or p.read_bytes() != content.encode()]
    if write:
        DOCS.mkdir(exist_ok=True)
        for p in drift:
            p.write_text(outputs[p], encoding="utf-8")
            print("updated", p.relative_to(ROOT))
    else:
        require(not drift, "stale files: " + ", ".join(str(p.relative_to(ROOT)) for p in drift) +
                " (review upstream and mappings before running ./check --render)")


if __name__ == "__main__":
    check_catalog()
