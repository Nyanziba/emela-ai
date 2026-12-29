"""Paired, local Emela code completion experiments. No model is contacted for replay."""

from __future__ import annotations

import argparse
import http.client
import json
import random
import re
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import catalog
import forms
import grade
import search
import split_plan
import vocabulary
from vocabulary import ANSWER_SCHEMA

DEFAULT_MODES = ("bare", "docs", "brief", "hint", "card")
PLANS = ("plan", "example-plan")
MODES = (*DEFAULT_MODES, "usage", *PLANS)
SYSTEM = """Emelaの関数本体に入る式を1つだけ、1行で出力してください。説明とコードフェンスは不要です。
引数の変数名と Module.fn(...) 形式の位置引数の呼び出しだけが使えます。入れ子で最大5回。定数、演算子、ループ、代入は禁止です。
Data、Grid、JsonLines はインポート済みです。Data.JsonLines の関数は JsonLines.fn と書きます。
補助関数は List.length、String.length、Map.to_list。関数を渡すときは String.length のように書きます。
必要なエラーはそのまま伝播してください。座標と添字は0始まりです。"""
SHORT_SYSTEM = """Emela. Return {"expr":"..."} with one expression. Only parameters and positional calls (max 5). No constants or operators. Use JsonLines for Data.JsonLines. Also available: List.length, String.length, Map.to_list. Indices start at 0."""
OPTIONS = {"temperature": 0, "num_predict": 96, "num_ctx": 8192}


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def materials(emela, projects):
    version, rows, cards = catalog.catalog(emela, projects)
    docs = {}
    with TemporaryDirectory(dir=catalog.TARGET) as tmp:
        for project in projects:
            dest = Path(tmp) / project.module
            catalog.output(
                [emela, "doc", str(project.root), "--format", "md", "--out-dir", str(dest)]
            )
            for path in dest.glob("*.md"):
                if path.stem in {"index", "Main"}:
                    continue
                name = project.module + ("" if path.stem == "Lib" else "." + path.stem)
                docs[name] = f"import {name}\n" + path.read_text(encoding="utf-8").strip()
    by_mode = {mode: {} for mode in MODES}
    by_mode["docs"] = docs
    by_mode["types"] = {r["name"]: r["signature"] for r in rows if r["kind"] == "fn"}
    for row in rows:
        if not row["pome"] or row["kind"] != "fn":
            continue
        for mode in ("brief", "hint", "card", "usage"):
            args = SimpleNamespace(
                brief=mode == "brief",
                hint=mode == "hint",
                usage=mode == "usage",
                test=False,
                proof=False,
                full=False,
            )
            item = search.enrich(row, cards[row["name"]], args, version)
            by_mode[mode][row["name"]] = search.format_item(item, args)
    return version, by_mode


def relevant_types(tasks, material):
    keys = {name for task in tasks for name in grade.pool(task)} | {
        "List.length",
        "String.length",
        "Std.Map.to_list",
    }
    return {key: material["types"][key] for key in sorted(keys)}


def guided_schema(task, types=None):
    if types is not None:
        pool = relevant_types([task], {"types": types})
        return forms.schema(pool, task["parameters"], task["type"])
    variables = [x.partition(":")[0].strip() for x in task["parameters"].split(",")]
    return vocabulary.schema(grade.pool(task) + sorted(grade.HELPERS), variables)


def constraint_hash(tasks, types=None):
    return digest(json.dumps([guided_schema(t, types) for t in tasks], sort_keys=True))


def extract_answer(text, structured):
    if not structured:
        return text
    try:
        value = json.loads(text)
    except ValueError:
        return ""
    if isinstance(value, dict) and set(value) == {"expr"} and isinstance(value["expr"], str):
        return value["expr"]
    return ""


def task_plan(task, types):
    sigs = relevant_types([task], {"types": types})
    return search.plan(sigs, task["parameters"], task["type"])


