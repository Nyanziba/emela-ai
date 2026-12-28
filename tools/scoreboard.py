"""Validate the stored paired study and render a self-contained offline report."""

from __future__ import annotations

import argparse
import json
from collections import Counter

import axes_study
import catalog
import evaluate
import grade
import proofdocs

FILES = {
    "raw": evaluate.DEFAULT_MODES,
    "usage": ("usage",),
    "structured": (*evaluate.DEFAULT_MODES, "usage"),
    "guided": ("hint", "brief"),
    "concise": ("hint", "brief"),
    "typed": ("hint", "brief"),
    "plan": ("plan",),
}
LABELS = {
    "raw": "自由出力",
    "usage": "自由出力",
    "structured": "JSON",
    "guided": "名前制約",
    "concise": "短い指示＋名前制約",
    "typed": "短い指示＋型制約",
    "plan": "候補を先に選別",
}
MODES = {
    "bare": "資料なし",
    "docs": "生成文書",
    "brief": "型と import",
    "hint": "引数と説明",
    "card": "例と検証表示",
    "usage": "例のみ・検証表示なし",
    "plan": "一意なら直接検査",
}
ERRORS = ("format", "compile", "example", "hidden")
SAMPLE = ("concise-brief", "typed-brief", "plan-plan")
STUDY = catalog.ROOT / "bench/results"


def read():
    tasks = grade.load()
    common, cases = None, []
    for name, modes in FILES.items():
        report = catalog.read_json(STUDY / (name + ".json"))
        evaluate.validate(report, tasks)
        h = report["header"]
        evaluate.verify_sources(h)
        cfg = {k: h[k] for k in ("compiler", "model", "seed", "attempts", "task_digest", "sources")}
        cfg["options"] = {k: v for k, v in h["options"].items() if k != "stop"}
        if common is None:
            common = cfg
        if common != cfg or tuple(h["modes"]) != modes:
            raise ValueError(f"{name}: different model, modes or conditions")
        features = {
            "format": name not in {"raw", "usage"},
            "concise": name in {"concise", "typed", "plan"},
            "vocabulary": name in {"guided", "concise", "typed", "plan"},
            "types": name in {"typed", "plan"},
        }
        if any((k in h) != expected for k, expected in features.items()):
            raise ValueError(f"{name}: mislabeled study")
        if ("stop" in h["options"]) != (name == "structured"):
            raise ValueError(f"{name}: unexpected stop policy")
        summary = evaluate.metrics(report)
        for mode in modes:
            rows = {r["task"]: r["attempts"] for r in report["runs"] if r["mode"] == mode}
            cases.append(
                {
                    "id": name + "-" + mode,
                    "file": name,
                    "mode": mode,
                    "title": LABELS[name] + " / " + MODES[mode],
                    "summary": summary[mode],
                    "rows": rows,
                }
            )
    assert common is not None
    return tasks, common, cases


def pairs(cases):
    lookup = {r["id"]: r for r in cases}
    compared = {}
    for mode in ("brief", "hint"):
        base = lookup["concise-" + mode]["rows"]
        typed = lookup["typed-" + mode]["rows"]
        outcome = Counter()
        for key, first in base.items():
            second = typed[key]
            if first[0]["prompt_hash"] != second[0]["prompt_hash"]:
                raise ValueError(f"Input prompt changed on {key}")
            outcome[first[-1]["outcome"] == "pass", second[-1]["outcome"] == "pass"] += 1
        compared[mode] = [
            outcome[k] for k in [(True, True), (False, True), (True, False), (False, False)]
        ]
    return compared


