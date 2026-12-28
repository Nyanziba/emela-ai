"""A/B benchmark grading and reporting harness for emela-ai."""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import catalog
import diagnostics

ROOT = catalog.ROOT
DEFAULT_TASKS = ROOT / "bench/ab_tasks.json"
TASKS_SCHEMA_VERSION = 1
MODES = ("baseline", "enhanced")
STAGES = ("compile", "public", "hidden", "infra", "pass")
SUBPROCESS_TIMEOUT = 20
MAX_OUTPUT_BYTES = 16 * 1024
ENHANCED_DIAG_LIMIT = 3

REQUIRED_STRING_FIELDS = (
    "id",
    "title",
    "signature",
    "prompt",
    "public_test_baseline",
    "public_test_enhanced",
    "hidden_test",
    "reference_solution",
)
REQUIRED_TASK_FIELDS = (*REQUIRED_STRING_FIELDS, "brief_apis")

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
_FENCE_RE = re.compile(
    r"^```[ \t]*([A-Za-z0-9_-]*)[ \t]*\r?\n(.*?)^```[ \t]*$",
    re.MULTILINE | re.DOTALL,
)
_EMELA_LANGS = {"emela", "emel", ""}
_PUB_FN_RE = re.compile(r"\bpub\s+fn\b")
_TEST_FN_RE = re.compile(r"(?m)^[ \t]*@test\b")
_TEST_OK_RE = re.compile(
    r"(?m)^test result: ok\.\s+(\d+)\s+passed;\s+0 failed(?:;\s+0 filtered out)?[ \t]*$"
)

_FORBIDDEN_STD_MODULES = ("FileSystem", "Http", "Process", "Env")
_DIRECT_POLICY_RE = re.compile(
    r"\bStd\.(?:FileSystem|Http|Process|Env)\b|@(?:external|intrinsic)\b"
)
_IMPORT_STD_BRACE_RE = re.compile(r"\bimport\s+Std\.\{([^}]*)\}")
_MACHINE_CACHE = {}


def is_pass(compile_ok, public_ok, hidden_ok):
    """Canonical pass predicate: compile, public, and hidden must all be True."""
    return compile_ok is True and public_ok is True and hidden_ok is True


def _strip_ansi(text):
    return _ANSI_RE.sub("", text or "")


def _unique_codes(items):
    return list(dict.fromkeys(code for code in items if code))


def _decode_stream(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def _truncate_text(text, max_bytes=MAX_OUTPUT_BYTES):
    if not text:
        return ""
    raw = text.encode("utf-8", errors="replace")
    if len(raw) <= max_bytes:
        return text
    marker = "\n...[truncated]"
    budget = max(0, max_bytes - len(marker.encode("utf-8")))
    return raw[:budget].decode("utf-8", errors="ignore") + marker


def _combine_streams(stdout, stderr, truncate=True):
    out = _decode_stream(stdout).strip()
    err = _decode_stream(stderr).strip()
    combined = f"{out}\n{err}" if (out and err) else (err or out)
    return _truncate_text(combined) if truncate else combined


def _strip_comments(source):
    """Strip Emela `#` line comments outside string literals."""
    out = []
    i = 0
    n = len(source)
    in_string = False
    triple = False
    while i < n:
        ch = source[i]
        if in_string:
            if triple:
                if source[i : i + 3] == '"""':
                    out.append('"""')
                    i += 3
                    in_string = False
                    triple = False
                else:
                    out.append(ch)
                    i += 1
            else:
                out.append(ch)
                if ch == "\\" and i + 1 < n:
                    i += 1
                    out.append(source[i])
                elif ch == '"':
                    in_string = False
                i += 1
        else:
            if source[i : i + 3] == '"""':
                in_string = True
                triple = True
                out.append('"""')
                i += 3
            elif ch == '"':
                in_string = True
                triple = False
                out.append(ch)
                i += 1
            elif ch == "#":
                while i < n and source[i] != "\n":
                    i += 1
            else:
                out.append(ch)
                i += 1
    return "".join(out)


def check_code_policy(code):
    """Return forbidden host/FFI references found outside comments, or []."""
    stripped = _strip_comments(code)
    cleaned = re.sub(r"\s*\.\s*", ".", stripped)
    cleaned = re.sub(r"@\s+", "@", cleaned)
    hits = []
    for match in _DIRECT_POLICY_RE.finditer(cleaned):
        token = match.group(0)
        if token not in hits:
            hits.append(token)
    for match in _IMPORT_STD_BRACE_RE.finditer(cleaned):
        body = match.group(1)
        for mod in _FORBIDDEN_STD_MODULES:
            if re.search(rf"\b{mod}\b", body):
                token = f"Std.{mod}"
                if token not in hits:
                    hits.append(token)
    return hits


def _count_test_fns(source):
    return len(_TEST_FN_RE.findall(_strip_comments(source or "")))


def _parse_test_ok(output, expected_min=1, expected_exact=None):
    matches = list(_TEST_OK_RE.finditer(output or ""))
    if not matches:
        return False
    passed = int(matches[-1].group(1))
    if passed <= 0 or passed < expected_min:
        return False
    if expected_exact is not None and passed != expected_exact:
        return False
    return True


def _error_codes_from_rows(rows):
    return _unique_codes(
        row.get("code")
        for row in rows
        if isinstance(row, dict)
        and row.get("severity") == "error"
        and row.get("code")
    )


def _error_codes_from_text(text):
    return _error_codes_from_rows(list(diagnostics.from_text(text or "")))


def load_tasks(path=None):
    """Load and validate the benchmark task list from JSON."""
    target = Path(path) if path is not None else DEFAULT_TASKS
    raw = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Expected a JSON object in {target}")
    version = raw.get("version")
    if type(version) is not int or version != TASKS_SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported tasks schema version {version!r} in {target}; expected {TASKS_SCHEMA_VERSION}"
        )
    tasks = raw.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        raise ValueError(f"Expected a non-empty 'tasks' list in {target}")
    seen = set()
    validated = []
    for item in tasks:
        if not isinstance(item, dict):
            raise ValueError(f"Invalid task entry in {target}")
        missing = [key for key in REQUIRED_TASK_FIELDS if key not in item]
        if missing:
            raise ValueError(f"Task in {target} missing fields: {', '.join(missing)}")
        for key in REQUIRED_STRING_FIELDS:
            val = item[key]
            if not isinstance(val, str) or not val.strip():
                raise ValueError(f"Task field {key!r} in {target} must be a non-empty string")
        brief_apis = item["brief_apis"]
        if (
            not isinstance(brief_apis, list)
            or not brief_apis
            or any(not isinstance(api, str) or not api.strip() for api in brief_apis)
        ):
            raise ValueError(
                f"Task {item['id']!r} in {target} must have a non-empty 'brief_apis' list of strings"
            )
        task_id = item["id"]
        if task_id in seen:
            raise ValueError(f"Duplicate task id: {task_id!r}")
        seen.add(task_id)
        validated.append(item)
    return validated


