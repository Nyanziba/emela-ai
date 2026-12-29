"""Export checked source, section and theorem links from the two bundled Pomes."""

from __future__ import annotations

import argparse
from pathlib import Path

import catalog
import evidence
import verify

LINKS = {
    "api.list": ("library/api.md", 29),
    "api.string": ("library/api.md", 106),
    "api.std.array": ("library/api.md", 403),
    "api.std.map": ("library/api.md", 439),
    "api.std.set": ("library/api.md", 466),
    "api.std.dynamic": ("library/api.md", 487),
    "api.std.json": ("library/api.md", 562),
    "target.number": ("targets/16-targets.md", 11),
}


def check_pins(main=False, spec=None):
    pins = catalog.read_json(catalog.ROOT / "docs/upstream.json")
    for p in catalog.select():
        if evidence.contract(p)["spec"] != pins["spec"]:
            raise ValueError(f"{p.name}: unexpected spec revision")
    if spec is not None:
        root = Path(spec).resolve()
        for key, (path, line) in LINKS.items():
            data = catalog.output(["git", "show", f"{pins['spec']}:spec/{path}"], root)
            if f"[{key}]" not in data.splitlines()[line - 1]:
                raise ValueError(f"Update section anchor for {key}")
        print(f"Checked {len(LINKS)} section anchors on {pins['spec'][:7]}")
    if main:
        for repo in ("spec", "emela"):
            tip = catalog.output(
                [
                    "git",
                    "ls-remote",
                    "--exit-code",
                    f"https://github.com/emela-lang/{repo}.git",
                    "refs/heads/main",
                ]
            ).split()[0]
            if tip != pins[repo]:
                raise ValueError(
                    f"{repo} main changed: {pins[repo]} -> {tip}. Review before repinning."
                )
            print(f"{repo} main {tip}")
    return pins


def section(rev, key):
    path, line = LINKS[key]
    return f"https://github.com/emela-lang/spec/blob/{rev}/spec/{path}#L{line}"


def location(source):
    name, line = source.rsplit(":", 1)
    if not (catalog.ROOT / name).is_file() or not line.isdigit():
        raise ValueError(f"Invalid source {source}")
    return f"../{name}#L{line}"


def full_run(project, run, cases):
    """Three backend names alone do not establish a full comparison."""
    if not isinstance(run, dict) or run.get("fresh") is not True:
        return False
    targets = run.get("targets")
    tests = run.get("tests")
    if (
        not isinstance(targets, list)
        or len(targets) != len(evidence.BACKENDS)
        or not all(t in targets for t in evidence.BACKENDS)
        or not isinstance(tests, dict)
        or set(tests) != set(evidence.BACKENDS)
        or any(type(n) is not int or n <= 0 for n in tests.values())
    ):
        return False
    return recorded_faults(project, run.get("counterexamples"), cases)


def recorded_faults(project, faults, cases):
    """Check the reported differences against the bundled mutation list."""
    if not isinstance(faults, dict) or faults.keys() != cases.keys():
        return False
    found = []
    for name, rows in faults.items():
        if not isinstance(rows, list) or not rows:
            return False
        for row in rows:
            if (
                not isinstance(row, dict)
                or row.get("target") != "js"
                or not all(
                    isinstance(row.get(k), str)
                    for k in ("input", "before", "after", "expected", "actual")
                )
                or not row["input"]
                or row["expected"] == row["actual"]
                or row["before"] == row["after"]
            ):
                return False
            found.append((name, row["before"], row["after"]))
    if project.root == verify.CONSUMER:
        return len(found) == 1 and found[0][0] == "read_row"
    return sorted(found) == sorted(verify.FAULTS[project.root.name])


def verified(p):
    state = catalog.read_json(p.verification / "results.json")
    if not evidence.bound(p) or evidence.snapshot(p) != state["fingerprint"]:
        raise ValueError(f"{p.module} changed. Recheck before exporting.")
    cases = evidence.contract(p)["cases"]
    if state.get("cases") != cases:
        raise ValueError(f"{p.module}: incomplete case coverage")
    if not isinstance(state.get("runs"), dict) or not state["runs"]:
        raise ValueError(f"{p.module}: missing verification runs")
    full = [v for v, run in state["runs"].items() if full_run(p, run, cases)]
    if not full:
        raise ValueError(f"{p.module}: run ./check --fresh --mutations --record first")
    return state, full