def direct(task, types, selection=None):
    candidate = (task_plan(task, types) if selection is None else selection)["candidate"]
    if not candidate:
        return None
    return {
        "raw": json.dumps({"expr": candidate}, separators=(",", ":")),
        "input": 0,
        "output": 0,
        "stop": "direct",
    }


def automatic(task, mode, header):
    if mode not in PLANS:
        return None
    choice = header["selection"]["decisions"].get(task["id"]) if mode == "example-plan" else None
    return direct(task, header["types"], choice)


def finished(header, task, mode, reply):
    if reply["outcome"] in {"pass", "hidden"}:
        return True
    return (
        mode == "example-plan"
        and reply["stop"] == "direct"
        and task["id"] in header["selection"]["decisions"]
    )


def validate_selection(header, tasks):
    """Check saved choices structurally. Replay also executes the public examples."""
    if "example-plan" not in header["modes"]:
        if "selection" in header:
            raise ValueError("Unexpected public example selection")
        return
    selection = header.get("selection", {})
    if set(selection) != {"manifest", "decisions"} or not re.fullmatch(
        "[0-9a-f]{64}", selection["manifest"]
    ):
        raise ValueError("Missing verification evidence for example-plan")
    decisions = selection["decisions"]
    eligible = {t["id"]: t for t in tasks if split_plan.public_example(t) is not None}
    if not isinstance(decisions, dict) or decisions.keys() != eligible.keys():
        raise ValueError("Missing or unexpected example decisions")
    for key, task in eligible.items():
        pool = {k: header["types"][k] for k in split_plan.NAMES}
        options = forms.forms(pool, task["parameters"], task["type"])
        result = decisions[key]
        choices = result["choices"]
        if (
            set(result) != {"candidate", "choices", "tested"}
            or type(result["tested"]) is not int
            or result["tested"] != len(options)
            or choices != [expr for expr in options if expr in choices]
            or result["candidate"] != (choices[0] if len(choices) == 1 else None)
        ):
            raise ValueError(f"Inconsistent example decision for {key}")


def recheck_selection(header, tasks, emela):
    if "example-plan" not in header["modes"]:
        return
    version = catalog.output([emela, "--version"]).strip()
    manifest = split_plan.verified(version)
    saved = header["selection"]
    if header["compiler"] == version and manifest != saved["manifest"]:
        raise ValueError("Changed example-plan verification evidence")
    if split_plan.decisions(emela, tasks) != saved["decisions"]:
        raise ValueError("Different public example selection")


def messages(task, mode, context, structured=False, concise=False):
    if mode == "bare":
        appendix = ""
    elif mode in PLANS:
        appendix = task_plan(task, context["types"])["context"]
    elif mode == "docs":
        roots = sorted({name.rsplit(".", 1)[0] for name in grade.pool(task)})
        appendix = "\n\n".join(context["docs"][k] for k in roots)
    else:
        appendix = "\n\n".join(context[mode][k] for k in grade.pool(task))
    args, expected = task["cases"][0]
    prompt = (
        f"{task['goal']}\nanswer({task['parameters']}) -> {task['type']}\n"
        f"例  answer({args}) == {expected}\n"
    )
    if concise:
        if not structured:
            raise ValueError("Concise prompts require JSON output")
        return [
            {
                "role": "system",
                "content": 'Emela. Choose one expression. Positional calls. JSON {"expr":"..."}.'
                if mode in PLANS
                else SHORT_SYSTEM,
            },
            {"role": "user", "content": (prompt + appendix).rstrip()},
        ]
    if appendix:
        prompt += "\n参照資料\n" + appendix + "\n"
    prompt += "\nanswer の本体に入る式だけを出力してください。"
    system = SYSTEM
    if structured:
        system = system.replace(
            "1行で出力してください。", "JSONオブジェクトの expr という文字列で返してください。"
        )
        prompt += '\n返答形式  {"expr":"式"}'
    return [{"role": "system", "content": system}, {"role": "user", "content": prompt}]