def selected(image):
    folder = grade.SUITES["images"].parent
    record = catalog.read_json(folder / "selection.json")
    choices = record.pop("selection")
    report = catalog.read_json(folder / "fallback.json")
    tasks = image["tasks"]
    if set(choices) != {t["id"] for t in tasks}:
        raise ValueError("Unexpected image selection inventory")
    fallback = [t for t in tasks if choices[t["id"]]["status"] != "direct"]
    evaluate.validate(report, fallback)
    evaluate.verify_sources(report["header"])
    rows = {r["task"]: r["attempts"] for r in report["runs"]}
    for key, item in choices.items():
        if item["status"] == "direct":
            rows[key] = [
                {
                    "stop": "direct",
                    "raw": item["candidate"],
                    "outcome": item["outcome"],
                    "input": 0,
                    "output": 0,
                }
            ]
        elif rows[key][-1]["outcome"] != item["outcome"]:
            raise ValueError(f"Unresolved image answer changed for {key}")
    expected = {
        "tested": sum(x["tried"] for x in choices.values()),
        "direct": len(tasks) - len(fallback),
        "model": len(fallback),
        "model_calls": sum(len(r["attempts"]) for r in report["runs"]),
        "passed": sum(attempts[-1]["outcome"] == "pass" for attempts in rows.values()),
    }
    expected.update(
        {
            k: v
            for k, v in evaluate.metrics(report)["plan"].items()
            if k in ("input", "output", "total")
        }
    )
    if record != expected:
        raise ValueError("Image selection totals changed")
    return {
        "id": "selection",
        "title": "追加実験 / 公開例で候補を先に検査",
        "summary": record,
        "choices": choices,
        "rows": rows,
        "xy": {},
    }


def selection_table(image):
    s = image["selection"]["summary"]
    b = image["summary"]
    yield ""
    yield "## 画像の公開例で式を先に検査する追加実験"
    yield ""
    yield "同じ 36 問の失敗を観察した後で方式を追加しました。各問で最初の例だけを使い、候補が 1 つ残れば採用し、それ以外をモデルに渡しました。最後に全入力で採点しています。"
    yield ""
    yield "| 方法 | 最終正解 / 36 | モデルに送った問題 | 呼び出し | 入力 | 出力 | 合計 |"
    yield "|---|---:|---:|---:|---:|---:|---:|"
    yield f"| 型で絞って生成 | {b['passed']} | {b['n'] - b['direct']} | {b['n'] - b['direct'] + b['retries']} | {b['input']:,} | {b['output']:,} | {b['total']:,} |"
    yield f"| 公開例を先に検査 | {s['passed']} | {s['model']} | {s['model_calls']} | {s['input']:,} | {s['output']:,} | {s['total']:,} |"
    yield ""
    yield f"ローカルで {s['tested']} 候補を試し、{s['direct']} 問は直接決定しました。実行時間やローカルの検査費用は含みません。[選択結果](../bench/images/selection.json) と [残った問題への回答](../bench/images/fallback.json) を確認できます。"


