"""Post-hoc coordinate diagnostics on frozen final expressions. No model calls."""

from __future__ import annotations

from pathlib import Path

import axes
import catalog
import evaluate
import grade

BENCH = catalog.ROOT / "bench"


def suggestions(cases):
    aligned = 0
    proposals = []
    for condition in cases:
        for key, attempts in condition["rows"].items():
            expr = attempts[-1].get("code", "")
            try:
                result = axes.inspect(expr)
            except ValueError:
                continue
            if result.original == result.candidate:
                aligned += 1
            else:
                proposals.append((condition["id"], key, result.original, result.candidate))
    return aligned, proposals


def study(tasks, cases, execute, check, *, image_tasks=False):
    aligned, proposals = suggestions(cases)
    sources = [Path(axes.__file__), Path(grade.__file__), Path(__file__)]
    folder = BENCH / "images" if image_tasks else BENCH
    output = folder / "xy.json"
    sources += [folder / "tasks.json"]
    if image_tasks:
        sources += [folder / "plan.json", folder / "protocol.json"]
    else:
        sources.extend((folder / "results").glob("*.json"))
    summary = {
        "sources": catalog.hashes(catalog.ROOT, sources),
        "aligned": aligned,
        "final_answers": sum(len(item["rows"]) for item in cases),
    }
    records = {} if execute else catalog.read_json(output)["changes"]
    by_id = {t["id"]: t for t in tasks}
    items = {c["id"]: c for c in cases}
    emela = catalog.compiler() if execute else None
    changes = {}
    observed = {}
    for condition, key, original, candidate in proposals:
        before = items[condition]["rows"][key][-1]["outcome"]
        if execute:
            for text in (original, candidate):
                if (key, text) not in observed:
                    observed[key, text] = grade.grade(by_id[key], text, emela)["outcome"]
            if before != observed[key, original]:
                raise ValueError(f"Original answer changed: {condition}, {key}")
            after = observed[key, candidate]
        else:
            after = records[condition][key]["after"]
        if after not in {"pass", "compile", "example", "hidden", "format"}:
            raise ValueError(f"Unexpected grade for {condition}, {key}")
        changes.setdefault(condition, {})[key] = {
            "original": original,
            "candidate": candidate,
            "before": before,
            "after": after,
        }
    summary["changes"] = changes
    if execute and not check:
        catalog.write_json(output, summary)
    elif summary != catalog.read_json(output):
        raise ValueError("Coordinate diagnostics changed. Run tools/scoreboard.py --xy")
    for item in cases:
        item["xy"] = changes.get(item["id"], {})
    if execute:
        print(
            f"Grid roles: {aligned} aligned, {len(proposals)} suggested, {len(observed)} distinct expressions regraded"
        )


def comparison(cases):
    yield ""
    yield "## 追加検査で変わった式"
    yield ""
    yield "全条件の最終回答を固定し、画像の座標規約を明示して `./api --xy` を適用しました。元の成績と分けて示します。規則は実測後に追加しました。次節で別の画像問題も試しています。[変更式と採点結果](../bench/xy.json) を確認できます。"
    yield ""
    yield "| 条件 | 順序の提案 | 不正解から正解 | 正解から不正解 | 元の正解 | 適用後 / 30 |"
    yield "|---|---:|---:|---:|---:|---:|"
    for item in cases:
        changes = list(item["xy"].values())
        if not changes:
            continue
        gained = sum(r["before"] != "pass" and r["after"] == "pass" for r in changes)
        lost = sum(r["before"] == "pass" and r["after"] != "pass" for r in changes)
        base = item["summary"]["passed"]
        yield f"| {item['title']} | {len(changes)} | {gained} | {lost} | {base} | {base + gained - lost} |"


def images(execute, check):
    folder = BENCH / "images"
    spec = catalog.read_json(folder / "protocol.json")
    sources = [catalog.ROOT / path for path in spec["inputs"]]
    if catalog.hashes(catalog.ROOT, sources) != spec["inputs"]:
        raise ValueError("Image experiment changed. Review the frozen protocol and run again.")
    tasks = grade.load("images")
    report = catalog.read_json(folder / "plan.json")
    header = report["header"]
    evaluate.validate(report, tasks)
    evaluate.verify_sources(header)
    if (
        header["model"]["name"] != spec["model"]
        or header["modes"] != [spec["mode"]]
        or bool(header["types"]) != spec["typed"]
        or any(header[k] != spec[k] for k in ["suite", "seed", "attempts", "concise"])
    ):
        raise ValueError("The image result and its protocol disagree")
    image = {
        "id": "images",
        "title": "追加実験 / 画像の 36 問",
        "summary": evaluate.metrics(report)["plan"],
        "rows": {r["task"]: r["attempts"] for r in report["runs"]},
        "tasks": tasks,
    }
    study(tasks, [image], execute, check, image_tasks=True)
    changes = image["xy"]
    image["gained"] = sum(c["before"] != "pass" and c["after"] == "pass" for c in changes.values())
    image["lost"] = sum(c["before"] == "pass" and c["after"] != "pass" for c in changes.values())
    image["after"] = image["summary"]["passed"] + image["gained"] - image["lost"]
    return image


def image_table(image):
    s = image["summary"]
    yield ""
    yield "## 規則を固定した後に実施した画像の 36 問"
    yield ""
    yield "9 種類の処理ごとに 4 組の引数名で試しました。4 組目では規約の対象外の名前を使います。元の 30 問とは別集計です。"
    yield ""
    yield f"候補の事前選別で初回 {s['first']} 問、最終 {s['passed']} 問、座標検査後 {image['after']} 問が正解でした。入力 {s['input']:,}、出力 {s['output']:,}、計 {s['total']:,} トークンです。修正の提案 {len(image['xy'])} 件のうち、正解に変わったものは {image['gained']} 件、不正解に変わったものは {image['lost']} 件です。"
    yield ""
    yield "[固定した条件](../bench/images/protocol.json)　[問題](../bench/images/tasks.json)　[回答](../bench/images/plan.json)　[変更の記録](../bench/images/xy.json)"
    yield ""
    yield "| 変数名の組 | 問題数 | 元の正解 | 修正を提案 | 検査後の正解 |"
    yield "|---|---:|---:|---:|---:|"
    for i, names in enumerate(
        [
            "height, width, x, y, i",
            "rows, cols, col, row, index",
            "h, w, x, y, idx",
            "ny, nx, u, v, k",
        ],
        1,
    ):
        ids = [k for k in image["rows"] if k.endswith(f"_{i}")]
        prior = {k: image["rows"][k][-1]["outcome"] for k in ids}
        changes = {k: item["after"] for k, item in image["xy"].items() if k in ids}
        after = {**prior, **changes}
        yield f"| `{names}` | {len(ids)} | {list(prior.values()).count('pass')} | {len(changes)} | {list(after.values()).count('pass')} |"