def request(port, path, data=None):
    # A fixed loopback address, no proxy, no redirect and no credentials.
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=180)
    try:
        body = None if data is None else json.dumps(data, ensure_ascii=False).encode()
        connection.request(
            "GET" if data is None else "POST", path, body, {"Content-Type": "application/json"}
        )
        response = connection.getresponse()
        raw = response.read(2_000_001)
        if response.status != 200 or len(raw) > 2_000_000:
            raise RuntimeError(f"Ollama HTTP {response.status}: {raw[:180]!r}")
        info = json.loads(raw)
        if not isinstance(info, dict) or "error" in info:
            raise RuntimeError(f"Ollama response error: {str(info)[:160]}")
        return info
    finally:
        connection.close()


def local_model(port, tag):
    if "cloud" in tag.lower():
        raise ValueError("Use a locally installed model")
    models = request(port, "/api/tags").get("models", [])
    match = next((m for m in models if m.get("name") == tag), None)
    if not match or not match.get("digest") or match.get("remote_model"):
        raise ValueError(f"Install a local model first and specify the exact tag: {tag}")
    info = request(port, "/api/show", {"model": tag})
    if info.get("remote_model") or info.get("remote_host") or match.get("remote_host"):
        raise ValueError("Remote inference is disabled")
    return {
        "name": tag,
        "digest": match["digest"],
        "quantization": match.get("details", {}).get("quantization_level"),
        "ollama": request(port, "/api/version")["version"],
    }


def options(args):
    return {**OPTIONS, **({"stop": args.stop} if args.stop else {})}


def chat(args, dialog, task, types=None):
    info = request(
        args.port,
        "/api/chat",
        {
            "model": args.model,
            "messages": dialog,
            "stream": False,
            "keep_alive": "10m",
            "options": {**options(args), "seed": args.seed},
            **(
                {"format": guided_schema(task, types) if args.guided else ANSWER_SCHEMA}
                if args.structured
                else {}
            ),
        },
    )
    if info.get("done") is not True or info.get("model") != args.model:
        raise ValueError(
            f"Unexpected response for {task['id']}, model={info.get('model')!r} "
            f"done={info.get('done')!r}, stop={info.get('done_reason')!r}, "
            f"tokens={info.get('eval_count')!r}. Retry the same command with --resume."
        )
    prompt, completion = info.get("prompt_eval_count"), info.get("eval_count")
    if not all(type(n) is int and n > 0 for n in (prompt, completion)):
        raise ValueError("Real token counts required")
    if prompt + completion >= OPTIONS["num_ctx"]:
        raise ValueError("Context window exhausted")
    message = info["message"]["content"]
    if not isinstance(message, str):
        raise TypeError("Expected model text")
    return {
        "raw": message,
        "input": prompt,
        "output": completion,
        "stop": info.get("done_reason", "unknown"),
    }


def message_hash(dialog):
    return digest(json.dumps(dialog, ensure_ascii=False, sort_keys=True))


def repair(dialog, attempt):
    return dialog + [
        {"role": "assistant", "content": attempt["raw"]},
        {
            "role": "user",
            "content": "公開テストの結果を踏まえて修正し、式だけを出力してください。\n"
            + attempt["feedback"],
        },
    ]


def schedule(tasks, modes, seed):
    rng = random.Random(seed)
    for task in tasks:
        order = list(modes)
        rng.shuffle(order)
        for mode in order:
            yield task, mode