def items():
    for p in catalog.select():
        cfg = evidence.contract(p)
        state, full = verified(p)
        for name, card in catalog.read_cards(p.cards_file).items():
            if not card.get("proofs"):
                continue
            detail = evidence.describe(p, full[0], name, card, True)
            relative = name.removeprefix(p.module + ".")
            for v in full:
                if state["runs"][v]["counterexamples"].get(relative) != detail["counterexamples"]:
                    raise ValueError(f"{v}: different counterexample for {name}")
            if not detail["counterexamples"]:
                raise ValueError(f"{name}: no recorded counterexample")
            yield {
                "name": name,
                "module": p.module,
                "revision": cfg["spec"],
                "note": card["note"],
                "example": card["example"],
                "boundary": " → ".join(card["failure"]) if card.get("failure") else card["edge"],
                "links": {k: section(cfg["spec"], k) for k in detail["based_on"]},
                "source": detail["source"],
                "proofs": detail["theorems"],
                "scope": detail["scope"],
                "cases": detail["compared"],
                "counterexamples": detail["counterexamples"],
                "versions": full,
            }


def cell(text):
    return text.replace("|", r"\|").replace("\n", " ")


def inline(text):
    return "`" + cell(text) + "`"


def render(main=False, spec=None):
    pins = check_pins(main, spec)
    rows = list(items())
    consumer, app_versions = verified(catalog.Pome.open(catalog.ROOT / "examples"))
    versions = sorted(set(app_versions).intersection(*(row["versions"] for row in rows)))
    if not versions:
        raise ValueError("No compiler version checked across the libraries and the example")
    if not any(v.endswith("+" + pins["emela"][:7]) for v in versions):
        raise ValueError("Check all packages with the pinned compiler first")
    lines = [
        "# 仕様・Emela・Lean の対応表",
        "",
        "対象は同梱の Data と Grid です。以下の節は標準 API や整数演算の前提です。独立 Pome 固有の契約は各カードと定理の命題に記載しています。ひな形の Bounds およびテスト時契約補助の Data.Contract は Lean モデルの集計に含めません。",
        "",
        f"照合対象は {'、'.join(map(inline, versions))} です。各版について JS、ネイティブ、Wasm のそれぞれで同じ {sum(r['cases'] for r in rows):,} 入力を比較しました。3 環境で共通の入力は 1 件と数えています。",
        "",
        "| Pome | 公開関数 | 監査した定理 | 照合入力 | JS で検出した誤実装 |",
        "|---|---:|---:|---:|---:|",
    ]
    supporting = []
    total = [0, 0, 0, 0]
    for p in catalog.select():
        subset = [r for r in rows if r["module"] == p.module]
        state = catalog.read_json(p.verification / "results.json")
        n = [
            len(subset),
            len(state["theorems"]),
            sum(r["cases"] for r in subset),
            sum(len(r["counterexamples"]) for r in subset),
        ]
        total = [a + b for a, b in zip(total, n)]
        target = f"../{p.root.name}/verification/results.json"
        lines.append(f"| [{p.module}]({target}) | " + " | ".join(f"{i:,}" for i in n) + " |")
        linked = {t for r in subset for t in r["proofs"]}
        for key, loc in state["theorems"].items():
            if key not in linked:
                supporting.append(f"[{inline(key)}]({location(p.root.name + '/' + loc)})")
    lines.append("| 合計 | " + " | ".join(f"{i:,}" for i in total) + " |")
    example_roots = len(consumer["theorems"])
    example_cases = sum(consumer["cases"].values())
    lines += [
        "",
        f"[利用例の {example_roots} 定理と {example_cases:,} 入力](../examples/README.md) は別に集計しています。両ライブラリと利用例の計 {total[1] + example_roots} 定理は `./certificate` で再検査できます。",
        "",
        "## 対応を調べる",
        "",
        "実装は公開定義の行、定理は Lean が返した宣言位置にリンクしています。`./api Grid.get --proof --json` でも取得できます。",
        "",
        "| 公開関数と実装 | 関連する仕様の節 | Lean 定理 | 入力数 |",
        "|---|---|---|---:|",
    ]
    for r in rows:
        impl = f"[{inline(r['name'])}]({location(r['source'])})"
        sections = " ".join(f"[{inline(k)}]({url})" for k, url in r["links"].items())
        thms = " ".join(
            f"[{inline(n.split('.')[-1])}]({location(v)})" for n, v in r["proofs"].items()
        )
        lines.append(f"| {impl} | {sections} | {thms} | {r['cases']:,} |")
    lines += ["", "ほかに監査した補題は次の通りです。", "", " · ".join(supporting), ""]
    lines.append("## 前提と対象外の範囲")
    lines.append("")
    for scope in dict.fromkeys(r["scope"] for r in rows):
        names = "、".join(inline(r["name"]) for r in rows if r["scope"] == scope)
        lines.append(f"- {names}　{scope}")
    lines += [
        "",
        "区間分割の [抽出した式](../data/verification/DataProof/Extracted.lean) は加算の前に残り幅と比較します。`unsafe_addition` は先に加算してから丸める方法が失敗する例です。ループの構造は手で記述しています。",
        "",
        "集計とレコード処理は [対応可能なソースの形](../data/verification/records.py) を限定し、[操作](../data/verification/DataProof/Operations.lean) と [定理](../data/verification/DataProof/Refinement.lean) を接続しています。Map はキーごとの観測値で表し、キー列挙の実装や比較関数の正当性は別の前提です。空行、無効な文字、CRLF、型違いの照合では構文エラーの行と位置、デコードエラーの行を比較します。エラー文の全文やあらゆる JSON の可逆性には及びません。",
        "",
        "Grid は [7 定義から抽出した計算](../grid/verification/GridProof/Machine.lean) と [整数モデル](../grid/verification/GridProof/Model.lean) の一致を [精密化の定理](../grid/verification/GridProof/Refinement.lean) で示しています。両軸の検査、行優先の往復、転置 2 回、割り算に到達するときの正の列数、配列長を検査する順も扱います。",
        "",
        "## 意図的な変更で検出した反例",
        "",
        "以下はコピーで動かした誤実装の結果です。`get n h w r c` の配列は 50 から始まる連続した整数 n 個です。`checked` のキー関数は 2 以上で失敗します。JSON Lines の入力配列は LF でつなぐ断片です。変更した行の前後は照合記録の `before` と `after` で確認できます。",
        "",
        "| 実装 | 比較用の入力キー | 正しい値 | 誤実装の値 |",
        "|---|---|---|---|",
    ]
    for r in rows:
        for f in r["counterexamples"]:
            fields = (r["name"], f["input"], f["expected"], f["actual"])
            lines.append("| " + " | ".join(map(inline, fields)) + " |")
    lines += [
        "",
        "## 再検証",
        "",
        "`./check --fresh --mutations --record` は Lake でビルドし、`leanchecker --fresh` で依存する宣言も再検査します。[監査](../tools/Audit.lean.in) は対象モジュールに独自の公理があれば失敗し、定理から参照できる公理を `propext`、`Classical.choice`、`Quot.sound` に限ります。[Lean の検証手順](https://lean-lang.org/doc/reference/latest/ValidatingProofs/) も参照してください。",
        "",
        "この結果はモデルの定理と有限の照合を分けて読んでください。抽出器、実行環境、コンパイラ全体は証明の対象外です。[変更時の手順](AUTHORING.md) に従い再確認し、`./tools/run tools/proofdocs.py` でこの表を更新できます。`--check` を付けると差分のみ確認します。",
        "",
    ]
    return "\n".join(lines)


def write(path: Path, content: str, check: bool):
    if check:
        if not path.is_file() or path.read_text(encoding="utf-8") != content:
            raise SystemExit(f"Update {path.name}")
    else:
        path.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument(
        "--main", action="store_true", help="compare pins to the upstream main branches"
    )
    parser.add_argument(
        "--spec", type=Path, help="audit section links against a local spec Git repository"
    )
    options = parser.parse_args()
    try:
        write(catalog.ROOT / "docs/PROOFS.md", render(options.main, options.spec), options.check)
    except (OSError, ValueError, RuntimeError, IndexError) as err:
        parser.error(str(err))