def markdown(tasks, common, cases, image):
    n = len(tasks)
    trials = sum(r["summary"]["n"] for r in cases)
    generated = sum(
        a["stop"] != "direct" for r in cases for attempts in r["rows"].values() for a in attempts
    )
    direct = sum(r["summary"]["direct"] for r in cases)
    text = [
        "# Emela 式補完の実測",
        "",
        f"{common['model']['name']} で {n} 問 × {len(cases)} 条件の計 {trials} 件を採点しました。モデルの応答は再試行を含めて {generated} 件、型から一意に決まりモデルに送らなかった候補は {direct} 件です。各行の分母は {n} 問です。",
        "",
        "[条件・制約と再現方法](EVALUATION.md)　[ブラウザで問題別に見る](index.html)",
        "",
        "## 正解数とトークン",
        "",
        "初回と最終はそれぞれの正解数です。再試行は 2 回目の回数です。入力と出力は失敗を含む全モデル呼び出しでの報告値です。1 正解分の値は合計を最終正解数で割っています。",
        "",
        "| 条件と記録 | 初回 | 最終 | 再試行 | 入力 | 出力 | 合計 | 1 正解分 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in cases:
        s = r["summary"]
        cols = [f"{s[k]:,}" for k in ("first", "passed", "retries", "input", "output", "total")]
        unit = "—" if not s["passed"] else f"{s['per_success']:,.1f}"
        text.append(
            f"| [{r['title']}](../bench/results/{r['file']}.json) | "
            + " | ".join([*cols, unit])
            + " |"
        )
    text += [
        "",
        "## 同じ初回入力文で比較した結果",
        "",
        "短い指示に名前制約を付けた条件と、同じ指示に型制約を付けた条件を問題ごとに対応させました。各組の初回メッセージのハッシュは全問で一致します。モデルの外で渡す Schema は異なります。",
        "",
        "| 渡した資料 | 両方正解 | 型制約のみ正解 | 名前制約のみ正解 | 両方不正解 |",
        "|---|---:|---:|---:|---:|",
    ]
    for mode, values in pairs(cases).items():
        text.append(f"| {MODES[mode]} | " + " | ".join(map(str, values)) + " |")
    text += [
        "",
        "## 最終試行の失敗箇所",
        "",
        "形式には許可していない名前や構文、JSON 形式の欠落が含まれます。非公開欄は公開例に通り、追加例で失敗した問題です。",
        "",
        "| 条件 | 形式 | コンパイル | 公開例 | 非公開例 |",
        "|---|---:|---:|---:|---:|",
    ]
    for r in cases:
        last = r["summary"]["last"]
        text.append(f"| {r['title']} | " + " | ".join(str(last.get(k, 0)) for k in ERRORS) + " |")
    text += [
        "",
        "## 問題ごとの判定",
        "",
        "✓ は初回成功、↺ は再試行で成功、直 は型で一意になった式の成功です。マーク以外は最終試行で失敗した段階を表します。",
        "",
        "| 問題 | 名前制約・型情報 | 型制約・型情報 | 候補を先に選別 |",
        "|---|---|---|---|",
    ]
    lookup = {r["id"]: r for r in cases}
    for t in tasks:
        line = [f"`{t['id']}`"]
        for key in SAMPLE:
            answers = lookup[key]["rows"][t["id"]]
            final = answers[-1]["outcome"]
            if final == "pass":
                final = (
                    "直" if answers[0]["stop"] == "direct" else "✓" if len(answers) == 1 else "↺"
                )
            line.append(final)
        text.append("| " + " | ".join(line) + " |")
    text.extend(axes_study.comparison(cases))
    text.extend(axes_study.image_table(image))
    text.extend(selection_table(image))
    return "\n".join(text) + "\n"


def html(tasks, common, cases, image):
    data = {
        "tasks": tasks,
        "model": common["model"],
        "image": image,
        "conditions": cases,
        "sample": SAMPLE,
        "apis": list(proofdocs.items()),
    }
    # Model output must never end the data script or enter the DOM as markup.
    payload = (
        json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        .replace("<", r"\u003c")
        .replace(">", r"\u003e")
        .replace("&", r"\u0026")
    )
    template = (catalog.ROOT / "tools/scoreboard.html.in").read_text(encoding="utf-8")
    if template.count("__DATA__") != 1:
        raise ValueError("Missing insertion point")
    return template.replace("__DATA__", payload)


def build(check, xy):
    tasks, common, cases = read()
    axes_study.study(tasks, cases, xy, check)
    image = axes_study.images(xy, check)
    image["selection"] = selected(image)
    docs = catalog.ROOT / "docs"
    proofdocs.write(docs / "RESULTS.md", markdown(tasks, common, cases, image), check)
    proofdocs.write(docs / "index.html", html(tasks, common, cases, image), check)
    print(f"{len(tasks)} tasks, {len(cases)} conditions, {len(list(proofdocs.items()))} APIs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument(
        "--xy", action="store_true", help="regrade the additional Grid diagnostics in Emela"
    )
    args = parser.parse_args()
    build(args.check, args.xy)