def run(args, emela, tasks):
    projects = catalog.select()
    version, material = materials(emela, projects)
    if "example-plan" in args.modes:
        manifest = split_plan.verified(version)
        decisions = split_plan.decisions(emela, tasks)
    model = local_model(args.port, args.model)
    reference_count = grade.references(emela, tasks)
    print(f"Validated {len(tasks)} tasks, {reference_count} reference checks", flush=True)
    plan = list(schedule(tasks, args.modes, args.seed))
    prompts = [messages(t, mode, material, args.structured, args.concise) for t, mode in plan]
    header = {
        "schema": 1,
        "compiler": version,
        "model": model,
        "seed": args.seed,
        "options": options(args),
        "modes": args.modes,
        "attempts": args.attempts,
        "tasks": [t["id"] for t in tasks],
        "task_digest": digest(grade.SUITES[args.suite].read_text(encoding="utf-8")),
        "sources": {p.module: p.source_hashes() for p in projects},
        "prompts": digest("".join(message_hash(dialog) for dialog in prompts)),
    }
    if args.suite != "core":
        header["suite"] = args.suite
    if args.structured:
        header["format"] = ANSWER_SCHEMA
    if args.concise:
        header["concise"] = True
    if args.typed:
        header["types"] = relevant_types(tasks, material)
    if "example-plan" in args.modes:
        header["selection"] = {"manifest": manifest, "decisions": decisions}
        validate_selection(header, tasks)
    if args.guided:
        header["vocabulary"] = constraint_hash(tasks, header.get("types"))
    output = args.output
    if output.exists() and not args.resume:
        raise ValueError(f"Refusing to overwrite {output}. Use --resume or another --output.")
    report = catalog.read_json(output) if output.exists() else {"header": header, "runs": []}
    if report.get("header") != header:
        raise ValueError("A resumed run must use identical tasks, prompts, sources and options")
    existing = report["runs"]
    if existing:
        validate(report, tasks, complete=False)
        check_dialogs(report, prompts)
    for index, ((task, mode), dialog) in enumerate(zip(plan, prompts)):
        if index < len(existing):
            continue
        attempts = []
        for _ in range(args.attempts):
            result = automatic(task, mode, header) if not attempts else None
            if result is None:
                result = chat(args, dialog, task, header.get("types"))
            result.update(grade.grade(task, extract_answer(result["raw"], args.structured), emela))
            result["prompt_hash"] = message_hash(dialog)
            attempts.append(result)
            if finished(header, task, mode, result):
                break
            dialog = repair(dialog, result)
        record = {"task": task["id"], "mode": mode, "attempts": attempts}
        existing.append(record)
        catalog.write_json(output, report)
        print(
            f"{index + 1}/{len(plan)} {mode} {task['id']} {attempts[-1]['outcome']} "
            f"({len(attempts)} attempts)",
            flush=True,
        )
    if local_model(args.port, args.model) != model:
        raise ValueError("The model changed during evaluation")
    validate(report, tasks)
    check_dialogs(report, prompts)
    return report


def check_dialogs(report, prompts):
    if digest("".join(message_hash(d) for d in prompts)) != report["header"]["prompts"]:
        raise ValueError("Different prompts")
    for record, dialog in zip(report["runs"], prompts):
        for i, a in enumerate(record["attempts"]):
            if a["prompt_hash"] != message_hash(dialog):
                raise ValueError(f"Changed prompt for {record['task']} / {record['mode']}")
            if i + 1 < len(record["attempts"]):
                dialog = repair(dialog, a)