def task_by_id(tasks, task_id):
    for task in tasks:
        if task["id"] == task_id:
            return task
    raise ValueError(f"Unknown task id: {task_id}")


def extract_code(text):
    """Extract candidate Emela code from line-anchored fenced blocks, else stripped text."""
    if not isinstance(text, str):
        raise TypeError("Expected source text as a string")
    blocks = [(lang.lower(), body.strip()) for lang, body in _FENCE_RE.findall(text)]
    if not blocks:
        return text.strip()
    emela_pub = [body for lang, body in blocks if lang in _EMELA_LANGS and _PUB_FN_RE.search(body)]
    if emela_pub:
        return emela_pub[-1]
    any_pub = [body for _, body in blocks if _PUB_FN_RE.search(body)]
    if any_pub:
        return any_pub[-1]
    emela_any = [body for lang, body in blocks if lang in {"emela", "emel"}]
    if emela_any:
        return emela_any[-1]
    return blocks[-1][1]


def _run_subprocess(args, cwd, timeout=SUBPROCESS_TIMEOUT):
    try:
        proc = subprocess.run(
            args,
            cwd=cwd,
            text=True,
            check=False,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        return {
            "returncode": None,
            "stdout": _truncate_text(_decode_stream(exc.stdout)),
            "stderr": _truncate_text(_decode_stream(exc.stderr)),
            "timed_out": True,
            "infra_error": False,
            "error": f"Command timed out after {timeout}s",
        }
    except OSError as exc:
        return {
            "returncode": None,
            "stdout": "",
            "stderr": _truncate_text(str(exc)),
            "timed_out": False,
            "infra_error": True,
            "error": f"Infrastructure error executing {args[0]}: {exc}",
        }

    stdout = _decode_stream(proc.stdout)
    stderr = _decode_stream(proc.stderr)
    infra_error = proc.returncode < 0
    err_msg = f"Process terminated by signal {-proc.returncode}" if infra_error else ""
    return {
        "returncode": proc.returncode,
        "stdout": stdout,
        "stderr": stderr,
        "timed_out": False,
        "infra_error": infra_error,
        "error": err_msg,
    }


def _supports_compiler_check(emela):
    if emela not in _MACHINE_CACHE:
        res = _run_subprocess([emela, "--help"], cwd=ROOT)
        if res["timed_out"] or res["infra_error"] or res["returncode"] != 0:
            detail = (
                res["error"]
                or _combine_streams(res["stdout"], res["stderr"])
                or "emela --help failed"
            )
            raise RuntimeError(detail)
        _MACHINE_CACHE[emela] = bool(re.search(r"(?m)^\s+compiler\s", res["stdout"]))
    return _MACHINE_CACHE[emela]


def _with_trailing_newline(source):
    return source if not source or source.endswith("\n") else source + "\n"


def _has_explicit_type_args(folder, rows):
    root = Path(folder).resolve()
    for row in rows:
        if not isinstance(row, dict) or row.get("severity") != "error":
            continue
        if row.get("code") not in (None, "E1109"):
            continue
        detail = diagnostics.parse_detail(
            row,
            source_line=diagnostics._source_line_at(root, row.get("at", "")),
        )
        if detail and detail.get("kind") == "explicit_type_args":
            return True
    return False


def _check_compile(emela, folder, mode, projects=None):
    if mode == "baseline":
        res = _run_subprocess([emela, "check", "."], cwd=folder)
        if res["timed_out"]:
            partial = _strip_ansi(_combine_streams(res["stdout"], res["stderr"]))
            msg = f"Compile check timed out after {SUBPROCESS_TIMEOUT}s."
            if partial:
                msg += f"\n{partial}"
            return False, _truncate_text(msg), [], True, False, False
        if res["infra_error"]:
            partial = _strip_ansi(_combine_streams(res["stdout"], res["stderr"]))
            msg = res["error"] + (f"\n{partial}" if partial else "")
            return False, _truncate_text(msg), [], False, True, False
        if res["returncode"] == 0:
            return True, "", [], False, False, False
        raw_full = _strip_ansi(_combine_streams(res["stdout"], res["stderr"], truncate=False))
        errors = list(diagnostics.from_text(raw_full))
        codes = _error_codes_from_rows(errors)
        explicit_type_args = _has_explicit_type_args(folder, errors)
        return (
            False,
            _truncate_text(raw_full) or "emela check failed",
            codes,
            False,
            False,
            explicit_type_args,
        )

    machine = _supports_compiler_check(emela)
    args = [emela] + (["compiler"] if machine else []) + ["check", "."]
    res = _run_subprocess(args, cwd=folder)
    if res["timed_out"]:
        partial = _strip_ansi(_combine_streams(res["stdout"], res["stderr"]))
        msg = f"Compile check timed out after {SUBPROCESS_TIMEOUT}s."
        if partial:
            msg += f"\n{partial}"
        return False, _truncate_text(msg), [], True, False, False
    if res["infra_error"]:
        partial = _strip_ansi(_combine_streams(res["stdout"], res["stderr"]))
        msg = res["error"] + (f"\n{partial}" if partial else "")
        return False, _truncate_text(msg), [], False, True, False

    raw_full = _strip_ansi(_combine_streams(res["stdout"], res["stderr"], truncate=False))
    if machine and res["stdout"].lstrip().startswith("{"):
        try:
            data = json.loads(res["stdout"])
            errors = list(diagnostics.from_json(data))
        except (json.JSONDecodeError, ValueError, KeyError, TypeError) as exc:
            return (
                False,
                _truncate_text(f"Infrastructure error parsing compiler diagnostics: {exc}"),
                [],
                False,
                True,
                False,
            )
        rc = res["returncode"] or int(not data.get("ok", False))
    else:
        errors = list(diagnostics.from_text(raw_full))
        rc = res["returncode"]

    if rc == 0:
        return True, "", [], False, False, False

    errors.sort(key=lambda row: row.get("severity") != "error")
    codes = _error_codes_from_rows(errors)
    shown = errors[:ENHANCED_DIAG_LIMIT]
    root = Path(folder).resolve()
    details = [
        diagnostics.parse_detail(
            row,
            source_line=(
                diagnostics._source_line_at(root, row.get("at", ""))
                if row.get("code") in (None, "E1109")
                else None
            ),
        )
        for row in shown
    ]
    explicit_type_args = any(
        row.get("severity") == "error" and detail and detail.get("kind") == "explicit_type_args"
        for row, detail in zip(shown, details)
    ) or _has_explicit_type_args(folder, errors[ENHANCED_DIAG_LIMIT:])
    rows, cards = diagnostics._load_catalog(emela, shown, projects, details)
    for row, detail in zip(shown, details):
        diagnostics.enrich(row, rows, cards, detail=detail)

    lines = []
    if shown:
        for row in shown:
            header = " ".join(
                part
                for part in (
                    row.get("at"),
                    row.get("code") or row.get("severity"),
                    row.get("message"),
                )
                if part
            )
            if header:
                lines.append(header)
            for note in row.get("notes") or []:
                lines.append(note)
            fix = diagnostics._text_fix(row)
            if fix:
                lines.append(f"fix: {fix}")
        if len(errors) > ENHANCED_DIAG_LIMIT:
            lines.append(f"+{len(errors) - ENHANCED_DIAG_LIMIT} more")
    else:
        lines.append(_truncate_text(raw_full) or "emela check failed")

    return False, _truncate_text("\n".join(lines)), codes, False, False, explicit_type_args


def _result_dict(
    task_id,
    mode,
    stage,
    compile_ok,
    public_ok,
    hidden_ok,
    feedback="",
    error_codes=None,
    timed_out=False,
    infra_error=False,
    explicit_type_args=False,
):
    return {
        "task": task_id,
        "mode": mode,
        "stage": stage,
        "compile_ok": compile_ok,
        "public_ok": public_ok,
        "hidden_ok": hidden_ok,
        "timed_out": timed_out,
        "infra_error": infra_error,
        "explicit_type_args": explicit_type_args,
        "feedback": feedback,
        "error_codes": list(error_codes or []),
    }


def grade_solution(emela, task, code, mode, projects=None):
    """Grade candidate code for a task in baseline or enhanced mode without leaking hidden tests."""
    if mode not in MODES:
        raise ValueError(f"Unsupported mode {mode!r}; expected one of {MODES}")

    violations = check_code_policy(code)
    if violations:
        joined = ", ".join(violations)
        return _result_dict(
            task["id"],
            mode,
            "compile",
            False,
            False,
            False,
            feedback=f"Policy violation: forbidden host/FFI reference(s): {joined}",
            error_codes=["POLICY"],
        )

    try:
        selected = projects if projects is not None else catalog.select()
        catalog.TARGET.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=catalog.TARGET, prefix="eval-") as tmp:
            folder = Path(tmp)
            catalog.prepare_consumer(folder, selected)
            (folder / "src/lib.emel").write_text(_with_trailing_newline(code), encoding="utf-8")

            (
                compile_ok,
                compile_feedback,
                codes,
                comp_timeout,
                comp_infra,
                explicit_type_args,
            ) = _check_compile(emela, folder, mode, selected)
            if comp_infra:
                return _result_dict(
                    task["id"],
                    mode,
                    "infra",
                    False,
                    False,
                    False,
                    feedback=compile_feedback,
                    error_codes=codes,
                    infra_error=True,
                )
            if not compile_ok:
                return _result_dict(
                    task["id"],
                    mode,
                    "compile",
                    False,
                    False,
                    False,
                    feedback=compile_feedback,
                    error_codes=codes,
                    timed_out=comp_timeout,
                    explicit_type_args=explicit_type_args,
                )

            code_tests = _count_test_fns(code)
            test_dir = folder / "test"
            test_dir.mkdir(exist_ok=True)
            pub_key = "public_test_baseline" if mode == "baseline" else "public_test_enhanced"
            pub_source = task[pub_key]
            pub_path = test_dir / "public_test.emel"
            pub_path.write_text(_with_trailing_newline(pub_source), encoding="utf-8")
            pub_res = _run_subprocess(
                [emela, "test", "--target", "js", "--reporter", "plain", "."],
                cwd=folder,
            )
            pub_path.unlink(missing_ok=True)
            pub_raw_full = _strip_ansi(
                _combine_streams(pub_res["stdout"], pub_res["stderr"], truncate=False)
            )
            public_out = _truncate_text(pub_raw_full)

            if pub_res["infra_error"]:
                msg = pub_res["error"] + (f"\n{public_out}" if public_out else "")
                return _result_dict(
                    task["id"],
                    mode,
                    "infra",
                    False,
                    False,
                    False,
                    feedback=_truncate_text(msg),
                    error_codes=codes,
                    infra_error=True,
                )

            if pub_res["timed_out"]:
                msg = f"Public tests timed out after {SUBPROCESS_TIMEOUT}s."
                if public_out:
                    msg += f"\n{public_out}"
                return _result_dict(
                    task["id"],
                    mode,
                    "public",
                    True,
                    False,
                    False,
                    feedback=_truncate_text(msg),
                    error_codes=codes,
                    timed_out=True,
                )

            pub_expected = _count_test_fns(pub_source)
            public_ok = pub_res["returncode"] == 0 and _parse_test_ok(
                pub_raw_full,
                expected_min=max(1, pub_expected),
                expected_exact=(pub_expected + code_tests if pub_expected > 0 else None),
            )
            if not public_ok and not codes:
                codes = _error_codes_from_text(pub_raw_full)

            shutil.rmtree(test_dir, ignore_errors=True)
            test_dir.mkdir(exist_ok=True)
            hid_source = task["hidden_test"]
            hid_path = test_dir / "hidden_test.emel"
            hid_path.write_text(_with_trailing_newline(hid_source), encoding="utf-8")
            hid_res = _run_subprocess(
                [emela, "test", "--target", "js", "--reporter", "agent", "."],
                cwd=folder,
            )
            hid_raw_full = _strip_ansi(
                _combine_streams(hid_res["stdout"], hid_res["stderr"], truncate=False)
            )

            if hid_res["infra_error"]:
                return _result_dict(
                    task["id"],
                    mode,
                    "infra",
                    False,
                    False,
                    False,
                    feedback="" if public_ok else public_out,
                    error_codes=codes,
                    infra_error=True,
                )

            hid_timed_out = hid_res["timed_out"]
            hid_expected = _count_test_fns(hid_source)
            hidden_ok = (
                (not hid_timed_out)
                and hid_res["returncode"] == 0
                and _parse_test_ok(
                    hid_raw_full,
                    expected_min=max(1, hid_expected),
                    expected_exact=(hid_expected + code_tests if hid_expected > 0 else None),
                )
            )
    except Exception as exc:
        return _result_dict(
            task["id"],
            mode,
            "infra",
            False,
            False,
            False,
            feedback=_truncate_text(f"Infrastructure error: {exc}"),
            infra_error=True,
        )

    if is_pass(True, public_ok, hidden_ok):
        stage = "pass"
    elif not public_ok:
        stage = "public"
    else:
        stage = "hidden"

    feedback = "" if public_ok else public_out
    return _result_dict(
        task["id"],
        mode,
        stage,
        True,
        public_ok,
        hidden_ok,
        feedback=feedback,
        error_codes=codes,
        timed_out=hid_timed_out,
    )


