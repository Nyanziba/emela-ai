"""Compare the two reviewed proof inventories, without contacting GitHub."""

from __future__ import annotations

import json
import re
import sys
from functools import cache
from urllib.parse import quote

import catalog
import proofdocs
import version_checks as checks


def inventories(read):
    db = read("emela-lean/docs/catalog.json")
    models = read("certificates/manifest.json")["models"]
    functions = {
        f"{module}.{key}"
        for module in ("Data", "Grid")
        for key in read(f"{module.lower()}/verification/contract.json")["cases"]
    }
    return {
        "照合対象のライブラリ関数": functions,
        "仕様と実装の対応": {p["id"] for p in db["pairs"]},
        "対応する仕様の節": {s for p in db["pairs"] for s in p["sections"]},
        "対応する実装": {r["path"] for p in db["pairs"] for r in p["implementation"]},
        "コンパイラ・標準ライブラリの定理": set(db["theorems"]),
        **{module + " の定理": set(entry["theorems"]) for module, entry in models.items()},
    }


def declarations(read):
    """Compare the same source excerpts that the offline theorem viewer displays."""
    refs = read("emela-lean/docs/catalog.json")["theorems"]
    locations = {k: ("emela-lean/" + v["path"], v["line"]) for k, v in refs.items()}
    for folder in ("data", "grid", "examples"):
        saved = read(f"{folder}/verification/results.json")
        for name, location in saved["theorems"].items():
            file, line = location.rsplit(":", 1)
            locations[name] = (f"{folder}/{file}", int(line))
    return locations


def changes_in_place(base, before, after, old_source, current_source):
    def excerpt(name, place, load):
        path, first = place
        src = load(path)
        checks.require(
            0 < first <= len(src) and name.split(".")[-1] in src[first - 1],
            f"Stale theorem location for {name} at {path}:{first}",
        )
        end = first
        while end < len(src) and (not src[end] or src[end][0].isspace()):
            end += 1
        return "\n".join(src[first - 1 : end]).rstrip()

    common = before.keys() & after.keys()
    edits = []
    for name in sorted(common):
        if excerpt(name, before[name], old_source) != excerpt(name, after[name], current_source):
            file, line = before[name]
            url = f"https://github.com/Nyanziba/emela-ai/blob/{base}/{file}#L{line}"
            current, pos = after[name]
            edits.append(f"- `{name}`　[前回]({url}) → [今回](../{current}#L{pos})")
    return [
        "## 同名の定理で記述が変わった箇所",
        "",
        (
            f"同名 {len(common)} 件中、定理の宣言行と続く字下げ部分に差があるものは {len(edits)} 件です。"
            "行の移動だけでは数えません。定義や仮定の変更で、同じ記述でも意味が変わることがあります。"
        ),
        "",
        *edits,
        "",
    ]


def locations(proofs):
    db = catalog.read_json(catalog.ROOT / "emela-lean/docs/catalog.json")
    urls = {p["id"]: "../emela-lean/docs/PAIRS.md#" + p["id"] for p in db["pairs"]}
    urls.update({name: f"../{file}#L{line}" for name, (file, line) in proofs.items()})
    urls.update({item["name"]: proofdocs.location(item["source"]) for item in proofdocs.items()})
    for name, row in db["sections"].items():
        source = f"https://github.com/emela-lang/spec/blob/{db['sources']['spec']}"
        urls[name] = f"{source}/{row['path']}#L{row['line']}"
    for pair in db["pairs"]:
        for row in pair["implementation"]:
            source = f"https://github.com/emela-lang/emela/blob/{db['sources']['emela']}"
            urls.setdefault(row["path"], f"{source}/{row['path']}#L{row['line']}")
    return urls


def affected(impact, pairs):
    def group(key):
        return f"[`{key}`](../emela-lean/docs/PAIRS.md#{key})" if key in pairs else f"`{key}`（前回のみ）"

    if not impact["direct"] and not impact["dependent"]:
        return []
    rows = [
        "<details>",
        "<summary>前回のどの証明に変更が関わったか</summary>",
        "",
        "| 組 | 変わった節・ファイル、または参照先 |",
        "|---|---|",
    ]
    for key, source in sorted(impact["direct"].items()):
        reasons = "、".join(f"`{s}`" for s in source["sections"] + source["files"])
        rows.append(f"| {group(key)} | {reasons} |")
    for key, refs in sorted(impact["dependent"].items()):
        rows.append(f"| {group(key)} | 定理を参照　{'、'.join(map(group, refs))} |")
    return rows + ["", "</details>", ""]