def validate(report, tasks, complete=True):
    header, runs = report["header"], report["runs"]
    if "concise" in header and ("format" not in header or header["concise"] is not True):
        raise ValueError("Invalid prompt configuration")
    if "format" in header and header["format"] != ANSWER_SCHEMA:
        raise ValueError("Unexpected response format")
    if "types" in header and ("vocabulary" not in header or not isinstance(header["types"], dict)):
        raise ValueError("Unexpected typed signatures")
    if "vocabulary" in header and (
        "format" not in header
        or header["vocabulary"] != constraint_hash(tasks, header.get("types"))
    ):
        raise ValueError("Different output constraints")
    if header["schema"] != 1 or header["task_digest"] != digest(
        grade.SUITES[header.get("suite", "core")].read_text(encoding="utf-8")
    ):
        raise ValueError("Different evaluation suite")
    if header["tasks"] != [t["id"] for t in tasks] or not tasks:
        raise ValueError("Unknown or repeated tasks")
    modes = header["modes"]
    if not modes or len(set(modes)) != len(modes) or set(modes) - set(MODES):
        raise ValueError("Invalid modes")
    expected = [(t["id"], m) for t, m in schedule(tasks, modes, header["seed"])]
    if [(r["task"], r["mode"]) for r in runs] != (expected if complete else expected[: len(runs)]):
        raise ValueError("Missing, duplicate or reordered trial")
    if header["attempts"] not in (1, 2, 3):
        raise ValueError("Invalid attempt cap")
    if any(m in PLANS for m in modes) and "types" not in header:
        raise ValueError("Planning requires public signatures")
    validate_selection(header, tasks)
    by_id = {t["id"]: t for t in tasks}
    plan_hashes = {}
    for row in runs:
        expected_direct = automatic(by_id[row["task"]], row["mode"], header)
        attempts = row["attempts"]
        if not 1 <= len(attempts) <= header["attempts"]:
            raise ValueError("Invalid number of attempts")
        if row["mode"] in PLANS:
            initial = attempts[0]["prompt_hash"]
            if plan_hashes.setdefault(row["task"], initial) != initial:
                raise ValueError("Paired planning prompts differ")
        for i, a in enumerate(attempts):
            if not isinstance(a.get("raw"), str) or not isinstance(a.get("prompt_hash"), str):
                raise TypeError("Missing raw reply or prompt digest")
            if i == 0 and expected_direct:
                if any(a.get(k) != v for k, v in expected_direct.items()) or any(
                    type(a[k]) is not int for k in ("input", "output")
                ):
                    raise ValueError("Automatic candidate differs from the selected expression")
            elif (
                ("selection" in header and not isinstance(a.get("stop"), str))
                or a.get("stop") == "direct"
                or not all(type(a[k]) is int and a[k] > 0 for k in ("input", "output"))
            ):
                raise ValueError("Invalid token counts")
            if a["outcome"] not in {"format", "example", "compile", "hidden", "pass"}:
                raise ValueError("Invalid outcome")
            terminal = finished(header, by_id[row["task"]], row["mode"], a)
            if (terminal or i + 1 == header["attempts"]) != (i + 1 == len(attempts)):
                raise ValueError("Unexpected retry decision")


def verify_sources(header):
    if header["sources"] != {p.module: p.source_hashes() for p in catalog.select()}:
        raise ValueError("The Pome sources differ from the recorded experiment")


def replay(report, tasks, emela):
    verify_sources(report["header"])
    recheck_selection(report["header"], tasks, emela)
    same_version = catalog.output([emela, "--version"]).strip() == report["header"]["compiler"]
    by_id = {t["id"]: t for t in tasks}
    structured = "format" in report["header"]
    count = 0
    for run in report["runs"]:
        task = by_id[run["task"]]
        for attempt in run["attempts"]:
            result = grade.grade(task, extract_answer(attempt["raw"], structured), emela)
            if (
                result["outcome"] != attempt["outcome"]
                or result.get("code") != attempt.get("code")
                or (same_version and result.get("feedback") != attempt.get("feedback"))
            ):
                raise ValueError(f"Replay mismatch for {run['task']} {run['mode']}: {result}")
            count += 1
    print(f"Offline replay: {count} recorded answers matched.")