def verify_reference_solutions(emela=None, tasks=None, projects=None):
    """Run every task's reference_solution across baseline, enhanced, and hidden suites."""
    emela = emela or catalog.compiler()
    tasks = tasks if tasks is not None else load_tasks()
    selected = projects if projects is not None else catalog.select()
    all_ok = True
    results = []
    for task in tasks:
        for mode in MODES:
            outcome = grade_solution(
                emela, task, task["reference_solution"], mode, projects=selected
            )
            results.append(outcome)
            passed = (
                is_pass(outcome["compile_ok"], outcome["public_ok"], outcome["hidden_ok"])
                and outcome["stage"] == "pass"
                and not outcome["infra_error"]
                and not outcome["timed_out"]
            )
            if not passed:
                all_ok = False
    return all_ok, results


def _expected_stage(compile_ok, public_ok, hidden_ok, infra_error=False):
    if infra_error:
        return "infra"
    if is_pass(compile_ok, public_ok, hidden_ok):
        return "pass"
    if not compile_ok:
        return "compile"
    if not public_ok:
        return "public"
    return "hidden"


def _validate_attempt(attempt, task_id, mode, position):
    if not isinstance(attempt, dict):
        raise ValueError(
            f"Attempt #{position + 1} for task={task_id!r}, mode={mode!r} must be a JSON object"
        )
    if "attempt" in attempt:
        num = attempt["attempt"]
        if type(num) is not int or num < 1:
            raise ValueError(
                f"Invalid attempt number {num!r} for task={task_id!r}, mode={mode!r}"
            )
    for flag in ("compile_ok", "public_ok", "hidden_ok"):
        if flag not in attempt or type(attempt[flag]) is not bool:
            raise ValueError(
                f"Attempt flag {flag!r} for task={task_id!r}, mode={mode!r} must be a bool"
            )
    for opt_flag in ("timed_out", "infra_error", "explicit_type_args"):
        if opt_flag in attempt and type(attempt[opt_flag]) is not bool:
            raise ValueError(
                f"Attempt flag {opt_flag!r} for task={task_id!r}, mode={mode!r} must be a bool"
            )
    if "error_codes" in attempt:
        codes = attempt["error_codes"]
        if not isinstance(codes, list) or not all(isinstance(c, str) for c in codes):
            raise ValueError(
                f"Attempt error_codes for task={task_id!r}, mode={mode!r} must be a list of strings"
            )

    compile_ok = attempt["compile_ok"]
    public_ok = attempt["public_ok"]
    hidden_ok = attempt["hidden_ok"]
    timed_out = attempt.get("timed_out", False)
    infra_error = attempt.get("infra_error", False)

    if not compile_ok and (public_ok or hidden_ok):
        raise ValueError(
            f"Inconsistent flags for task={task_id!r}, mode={mode!r}: cannot pass tests when compile_ok is False"
        )
    if timed_out and (is_pass(compile_ok, public_ok, hidden_ok) or hidden_ok):
        raise ValueError(
            f"Inconsistent flags for task={task_id!r}, mode={mode!r}: cannot pass or pass hidden tests when timed_out is True"
        )
    if infra_error and (compile_ok or public_ok or hidden_ok):
        raise ValueError(
            f"Inconsistent flags for task={task_id!r}, mode={mode!r}: compile_ok/public_ok/hidden_ok must be False when infra_error is True"
        )

    stage = attempt.get("stage")
    if stage is not None:
        if stage not in STAGES:
            raise ValueError(
                f"Invalid stage {stage!r} for task={task_id!r}, mode={mode!r}; expected one of {STAGES}"
            )
        if stage == "infra":
            if attempt.get("infra_error") is False or compile_ok or public_ok or hidden_ok:
                raise ValueError(
                    f"Inconsistent stage 'infra' for task={task_id!r}, mode={mode!r}"
                )
            resolved_stage = "infra"
        else:
            expected = _expected_stage(compile_ok, public_ok, hidden_ok, infra_error=infra_error)
            if stage != expected:
                raise ValueError(
                    f"Inconsistent stage {stage!r} (expected {expected!r}) for task={task_id!r}, mode={mode!r}"
                )
            resolved_stage = stage
    else:
        resolved_stage = _expected_stage(compile_ok, public_ok, hidden_ok, infra_error=infra_error)

    return resolved_stage