def table(before, after, links=None):
    lines = ["| 対象 | 前回 | 同名 | 追加 | 削除 | 今回 |", "|---|---:|---:|---:|---:|---:|"]
    details = []
    for name in dict.fromkeys([*after, *before]):
        old, new = before.get(name, set()), after.get(name, set())
        lines.append(
            f"| {name} | {len(old)} | {len(old & new)} | {len(new - old)} | "
            f"{len(old - new)} | {len(new)} |"
        )
        for label, items in (("追加", new - old), ("削除", old - new)):
            if items:
                details += ["", f"### {name}の{label}", ""]
                for item in sorted(items):
                    url = links.get(item) if links and label == "追加" else None
                    details.append(f"- [`{item}`]({url})" if url else f"- `{item}`")
    return lines + details


def project(plan, runs):
    """Estimate costs if every unique public-example choice had replaced generation."""
    passed = set(plan["passed"])
    chosen = passed | set(plan["failed"])
    undecided = set(plan["ambiguous"]) | set(plan["no_match"])
    tasks = {r["task"] for r in runs}
    eligible = set(plan["eligible"])
    checks.require(
        len(tasks) == len(runs)
        and eligible == chosen | undecided
        and eligible <= tasks
        and passed.isdisjoint(plan["failed"])
        and chosen.isdisjoint(undecided),
        "Split selections do not match evaluated tasks",
    )
    remaining = [r["attempts"] for r in runs if r["task"] not in chosen]
    correct = len(passed) + sum(t[-1]["outcome"] == "pass" for t in remaining)
    calls = [a for t in remaining for a in t if a["stop"] != "direct"]
    cost = sum(a["input"] + a["output"] for a in calls)
    return correct, len(runs), len(calls), cost, round(cost / correct, 1) if correct else "—"


def projections(entries):
    if not entries:
        return []
    lines = [
        "",
        "## 分割の候補を先に実行した場合の試算",
        "",
        (
            "生成時と同じ版で最初の公開例から 1 式に決まった問は、誤答でもそのまま採用します。"
            "残りは保存した回答を使い、再試行や失敗を含むモデルの呼び出しだけを集計しました。"
            "新たにモデルを呼ぶ実験や、候補の実行時間を含む比較ではありません。"
        ),
        "",
        "| 生成時の Emela | モデル | 制約 | 渡した情報 | 成功 | モデル呼び出し | 入出力トークン | 成功あたり |",
        "|---|---|---|---|---:|---:|---:|---:|",
    ]
    for log, plan in entries.values():
        runs = catalog.read_json(catalog.ROOT / log["file"])["runs"]
        for mode in log["metrics"]:
            if mode == "example-plan":
                continue
            rows = [r for r in runs if r["mode"] == mode]
            passed, count, calls, tokens, cost = project(plan, rows)
            lines.append(
                f"| `{log['generated_with']}` | `{log['model']['name']}` | "
                f"[{log['constraint']}](../{log['file']}) | {mode} | {passed}/{count} | "
                f"{calls} | {tokens:,} | {cost} |"
            )
    return lines


def choices(logs):
    """Show only real, paired trials. A saved model reply is never used as a new generation."""
    lines = []
    for log in logs:
        if not {"plan", "example-plan"} <= log["metrics"].keys():
            continue
        data = catalog.read_json(catalog.ROOT / log["file"])
        decisions = data["header"]["selection"]["decisions"]
        trials = {(r["task"], r["mode"]): r["attempts"] for r in data["runs"]}
        lines += [
            "",
            f"### [`{log['model']['name']}` と `{log['generated_with']}` の公開例による選択](../{log['file']})",
            "",
            (
                "分割の対象だけを示します。残った式が 1 個なら直接採用し、それ以外は通常の候補で生成します。"
                "各欄の矢印は同じ課題の plan → example-plan です。成否には先頭の例以外の採点も含みます。"
            ),
            "",
            "| 課題 | 残った数 / 試した数 | 公開例で選んだ式 | 成否 | 呼び出し | 入出力トークン |",
            "|---|---:|---|---|---:|---:|",
        ]
        for key in data["header"]["tasks"]:
            if key not in decisions:
                continue
            item = decisions[key]
            name = f"`{item['candidate']}`" if item["candidate"] else "保留"
            both = [trials[key, m] for m in ("plan", "example-plan")]
            outcomes = " → ".join("合格" if t[-1]["outcome"] == "pass" else "不合格" for t in both)
            calls = " → ".join(str(sum(a["stop"] != "direct" for a in t)) for t in both)
            tokens = " → ".join(str(sum(a["input"] + a["output"] for a in t)) for t in both)
            lines.append(
                f"| `{key}` | {len(item['choices'])}/{item['tested']} | {name} | "
                f"{outcomes} | {calls} | {tokens} |"
            )
    return lines