def metrics(report):
    result = {}
    for mode in report["header"]["modes"]:
        trials = [r["attempts"] for r in report["runs"] if r["mode"] == mode]
        passed = sum(t[-1]["outcome"] == "pass" for t in trials)
        first = sum(t[0]["outcome"] == "pass" for t in trials)
        tokens = {key: sum(a[key] for t in trials for a in t) for key in ("input", "output")}
        total = sum(tokens.values())
        result[mode] = {
            "n": len(trials),
            "direct": sum(t[0].get("stop") == "direct" for t in trials),
            "first": first,
            "passed": passed,
            "retries": sum(len(t) - 1 for t in trials),
            **tokens,
            "total": total,
            "per_success": round(total / passed, 1) if passed else None,
            "last": dict(Counter(t[-1]["outcome"] for t in trials)),
        }
        if "selection" in report["header"]:
            result[mode]["calls"] = sum(a["stop"] != "direct" for t in trials for a in t)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    op = parser.add_mutually_exclusive_group()
    op.add_argument("--run", action="store_true", help="query local Ollama")
    op.add_argument("--prompts", type=Path, help="rebuild and compare prompt digests offline")
    op.add_argument("--replay", type=Path, help="recompile saved answers without a model")
    op.add_argument("--report", type=Path, help="summarize saved counts offline")
    op.add_argument("--reference", action="store_true", help="check the reference answers")
    parser.add_argument("--model", default="qwen2.5-coder:3b")
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--stop", action="append", help="literal Ollama stop sequence (repeatable)")
    parser.add_argument("--attempts", type=int, choices=(1, 2, 3), default=2)
    parser.add_argument(
        "--suite", choices=tuple(grade.SUITES), help="select core, image-coordinate or update tasks"
    )
    parser.add_argument("--task", action="append", dest="tasks", help="select one or more task IDs")
    parser.add_argument("--modes", nargs="+", choices=MODES, default=list(DEFAULT_MODES))
    parser.add_argument("--output", type=Path, default=catalog.TARGET / "evaluation.json")
    parser.add_argument(
        "--structured", action="store_true", help="constrain Ollama to a JSON object with expr"
    )
    parser.add_argument(
        "--guided",
        action="store_true",
        help="structured output restricted to the task API vocabulary",
    )
    parser.add_argument(
        "--typed", action="store_true", help="guide one- and two-call replies using public types"
    )
    parser.add_argument("--concise", action="store_true", help="shorter instructions, JSON output")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    args.guided = args.guided or args.typed
    args.structured = args.structured or args.guided or args.concise
    if any(m in PLANS for m in args.modes) and not args.typed:
        parser.error("Planning needs --typed")
    if args.stop and not all(args.stop):
        parser.error("Stop sequences must be nonempty")
    if args.guided and "bare" in args.modes:
        parser.error("Choose explicit --modes without bare, which has no API candidates")
    try:
        path = args.report or args.replay or args.prompts
        if path:
            data = catalog.read_json(path)
            suite = data["header"].get("suite", "core")
            if args.suite and args.suite != suite:
                raise ValueError("Different task suite in the selected report")
            all_tasks = grade.load(suite)
            tasks = [t for t in all_tasks if t["id"] in data["header"]["tasks"]]
            validate(data, tasks)
            if args.prompts:
                header = data["header"]
                verify_sources(header)
                version, material = materials(catalog.compiler(), catalog.select())
                if version != header["compiler"]:
                    raise ValueError("Use the compiler version recorded by the run")
                if "types" in header and relevant_types(tasks, material) != header["types"]:
                    raise ValueError("The compiler produced different signatures")
                recheck_selection(header, tasks, catalog.compiler())
                plan = schedule(tasks, header["modes"], header["seed"])
                dialogs = [
                    messages(t, m, material, "format" in header, header.get("concise", False))
                    for t, m in plan
                ]
                check_dialogs(data, dialogs)
                print("All prompt hashes matched.")
            if args.replay:
                replay(data, tasks, catalog.compiler())
        else:
            args.suite = args.suite or "core"
            all_tasks = grade.load(args.suite)
            tasks = [t for t in all_tasks if not args.tasks or t["id"] in args.tasks]
            if (
                not tasks
                or (args.tasks and len(tasks) != len(args.tasks))
                or len(set(args.modes)) != len(args.modes)
            ):
                parser.error("Check task names and repeated modes")
            if not 1 <= args.port <= 65535:
                parser.error("Invalid port")
            if not args.run:
                print(
                    f"{len(tasks)} references, {grade.references(catalog.compiler(), tasks)} checks passed"
                )
                return 0
            data = run(args, catalog.compiler(), tasks)
        print(json.dumps(metrics(data), ensure_ascii=False, indent=2))
        return 0
    except (
        OSError,
        ValueError,
        RuntimeError,
        KeyError,
        TypeError,
        http.client.HTTPException,
    ) as err:
        print(str(err), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