def _ordered_attempts(run):
    attempts = run.get("attempts")
    if not isinstance(attempts, list) or not attempts:
        raise ValueError(f"Run for task {run.get('task')!r} has no attempts")
    task_id = run["task"]
    mode = run["mode"]
    validated = []
    has_attempt = []
    for idx, item in enumerate(attempts):
        stage = _validate_attempt(item, task_id, mode, idx)
        present = "attempt" in item
        has_attempt.append(present)
        if present and item["attempt"] != idx + 1:
            raise ValueError(
                f"Expected consecutive attempt #{idx + 1}, found {item['attempt']!r} "
                f"for task={task_id!r}, mode={mode!r}"
            )
        validated.append((item, stage))
    if any(has_attempt) and not all(has_attempt):
        raise ValueError(
            f"Inconsistent 'attempt' numbering for task={task_id!r}, mode={mode!r}: "
            "either all or no attempts must specify 'attempt'"
        )
    return validated


def _count_e1109(ordered):
    return sum(
        1
        for item, stage in ordered
        if stage == "compile" and "E1109" in (item.get("error_codes") or [])
    )


def _count_explicit_type_args(ordered):
    return sum(
        1
        for item, stage in ordered
        if stage == "compile" and item.get("explicit_type_args") is True
    )


def _is_multi_model_payload(data):
    if isinstance(data, dict) and "models" in data and "runs" not in data:
        return True
    if (
        isinstance(data, list)
        and data
        and all(isinstance(entry, dict) and "runs" in entry and "task" not in entry for entry in data)
    ):
        return True
    return False