def observations(records):
    lines = [
        "",
        "## 同じ入力で確かめた版の違い",
        "",
        (
            "公開 API は Map と Set の `any` と `all` です。依存先の重複は拒否時の診断番号、"
            "[定数の束縛](../emela-lean/tests/bindings.emel)は定数の位置に出た E3108 の件数です。"
            "パターン全体に出る 1 件は除きます。"
        ),
        "",
        (
            "JS・ネイティブ・Wasm の欄は[値の自己比較](../emela-lean/tests/structural.emel)で "
            "Lean モデルと異なった組数です。最後の欄は、ライブラリの参照仕様と各版の同梱仕様で"
            "本文が異なる関連節です。[実例と解釈](UPSTREAM.md)も参照してください。"
        ),
        "",
        "| コンパイラ | 公開 API | 依存先の重複 | 定数の束縛 | JS | ネイティブ | Wasm | 仕様の差 |",
        "|---|---:|---|---:|---:|---:|---:|---|",
    ]
    distinct = {}
    for record in records:
        obs = record["observed"]
        comparison = obs["structural_self"]
        cases = comparison["cases_per_target"]
        differences = comparison["different_from_spec_model"]
        results = " | ".join(f"{len(differences[t])}/{cases}" for t in ("js", "native", "wasm"))
        sections = "、".join(f"`{s}`" for s in record["changed_library_sections"])
        row = (
            f"| `{record['compiler']}` | {len(obs['map_set'])}/{len(checks.OPTIONAL)} | "
            f"{obs['duplicate_dependency'] or '番号なし'} | {len(obs['binding_const']['const_starts'])} | "
            f"{results} | {sections or 'なし'} |"
        )
        distinct[row] = None
    return lines + list(distinct)


def grading_summary(answers, compiler, numbers):
    """Count graded attempts, including direct answers and retries, separately from calls."""
    by_version = {True: [], False: []}
    for log in answers:
        by_version[log["generated_with"] == compiler].append(log)
    groups = []
    for same, logs in by_version.items():
        if not logs:
            continue
        label = "生成時と同じ版" if same else "別の版から再採点"
        count = sum(row["n"] + row["retries"] for log in logs for row in log["metrics"].values())
        links = "・".join(f"[{numbers[log['sha256']]}](../{log['file']})" for log in logs)
        groups.append(f"{label} {count:,} 件（{links}）")
    return "、".join(groups) or "参考解答のみ"


def results(records):
    """Count a generated answer log only once, even when replayed on another compiler."""
    if not records:
        return []
    logs = {log["sha256"]: log for record in records for log in record["assessment"]["answers"]}
    numbers = {digest: i for i, digest in enumerate(logs, 1)}
    lines = [
        "## 版ごとの照合",
        "",
        (
            "現在のライブラリと評価手順に対応する[検証記録](../history/)です。入力数は 1 環境あたりです。"
            "分割の候補は公開例だけで選び、一意に決まって残りの例も通った数を対象数で割っています。"
            "採点件数は直接選択と再試行を含みます。括弧内の番号は実測に使ったログを示します。"
        ),
        "",
        "| 記録 | 仕様 | ライブラリと利用例の入力 | コンパイラ側の定理 | 分割の選択 | 回答の採点 |",
        "|---|---|---:|---:|---:|---|",
    ]
    generated = {}
    for record in records:
        scores = record["assessment"]
        plan = scores["split_plan"]
        path = checks.record_path(record)
        label = record["release"]["tag"] if record["release"] else "main"
        sha = record["sources"]["emela"][:10]
        spec = record["sources"]["spec"]
        cases = sum(model["cases"] for model in record["models"].values())
        proofs = record["companion"]["counts"]["theorems"] if record["companion"] else "対象外"
        for log in scores["answers"]:
            if log["generated_with"] == record["compiler"]:
                generated[log["sha256"]] = (log, plan)
        summary = grading_summary(scores["answers"], record["compiler"], numbers)
        lines.append(
            f"| [{label} `{sha}`](../history/{path.name}) | "
            f"[`{spec[:10]}`](https://github.com/emela-lang/spec/tree/{spec}) | {cases:,} | {proofs} | "
            f"{len(plan['passed'])}/{len(plan['eligible'])} | {summary} |"
        )
    lines.extend(observations(records))
    if logs:
        lines += [
            "",
            "## 実測したモデル呼び出しと成績",
            "",
            (
                "同一の回答は再採点しても 1 回だけ集計します。トークンは失敗を含む入力と出力の合計です。"
                "呼び出しは再試行を含む生成回数です。直接選択は最初にモデルを使わず式を返した問数です。"
                "example-plan は公開例を実行して候補を選び、残りは plan と同じ条件で解きます。"
                "[測定条件と限界](../bench/updates/README.md)も参照してください。"
            ),
            "",
            "| 生成時の Emela | モデル | ログ番号・制約 | 方式 | 初回成功 | 最終成功 | 入出力トークン | 成功あたり | 呼び出し | 直接選択 |",
            "|---|---|---|---|---:|---:|---:|---:|---:|---:|",
        ]
        for log in logs.values():
            for mode, row in log["metrics"].items():
                cost = row["per_success"] if row["passed"] else "—"
                calls = row.get("calls", row["n"] + row["retries"] - row["direct"])
                lines.append(
                    f"| `{log['generated_with']}` | `{log['model']['name']}` | "
                    f"[{numbers[log['sha256']]} · {log['constraint']}](../{log['file']}) | "
                    f"{mode} | {row['first']}/{row['n']} | "
                    f"{row['passed']}/{row['n']} | {row['total']:,} | {cost} | {calls} | {row['direct']} |"
                )
    return lines + choices(logs.values()) + projections(generated) + [""]


