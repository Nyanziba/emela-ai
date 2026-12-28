"""Preserve emela check's outcome and the compiler's suggested repairs."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import catalog


def from_text(text):
    # 0.29.2 predates "emela compiler check". Use only primary messages and help.
    clean = re.sub(r"\x1b\[[0-9;]*m", "", text)
    for part in re.split(r"(?m)(?=^(?:error|warning)(?:\[|:))", clean):
        head = re.match(r"(error|warning)(?:\[(\w+)\])?: (.+)", part)
        if head is None:
            continue
        where = re.search(r"\[ ([^\n]+:\d+:\d+) \]", part)
        yield {
            "severity": head[1],
            "code": head[2],
            "message": head[3],
            "at": where[1] if where else "",
            "notes": re.findall(r"= (help: .+)", part),
        }


def from_json(data):
    if data.get("api") != 1:
        raise ValueError("Unsupported diagnostic schema. Use emela check")
    project = data.get("project") or {}
    for notice in data["diagnostics"]:
        where = notice.get("location") or {}
        at = where.get("path", "")
        if at and project.get("base") and Path(at).is_absolute():
            at = os.path.relpath(at, project["base"])
        start = where.get("start")
        if start:
            at += f":{start['line']}:{start['column']}"
        yield {
            "severity": notice["severity"],
            "code": notice.get("code"),
            "message": notice["message"],
            "at": at,
            "notes": [n for n in notice.get("notes", []) if n.startswith("help:")],
        }


def check(emela, path, limit, as_json, projects):
    if path == "-":
        code = sys.stdin.read()
        if not code.strip():
            raise ValueError("Expected an Emela source module on stdin")
        catalog.TARGET.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=catalog.TARGET, prefix="snippet-") as tmp:
            folder = Path(tmp)
            catalog.prepare_consumer(folder, projects)
            (folder / "src/main.emel").write_text(code, encoding="utf-8")
            return check_project(emela, folder, limit, as_json)
    return check_project(emela, Path(path), limit, as_json)


def check_project(emela, path, limit, as_json):
    machine = bool(re.search(r"(?m)^\s+compiler\s", catalog.output([emela, "--help"])))
    args = [emela] + (["compiler"] if machine else []) + ["check", str(Path(path).resolve())]
    result = subprocess.run(args, text=True, check=False, capture_output=True, encoding="utf-8")
    if machine and result.stdout.lstrip().startswith("{"):
        data = json.loads(result.stdout)
        errors = list(from_json(data))
        code = result.returncode or int(not data["ok"])
    else:
        errors = list(from_text(result.stderr))
        code = result.returncode
    if not errors and (code or result.stderr.strip()):
        print(result.stderr or result.stdout or "emela check failed", file=sys.stderr, end="")
        return code or 2
    errors.sort(key=lambda d: d["severity"] != "error")
    first = errors[:limit]
    for row in first:
        missing = re.search(r"module `[^`]+` has no `(\w+)`", row["message"])
        if missing and not row["notes"]:
            row["notes"].append(f"./api {missing[1]}")
    if as_json:
        print(
            json.dumps(
                {"ok": not code, "total": len(errors), "diagnostics": first}, ensure_ascii=False
            )
        )
    elif not errors:
        print("ok")
    else:
        for row in first:
            print(
                " ".join(
                    x for x in (row["at"], row["code"] or row["severity"], row["message"]) if x
                )
            )
            for note in row["notes"]:
                print(note)
        if len(errors) > limit:
            print(f"+{len(errors) - limit} more")
    return code