def compute_multi_report(model_entries):
    """Compute multi-model A/B metrics, combined totals, and per-task comparison matrix."""
    if isinstance(model_entries, dict):
        if "models" in model_entries and "runs" not in model_entries:
            raw_models = model_entries["models"]
        else:
            raw_models = model_entries
        if isinstance(raw_models, dict):
            pairs = list(raw_models.items())
        elif isinstance(raw_models, list):
            pairs = [
                (
                    entry.get("model") if isinstance(entry, dict) else None,
                    entry,
                )
                for entry in raw_models
            ]
        else:
            raise ValueError("Expected 'models' to be a non-empty object or list")
    elif isinstance(model_entries, list):
        pairs = []
        for idx, entry in enumerate(model_entries):
            if isinstance(entry, tuple) and len(entry) == 2:
                pairs.append(entry)
            elif isinstance(entry, dict):
                pairs.append((entry.get("model", f"model_{idx + 1}"), entry))
            else:
                raise ValueError(f"Model entry #{idx + 1} must be a (name, payload) pair or object")
    else:
        raise ValueError("Expected model entries as a dict or list")

    if not pairs:
        raise ValueError("Expected at least one model entry")

    per_model = []
    seen_names = set()
    for idx, (label, payload) in enumerate(pairs):
        if not isinstance(label, str) or not label.strip():
            raise ValueError(f"Model entry #{idx + 1} must have a non-empty model name")
        name = label.strip()
        if name in seen_names:
            raise ValueError(f"Duplicate model name: {name!r}")
        if _is_multi_model_payload(payload):
            raise ValueError(
                f"Nested multi-model payload is not allowed for model {name!r}; expected a single-model runs payload"
            )
        seen_names.add(name)
        per_model.append((name, compute_report(payload)))

    ref_name, ref_report = per_model[0]
    seen_modes = list(ref_report["modes"].keys())
    ref_tasks = {row["task"] for row in ref_report["tasks"]}
    for other_name, other_report in per_model[1:]:
        other_modes = list(other_report["modes"].keys())
        if set(other_modes) != set(seen_modes):
            raise ValueError(
                f"Mode-set mismatch between models {ref_name!r} ({seen_modes}) and {other_name!r} ({other_modes})"
            )
        other_tasks = {row["task"] for row in other_report["tasks"]}
        if other_tasks != ref_tasks:
            missing = sorted(ref_tasks - other_tasks)
            extra = sorted(other_tasks - ref_tasks)
            raise ValueError(
                f"Task-set mismatch between models {ref_name!r} and {other_name!r}: "
                f"missing={missing}, extra={extra}"
            )

    models_summary = {name: rep["modes"] for name, rep in per_model}
    combined_modes = {}
    for mode in seen_modes:
        total = sum(rep["modes"][mode]["total"] for _, rep in per_model)
        first_try_pass = sum(rep["modes"][mode]["first_try_pass"] for _, rep in per_model)
        final_pass = sum(rep["modes"][mode]["final_pass"] for _, rep in per_model)
        hidden_pass = sum(rep["modes"][mode]["hidden_pass"] for _, rep in per_model)
        retry_recoveries = sum(rep["modes"][mode]["retry_recoveries"] for _, rep in per_model)
        e1109_count = sum(rep["modes"][mode]["e1109_count"] for _, rep in per_model)
        explicit_type_args_count = sum(
            rep["modes"][mode]["explicit_type_args_count"] for _, rep in per_model
        )
        total_attempts = sum(
            sum(row["modes"][mode]["attempts"] for row in rep["tasks"] if mode in row["modes"])
            for _, rep in per_model
        )
        stage_breakdown = {
            stage: sum(rep["modes"][mode]["stage_breakdown"].get(stage, 0) for _, rep in per_model)
            for stage in STAGES
        }
        attempt1_failures = total - first_try_pass
        retry_recovery_rate = (
            retry_recoveries / attempt1_failures if attempt1_failures > 0 else None
        )
        avg_attempts = total_attempts / total if total > 0 else 0.0
        combined_modes[mode] = {
            "total": total,
            "first_try_pass": first_try_pass,
            "final_pass": final_pass,
            "hidden_pass": hidden_pass,
            "retry_recoveries": retry_recoveries,
            "retry_recovery_rate": retry_recovery_rate,
            "avg_attempts": avg_attempts,
            "e1109_count": e1109_count,
            "explicit_type_args_count": explicit_type_args_count,
            "stage_breakdown": stage_breakdown,
        }

    task_order = [row["task"] for row in ref_report["tasks"]]
    by_model_task = {
        name: {row["task"]: row["modes"] for row in rep["tasks"]} for name, rep in per_model
    }
    task_rows = [
        {
            "task": tid,
            "models": {name: by_model_task[name][tid] for name, _ in per_model},
        }
        for tid in task_order
    ]
    return {
        "models": models_summary,
        "combined": combined_modes,
        "modes": combined_modes,
        "tasks": task_rows,
    }


