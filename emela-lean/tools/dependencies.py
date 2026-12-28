"""Index references in Lean types and proof terms. Imports alone do not make a dependency."""
from hashlib import sha256
import json
from pathlib import Path
import re

from extract import ROOT, require

GENERATED = ("Extracted", "RangeRules", "Checker", "DigitRules", "InferenceRules", "LayoutRules", "CheckedRules", "SourceRules", "PositionRules", "DiagnosticRules")


def generated_definitions():
    locations = {}
    for module in GENERATED:
        path = ROOT / "Emela" / (module + ".lean")
        for line, text in enumerate(path.read_text().splitlines(), 1):
            m = re.match(r"^def ([A-Za-z0-9_']+)\b", text)
            if m:
                locations[f"Emela.{module}.{m[1]}"] = dict(path=str(path.relative_to(ROOT)), line=line)
    return locations


def traverse(edges, root, stops=()):
    # Cycle-safe traversal for constructors, recursors and auxiliary declarations.
    seen = {root}
    todo = list(edges[root])
    while todo:
        node = todo.pop()
        if node in seen:
            continue
        seen.add(node)
        if node not in stops:
            todo.extend(edges[node])
    seen.remove(root)
    return seen


def hashes():
    inputs = [ROOT / "Emela.lean", ROOT / "Audit.lean", ROOT / "docs/catalog.json",
              *sorted((ROOT / "Emela").glob("*.lean"))]
    return {str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest() for p in inputs}


def index(lean_graph, db):
    edges = dict(lean_graph)
    require(len(edges) == len(lean_graph), "duplicate declaration in Lean dependency data")
    names = set(db["theorems"])
    owners = {name: p["id"] for p in db["pairs"] for name in p["theorems"]}
    extracted = generated_definitions()
    require(names and names == set(owners), "incomplete declaration ownership")
    missing = (names | set(extracted) | {d for ds in edges.values() for d in ds}) - edges.keys()
    require(not missing, f"missing Lean declarations: {sorted(missing)[:6]}")
    facts = {}
    for name in sorted(names):
        use = traverse(edges, name, names) & names
        complete = traverse(edges, name)
        facts[name] = dict(uses=sorted(use), reaches=sorted(complete & names),
                           extracted=sorted(complete & extracted.keys()))
    groups = {}
    for p in db["pairs"]:
        dep = {owners[ref] for n in p["theorems"] for ref in facts[n]["uses"]} - {p["id"]}
        uses = {ref for n in p["theorems"] for ref in facts[n]["extracted"]}
        require("抽出" not in p["kind"] or uses, f"{p['id']}: no references to generated definitions")
        reaches = {owners[t] for n in p["theorems"] for t in facts[n]["reaches"]} - {p["id"]}
        groups[p["id"]] = dict(uses=sorted(dep), reaches=sorted(reaches), extracted=sorted(uses))
    for key, row in groups.items():
        row["usedBy"] = sorted(k for k, g in groups.items() if key in g["uses"])
    return dict(inputs=hashes(), theorems=facts, definitions=extracted, groups=groups)


def downstream(groups, direct):
    """Find potentially affected groups along actual theorem references."""
    direct = set(direct)
    require(direct <= groups.keys(), "unknown group in impact report")
    # Walk the declarations first. Two unrelated theorems in the same
    # group must not create a path between their respective users.
    return {key: sorted(direct.intersection(row["reaches"]))
            for key, row in sorted(groups.items()) if key not in direct and direct.intersection(row["reaches"])}


def markdown(data):
    def refs(keys):
        return " · ".join(f"[{key}](PAIRS.md#{key})" for key in keys) or "—"
    lines = ["# 証明の依存関係", "", "[検索画面](index.html) · [対応表](PAIRS.md) · [定理ごとの記録](dependencies.json)", "",
             "Lean の環境で宣言の型と本体の参照をたどった。次の登録定理に届くまでの補助宣言はまとめ、その定理の所属する組を表示する。"
             "抽出した定義は他の定理も経由して数えている。名前の参照は使用箇所を示し、仮定が十分かどうかは別途確認が必要になる。",
             "同じ組の中の参照は表から省いた。定義の共有だけの関係や Rust 側の呼出しは組間の矢印に含まない。", "",
             "`dependencies.json` の `uses` は最初に出会う登録定理、`reaches` はさらに先も含む参照先を表す。"
             "`--preview-main` では定理ごとの参照先をたどってから組にまとめる。", "",
             "| 対応 | 使っている組 | この組を使う組 | 参照する抽出定義の数 |", "|---|---|---|---:|"]
    for key, row in data["groups"].items():
        lines.append(f"| {refs([key])} | {refs(row['uses'])} | {refs(row['usedBy'])} | {len(row['extracted'])} |")
    return "\n".join(lines) + "\n"


def build(path, docs):
    db = json.loads((docs / "catalog.json").read_text())
    data = index(json.loads(Path(path).read_bytes()), db)
    paired = sum(bool(f["extracted"]) for f in data["theorems"].values())
    print(f"Lean references: {paired}/{len(data['theorems'])} registered theorems reach extracted definitions.")
    return {docs / "dependencies.json": json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            docs / "DEPENDENCIES.md": markdown(data)}