def report():
    pins = catalog.read_json(catalog.ROOT / "docs/upstream.json")
    base = pins["review_base"]
    checks.require(re.fullmatch("[0-9a-f]{40}", base), "Invalid review_base")
    pair = json.loads(
        catalog.output([sys.executable, "-B", checks.LEAN / "tools/changes.py", "--previous", base])
    )
    for name in ("spec", "emela"):
        checks.require(
            pins["previous_" + name] == pair["base"][name] and pins[name] == pair["sources"][name],
            "Review base or current source IDs differ",
        )
    checks.check_artifacts()
    inputs, method = checks.inputs(), checks.assessment_inputs()
    recorded = [
        record
        for record in checks.records()
        if record["assessment_inputs"] == method
        and {m: row["inputs"] for m, row in record["models"].items()} == inputs
        and (record["release"] or record["sources"] == pair["sources"])
    ]

    def previous(path):
        return catalog.output(["git", "show", f"{base}:{path}"])

    def current_file(path):
        src = (catalog.ROOT / path).resolve()
        checks.require(src.is_relative_to(catalog.ROOT), f"Invalid proof path: {path}")
        return src.read_text(encoding="utf-8")

    def index(load):
        @cache
        def read(path):
            return json.loads(load(path))

        return inventories(read), declarations(read)

    old, before = index(previous)
    current, after = index(current_file)
    impact = pair["impact"]
    changed = impact["changed"]
    lines = [
        "# 前回の検証からの変更",
        "",
        f"比較元は [`{base[:10]}`](https://github.com/Nyanziba/emela-ai/tree/{base}) です。",
        "",
    ]
    for name, sha in pair["sources"].items():
        prev = pair["base"][name]
        url = f"https://github.com/emela-lang/{name}/compare/{prev}...{sha}"
        lines.append(f"- [{name} `{prev[:10]}` → `{sha[:10]}`]({url})")
    lines += [
        "",
        (
            f"仕様 {len(changed['sections'])} 節、実装・テスト・ビルド入力 "
            f"{len(changed['implementation'])} ファイルに変更があり、前回の対応のうち "
            f"{len(impact['direct'])} 組に直接、{len(impact['dependent'])} 組に定理の参照を通じて関わります。"
        ),
        "",
        (
            "同名は前回と今回の両方に登録された名前の数です。命題や証明の内容は変わり得ます。"
            "改名は削除と追加に数えます。1 節に対応があっても、節全体の検証を意味しません。"
        ),
        "",
    ]
    lines.extend(results(recorded))
    lines.extend(affected(impact, current["仕様と実装の対応"]))
    lines.extend(
        changes_in_place(
            base,
            before,
            after,
            cache(lambda p: previous(p).splitlines()),
            cache(lambda p: current_file(p).splitlines()),
        )
    )
    lines += ["## 対応と定理の増減", ""]
    links = locations(after)
    lines.extend(table(old, current, links))
    lines += ["", "## 変更された箇所で、今回も直接の対応がないもの", ""]
    for key, label in (("sections", "節"), ("sources", "実装")):
        linked = current["対応する仕様の節" if key == "sections" else "対応する実装"]
        gaps = sorted(set(impact["unpaired_changed_" + key]) - linked)
        lines += [f"### {label}（{len(gaps)}）", ""]
        for gap in gaps:
            if key == "sections":
                url = links[gap]
            else:
                url = f"https://github.com/emela-lang/emela/blob/{pins['emela']}/{quote(gap)}"
            lines.append(f"- [`{gap}`]({url})")
        lines.append("")
    return "\n".join(lines)