def compute_report(data):
    """Compute per-mode A/B summary metrics (or multi-model report) and per-task rows."""
    if _is_multi_model_payload(data):
        return compute_multi_report(data)

    if isinstance(data, dict):
        runs = data.get("runs")
    elif isinstance(data, list):
        runs = data
    else:
        raise ValueError("Expected results JSON object with 'runs' list or a list of runs")

    if not isinstance(runs, list) or not runs:
        raise ValueError("Expected a non-empty 'runs' list")

    validated_runs = []
    seen_pairs = set()
    for idx, run in enumerate(runs):
        if not isinstance(run, dict):
            raise ValueError(f"Run entry #{idx + 1} must be a JSON object")
        task_id = run.get("task")
        mode = run.get("mode")
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError(f"Run entry #{idx + 1} must specify a non-empty 'task'")
        if not isinstance(mode, str) or mode not in MODES:
            raise ValueError(
                f"Run entry #{idx + 1} has unsupported mode {mode!r}; expected one of {MODES}"
            )
        pair = (task_id, mode)
        if pair in seen_pairs:
            raise ValueError(f"Duplicate run for task={task_id!r}, mode={mode!r}")
        seen_pairs.add(pair)
        ordered = _ordered_attempts(run)
        validated_runs.append((task_id, mode, ordered))

    seen_modes = []
    for preferred in MODES:
        if any(mode == preferred for _, mode, _ in validated_runs):
            seen_modes.append(preferred)
    for _, mode, _ in validated_runs:
        if mode not in seen_modes:
            seen_modes.append(mode)

    tasks_by_mode = {
        mode: {task_id for task_id, m, _ in validated_runs if m == mode}
        for mode in seen_modes
    }
    if len(seen_modes) > 1:
        ref_mode = seen_modes[0]
        ref_tasks = tasks_by_mode[ref_mode]
        for other_mode in seen_modes[1:]:
            if tasks_by_mode[other_mode] != ref_tasks:
                missing = sorted(ref_tasks - tasks_by_mode[other_mode])
                extra = sorted(tasks_by_mode[other_mode] - ref_tasks)
                raise ValueError(
                    f"Task-set imbalance between modes {ref_mode!r} and {other_mode!r}: "
                    f"missing={missing}, extra={extra}"
                )

    modes_report = {}
    for mode in seen_modes:
        mode_runs = [(tid, ordered) for tid, m, ordered in validated_runs if m == mode]
        total = len(mode_runs)
        first_try_pass = 0
        final_pass = 0
        hidden_pass = 0
        retry_recoveries = 0
        total_attempts = 0
        e1109_count = 0
        explicit_type_args_count = 0
        stage_breakdown = {stage: 0 for stage in STAGES}

        for _, ordered in mode_runs:
            first, first_stage = ordered[0]
            last, last_stage = ordered[-1]
            first_ok = (
                is_pass(first["compile_ok"], first["public_ok"], first["hidden_ok"])
                and first_stage == "pass"
            )
            final_ok = (
                is_pass(last["compile_ok"], last["public_ok"], last["hidden_ok"])
                and last_stage == "pass"
            )
            if first_ok:
                first_try_pass += 1
            if final_ok:
                final_pass += 1
            if last["hidden_ok"] is True:
                hidden_pass += 1
            if not first_ok and final_ok:
                retry_recoveries += 1
            total_attempts += len(ordered)
            e1109_count += _count_e1109(ordered)
            explicit_type_args_count += _count_explicit_type_args(ordered)
            stage_breakdown[last_stage] += 1

        attempt1_failures = total - first_try_pass
        retry_recovery_rate = (
            retry_recoveries / attempt1_failures if attempt1_failures > 0 else None
        )
        avg_attempts = total_attempts / total if total > 0 else 0.0
        modes_report[mode] = {
            "total": total,
            "first_try_pass": first_try_pass,
            "final_pass": final_pass,
            "hidden_pass": hidden_pass,
            "retry_recoveries": retry_recoveries,
            "retry_recovery_rate": retry_recovery_rate,
            "avg_attempts": avg_attempts,
            "e1109_count": e1109_count,
            "explicit_type_args_count": explicit_type_args_count,
            "stage_breakdown": stage_breakdown,
        }

    task_ids = []
    by_task = {}
    for task_id, mode, ordered in validated_runs:
        if task_id not in by_task:
            task_ids.append(task_id)
            by_task[task_id] = {}
        first, first_stage = ordered[0]
        last, last_stage = ordered[-1]
        by_task[task_id][mode] = {
            "attempts": len(ordered),
            "first_stage": first_stage,
            "final_stage": last_stage,
            "first_try_pass": (
                is_pass(first["compile_ok"], first["public_ok"], first["hidden_ok"])
                and first_stage == "pass"
            ),
            "final_pass": (
                is_pass(last["compile_ok"], last["public_ok"], last["hidden_ok"])
                and last_stage == "pass"
            ),
            "hidden_pass": last["hidden_ok"] is True,
            "e1109_count": _count_e1109(ordered),
            "explicit_type_args_count": _count_explicit_type_args(ordered),
        }

    task_rows = [{"task": tid, "modes": by_task[tid]} for tid in task_ids]
    result = {"modes": modes_report, "tasks": task_rows}
    if isinstance(data, dict) and isinstance(data.get("model"), str) and data["model"].strip():
        result["model"] = data["model"].strip()
    return result


def _fmt_rate(rate):
    return "N/A" if rate is None else f"{rate * 100:.1f}%"


def _fmt_task_cell(cell):
    if not cell:
        return "—"
    first = cell["first_stage"]
    final = cell["final_stage"]
    count = cell["attempts"]
    transition = final if count == 1 else f"{first} -> {final}"
    return f"{transition} ({count})"


def _fmt_breakdown(sb):
    return (
        f"{sb.get('compile', 0)} / {sb.get('public', 0)} / {sb.get('hidden', 0)} "
        f"/ {sb.get('infra', 0)} / {sb.get('pass', 0)}"
    )


def render_markdown(report):
    """Render single-model or multi-model A/B summary and per-task Markdown tables."""
    if "models" in report:
        model_names = list(report["models"].keys())
        combined = report.get("combined") or report.get("modes") or {}
        modes = list(combined.keys()) or list(MODES)
        lines = [
            "## Multi-Model A/B Benchmark Summary",
            "",
            "| Model | Mode | Total | First-Try Pass | Final Pass | Hidden Pass | Retry Recoveries | Recovery Rate | Avg Attempts | E1109 | Explicit Type Args | Compile / Public / Hidden / Infra / Pass |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
        ]
        for model_name in model_names:
            for mode in modes:
                stats = report["models"][model_name].get(mode)
                if not stats:
                    continue
                lines.append(
                    f"| `{model_name}` | {mode} | {stats['total']} | {stats['first_try_pass']} "
                    f"| {stats['final_pass']} | {stats.get('hidden_pass', stats['final_pass'])} "
                    f"| {stats['retry_recoveries']} | {_fmt_rate(stats['retry_recovery_rate'])} "
                    f"| {stats['avg_attempts']:.2f} | {stats.get('e1109_count', 0)} "
                    f"| {stats.get('explicit_type_args_count', 0)} "
                    f"| {_fmt_breakdown(stats['stage_breakdown'])} |"
                )
        for mode in modes:
            stats = combined.get(mode)
            if not stats:
                continue
            lines.append(
                f"| **Combined** | {mode} | {stats['total']} | {stats['first_try_pass']} "
                f"| {stats['final_pass']} | {stats.get('hidden_pass', stats['final_pass'])} "
                f"| {stats['retry_recoveries']} | {_fmt_rate(stats['retry_recovery_rate'])} "
                f"| {stats['avg_attempts']:.2f} | {stats.get('e1109_count', 0)} "
                f"| {stats.get('explicit_type_args_count', 0)} "
                f"| {_fmt_breakdown(stats['stage_breakdown'])} |"
            )

        matrix_cols = [(m, mode) for m in model_names for mode in modes]
        headers = [f"{m} ({mode})" for m, mode in matrix_cols]
        lines.extend(
            [
                "",
                "## Per-Task Matrix",
                "",
                "| Task | " + " | ".join(headers) + " |",
                "| --- | " + " | ".join("---" for _ in headers) + " |",
            ]
        )
        for row in report.get("tasks", []):
            per_m = row.get("models", {})
            cells = [
                _fmt_task_cell(per_m.get(m, {}).get(mode))
                for m, mode in matrix_cols
            ]
            lines.append(f"| `{row['task']}` | " + " | ".join(cells) + " |")
        return "\n".join(lines)

    modes = list(report.get("modes", {}).keys())
    lines = [
        "## A/B Benchmark Summary",
        "",
        "| Mode | Total | First-Try Pass | Final Pass | Hidden Pass | Retry Recoveries | Recovery Rate | Avg Attempts | E1109 | Explicit Type Args | Compile / Public / Hidden / Infra / Pass |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for mode in modes:
        stats = report["modes"][mode]
        lines.append(
            f"| {mode} | {stats['total']} | {stats['first_try_pass']} | {stats['final_pass']} "
            f"| {stats.get('hidden_pass', stats['final_pass'])} "
            f"| {stats['retry_recoveries']} | {_fmt_rate(stats['retry_recovery_rate'])} "
            f"| {stats['avg_attempts']:.2f} | {stats.get('e1109_count', 0)} "
            f"| {stats.get('explicit_type_args_count', 0)} "
            f"| {_fmt_breakdown(stats['stage_breakdown'])} |"
        )

    cols = modes if modes else list(MODES)
    lines.extend(
        [
            "",
            "## Per-Task Comparison",
            "",
            "| Task | " + " | ".join(cols) + " |",
            "| --- | " + " | ".join("---" for _ in cols) + " |",
        ]
    )
    for row in report.get("tasks", []):
        cells = [_fmt_task_cell(row.get("modes", {}).get(mode)) for mode in cols]
        lines.append(f"| `{row['task']}` | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _cmd_verify_ref(args):
    emela = catalog.compiler()
    tasks = load_tasks(args.tasks)
    ok, results = verify_reference_solutions(emela, tasks, projects=catalog.select())
    for item in results:
        passed = (
            is_pass(item["compile_ok"], item["public_ok"], item["hidden_ok"])
            and item["stage"] == "pass"
        )
        status = "PASS" if passed else f"FAIL ({item['stage']})"
        print(f"{item['task']} [{item['mode']}]: {status}")
        if not passed and item["feedback"]:
            print(item["feedback"], file=sys.stderr)
    return 0 if ok else 1


def _cmd_grade(args):
    emela = catalog.compiler()
    tasks = load_tasks(args.tasks)
    task = task_by_id(tasks, args.task)
    raw = (
        sys.stdin.read()
        if args.file == "-"
        else Path(args.file).read_text(encoding="utf-8")
    )
    code = extract_code(raw)
    result = grade_solution(emela, task, code, args.mode, projects=catalog.select())
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(
            f"task={result['task']} mode={result['mode']} stage={result['stage']} "
            f"compile_ok={result['compile_ok']} public_ok={result['public_ok']} "
            f"hidden_ok={result['hidden_ok']}"
        )
        if result["error_codes"]:
            print("error_codes=" + ",".join(result["error_codes"]))
        if result["feedback"]:
            print(result["feedback"])
    passed = (
        is_pass(result["compile_ok"], result["public_ok"], result["hidden_ok"])
        and result["stage"] == "pass"
    )
    return 0 if passed else 1


def _load_report_file(path_str):
    if path_str == "-":
        return json.loads(sys.stdin.read()), "stdin"
    p = Path(path_str)
    return json.loads(p.read_text(encoding="utf-8")), p.stem


def _cmd_report(args):
    if args.inputs is not None:
        if args.inputs.count("-") > 1:
            raise ValueError("stdin ('-') can be specified at most once in --inputs")
        entries = []
        for path_str in args.inputs:
            payload, fallback = _load_report_file(path_str)
            label = (
                payload.get("model").strip()
                if isinstance(payload, dict)
                and isinstance(payload.get("model"), str)
                and payload["model"].strip()
                else fallback
            )
            entries.append((label, payload))
        report = compute_multi_report(entries)
    else:
        payload, _ = _load_report_file(args.input)
        report = compute_report(payload)
    if args.markdown:
        print(render_markdown(report))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verify-ref",
        action="store_true",
        help="verify every task's reference_solution across baseline, enhanced, and hidden suites",
    )
    parser.add_argument(
        "--tasks",
        default=None,
        help="optional path to ab_tasks.json (defaults to bench/ab_tasks.json)",
    )
    sub = parser.add_subparsers(dest="command")

    grade_p = sub.add_parser("grade", help="grade one candidate solution")
    grade_p.add_argument("--mode", required=True, choices=MODES)
    grade_p.add_argument("--task", required=True, help="task id from ab_tasks.json")
    grade_p.add_argument("--file", required=True, help="solution path or '-' for stdin")
    grade_p.add_argument(
        "--tasks",
        default=argparse.SUPPRESS,
        help="optional path to ab_tasks.json",
    )
    grade_p.add_argument("--json", action="store_true", help="emit JSON grading payload")

    report_p = sub.add_parser("report", help="compute A/B metrics from run results JSON")
    src_group = report_p.add_mutually_exclusive_group(required=True)
    src_group.add_argument("--input", help="single results JSON path or '-' for stdin")
    src_group.add_argument(
        "--inputs",
        nargs="+",
        help="one or more per-model results JSON paths for multi-model comparison",
    )
    report_p.add_argument("--markdown", action="store_true", help="render Markdown tables")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.verify_ref:
            return _cmd_verify_ref(args)
        if args.command == "grade":
            return _cmd_grade(args)
        if args.command == "report":
            return _cmd_report(args)
        parser.error("Specify --verify-ref or a subcommand (grade, report)")
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as err:
        print(str(err), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
