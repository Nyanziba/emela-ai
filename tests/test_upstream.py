"""Public release selection, review boundaries and durable results, with no network."""

from __future__ import annotations

import contextlib
import json
import subprocess
import sys
import unittest
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import catalog
import progress
import upstream
import version_checks as checks

BASE = upstream.FIRST_RELEASE
A, B, C = "a" * 40, "b" * 40, "c" * 40
HEADS = {"emela": A, "spec": B}


def published(tag=BASE, **extra):
    return dict(
        {
            "tag_name": tag,
            "id": 42,
            "published_at": "2026-12-26T00:00:00Z",
            "draft": False,
            "prerelease": False,
        },
        **extra,
    )


def stable():
    return upstream.stable_releases([published()], {"refs/tags/" + BASE: A})


def record():
    run = {
        "inputs": "d" * 64,
        "theorems": 3,
        "cases": 5,
        "mutations": 1,
        "tests": dict.fromkeys(checks.evidence.BACKENDS, 1),
    }
    return {
        "format": 1,
        "sources": HEADS.copy(),
        "release": stable()[BASE],
        "compiler": "emela " + BASE[1:] + "+" + A[:7],
        "companion": None,
        "models": dict.fromkeys(("Data", "Grid", "Examples"), run),
        "targets": list(checks.evidence.BACKENDS),
        "assessment": {"tasks": 1, "examples": 2, "answers": []},
    }


class Releases(unittest.TestCase):
    def test_network_retry_reloads_both_refs_and_never_retries_changed_metadata(self):
        refs = {"refs/heads/main": A, "refs/tags/" + BASE: A}
        with (
            patch.object(
                upstream,
                "remote_refs",
                side_effect=[refs, RuntimeError("DNS"), refs, {"refs/heads/main": B}],
            ),
            patch.object(upstream, "release_pages", return_value=[published()]),
            patch.object(upstream.time, "sleep") as wait,
            contextlib.redirect_stderr(StringIO()),
        ):
            self.assertEqual(upstream.discover(), (HEADS, stable()))
            wait.assert_called_once()
        with (
            patch.object(upstream, "remote_refs", return_value=refs),
            patch.object(upstream, "release_pages", return_value=[published(), published()]),
            patch.object(upstream.time, "sleep") as wait,
            self.assertRaisesRegex(ValueError, "duplicate release"),
        ):
            upstream.discover()
        wait.assert_not_called()

    def test_binding_changes_need_all_occurrences_and_the_whole_pattern(self):
        def error(at, message="cannot write const `UNIT`"):
            return f"error[E3108]: {message}\n  [ src/main.emel:{at} ]\n"

        old = error("8:3", "refutable pattern in binding")
        current = error("6:3") + error("7:4") + error("7:10") + old
        self.assertEqual(checks.binding_evidence(1, old)["const_starts"], [])
        self.assertEqual(checks.binding_evidence(1, current)["const_starts"], [[6, 3], [7, 4], [7, 10]])
        for stderr in (error("6:3") + old, current.replace("7:10", "7:8"), old.replace("3108", "3107")):
            with self.assertRaisesRegex(ValueError, "Unexpected binding"):
                checks.binding_evidence(1, stderr)

    def test_previous_evidence_is_not_an_unverified_release(self):
        item = record()
        item["assessment_inputs"] = "old"
        item["assessment"]["answers"].append({"file": f"bench/updates/{BASE}.json"})
        current = {m: v["inputs"] for m, v in item["models"].items()}
        with (
            patch.object(checks, "inputs", return_value=current),
            patch.object(checks, "assessment_inputs", return_value="new"),
        ):
            self.assertEqual(upstream.queue(stable(), [item]), [])
            self.assertEqual(upstream.rechecks(stable(), [item]), [BASE])
            label = checks.measurement_label(BASE, [item])
            self.assertNotEqual(BASE, label)
            latest = {
                **item,
                "assessment_inputs": "new",
                "assessment": {"answers": [{"file": f"bench/updates/{label}.json"}]},
            }
            self.assertEqual(upstream.rechecks(stable(), [item, latest]), [])
            self.assertEqual(checks.measurement_label(BASE, [item, latest]), label)

    def test_pages_include_stable_versions_in_numeric_order(self):
        rows = [
            published("v0.29.4", draft=True),
            published("v0.29.5", prerelease=True),
            published("v0.29.6", published_at=None),
            published("v0.29.7-rc.1"),
            published("v01.0.0"),
            published("v0.29.2"),
            published("v0.29.10"),
            published("v0.30.0"),
        ]
        pages = [rows + [published("nightly")] * (100 - len(rows)), [published()]]
        with patch.object(
            upstream, "urlopen", side_effect=[BytesIO(json.dumps(p).encode()) for p in pages]
        ) as fetch:
            refs = {
                "refs/tags/" + BASE: B,
                "refs/tags/" + BASE + "^{}": A,
                "refs/tags/v0.29.10": B,
                "refs/tags/v0.30.0": C,
            }
            values = upstream.stable_releases(upstream.release_pages(), refs)
        self.assertIn("page=2", fetch.call_args.args[0].full_url)
        self.assertEqual(list(values), [BASE, "v0.29.10", "v0.30.0"])
        self.assertEqual(values[BASE]["emela"], A)
        self.assertEqual(values[BASE]["tag_object"], B)
        self.assertEqual(
            upstream.queue(values, [{"release": values[BASE]}, {"release": None}]),
            ["v0.29.10", "v0.30.0"],
        )

    def test_incomplete_release_inventory_cannot_look_current(self):
        for rows, refs in [
            ([], {}),
            ([published()], {}),
            ([published(), published()], {"refs/tags/" + BASE: A}),
        ]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                upstream.stable_releases(rows, refs)
        for ref in ("", "bad refs/heads/main", f"{A} refs/heads/main\n{B} refs/heads/main"):
            with patch.object(catalog, "output", return_value=ref), self.assertRaises(ValueError):
                upstream.remote_refs("spec")

    def test_tag_replacement_and_removed_release_require_review(self):
        for versions in (
            {},
            {BASE: dict(stable()[BASE], tag_object=C)},
            {BASE: dict(stable()[BASE], emela=C)},
        ):
            with self.assertRaisesRegex(ValueError, "disappeared or changed"):
                upstream.queue(versions, [record()])

    def test_proof_progress_counts_removed_and_added_names(self):
        lines = progress.table({"P": {"old", "same"}}, {"P": {"new", "same"}})
        self.assertIn("| P | 2 | 1 | 1 | 1 | 2 |", lines)
        self.assertIn("- `new`", lines)
        self.assertIn("- `old`", lines)
        self.assertNotIn("- `same`", lines)

    def test_review_keeps_the_reason_for_affected_and_retired_pairs(self):
        impact = {
            "direct": {"a": {"sections": ["fn.block"], "files": ["body.rs"]}},
            "dependent": {"b": ["a"]},
        }
        lines = "\n".join(progress.affected(impact, {"b"}))
        self.assertIn("fn.block", lines)
        self.assertIn("body.rs", lines)
        self.assertIn("PAIRS.md#b", lines)
        self.assertNotIn("PAIRS.md#a", lines)
        self.assertIn("定理を参照", lines)
        self.assertIn("前回のみ", lines)

    def test_edited_proof_under_the_same_name_is_visible_but_line_moves_are_ignored(self):
        old = {"Test.same": ("old.lean", 1), "Test.change": ("old.lean", 2)}
        new = {"Test.same": ("new.lean", 2), "Test.change": ("new.lean", 3)}
        first = ["theorem same : True := trivial", "theorem change : True := by", "  trivial"]
        last = ["", *first[:-1], "  exact trivial"]
        lines = progress.changes_in_place(A, old, new, lambda _: first, lambda _: last)
        report = "\n".join(lines)
        self.assertIn("同名 2 件中", report)
        self.assertIn("Test.change", report)
        self.assertIn("old.lean#L2", report)
        self.assertIn("new.lean#L3", report)
        self.assertNotIn("Test.same", report)
        with self.assertRaisesRegex(ValueError, "Stale theorem location"):
            progress.changes_in_place(A, old, old, lambda _: first, lambda _: last)

    def test_public_selection_counts_wrong_choices_and_all_remaining_model_calls(self):
        plan = {
            "eligible": ["right", "wrong", "abstain", "none"],
            "passed": ["right"],
            "failed": ["wrong"],
            "ambiguous": {"abstain": ["a", "b"]},
            "no_match": ["none"],
        }
        ok = {"input": 10, "output": 2, "outcome": "pass", "stop": "stop"}
        miss = dict(ok, outcome="example")
        trials = {
            "right": [miss],
            "wrong": [ok],
            "abstain": [miss, ok],
            "none": [miss],
            "other": [dict(ok, input=0, output=0, stop="direct")],
        }
        runs = [{"task": task, "mode": "brief", "attempts": a} for task, a in trials.items()]
        # A wrong single choice remains wrong even if the stored model answer was right.
        row = progress.project(plan, runs)
        self.assertEqual(row, (3, 5, 3, 36, 12.0))
        with self.assertRaises(ValueError):
            progress.project(plan, runs[1:])
        with self.assertRaises(ValueError):
            progress.project(dict(plan, passed=["wrong"]), runs)

    def test_progress_links_both_compilers_but_counts_identical_answers_once(self):
        release = record()
        release["changed_library_sections"] = ["api.list"]
        release["observed"] = {
            "map_set": [],
            "duplicate_dependency": None,
            "binding_const": {"const_starts": []},
            "structural_self": {
                "cases_per_target": 2,
                "different_from_spec_model": {"js": ["NaN/list"], "wasm": [], "native": []},
            },
        }
        trial = {
            "n": 2,
            "first": 0,
            "passed": 0,
            "total": 400,
            "per_success": None,
            "retries": 0,
            "direct": 0,
        }
        release["assessment"].update(
            split_plan={
                "passed": ["x"],
                "failed": [],
                "eligible": ["x", "y"],
                "ambiguous": {"y": ["a", "b"]},
                "no_match": [],
            },
            answers=[
                {
                    "generated_with": release["compiler"],
                    "sha256": "1" * 64,
                    "file": "bench/updates/answers.json",
                    "constraint": "typed",
                    "model": {"name": "model"},
                    "metrics": {"plan": trial},
                }
            ],
        )
        head = dict(
            release,
            release=None,
            sources=dict(HEADS, emela=C),
            compiler="emela next+" + C[:7],
            companion={"counts": {"theorems": 19}},
            changed_library_sections=[],
            observed={
                "map_set": sorted(checks.OPTIONAL),
                "duplicate_dependency": "E2308",
                "binding_const": {"const_starts": [[6, 3], [7, 4], [7, 10]]},
                "structural_self": {
                    "cases_per_target": 2,
                    "different_from_spec_model": {"js": [], "wasm": [], "native": []},
                },
            },
        )
        attempt = {"input": 177, "output": 23, "outcome": "example", "stop": "stop"}
        data = {"runs": [{"task": t, "mode": "plan", "attempts": [attempt]} for t in ("x", "y")]}
        with patch.object(catalog, "read_json", return_value=data):
            out = "\n".join(progress.results([head, release]))
        self.assertEqual(out.count("| plan | 1/2 | 1 | 200 | 200.0 |"), 1)
        self.assertEqual(out.count("/history/main-"), 1)
        self.assertEqual(out.count("/history/v0.29.3-"), 1)
        self.assertIn("別の版から再採点 2 件（[1](../bench/updates/answers.json)）", out)
        self.assertIn("生成時と同じ版 2 件（[1](../bench/updates/answers.json)）", out)
        self.assertEqual(out.count("[1 · typed](../bench/updates/answers.json)"), 1)
        self.assertEqual(out.count("| plan | 0/2 | 0/2 | 400 | — | 2 | 0 |"), 1)
        self.assertIn("| 19 | 1/2 |", out)
        self.assertIn("| 対象外 | 1/2 |", out)
        self.assertIn("| 0/4 | 番号なし | 0 | 1/2 | 0/2 | 0/2 | `api.list` |", out)
        self.assertIn("| 4/4 | E2308 | 3 | 0/2 | 0/2 | 0/2 | なし |", out)
        self.assertEqual(progress.results([]), [])

    def test_progress_separates_regrading_and_counts_direct_answers_and_retries(self):
        current = {
            "sha256": "a",
            "generated_with": "current",
            "file": "a.json",
            "metrics": {
                "plan": {"n": 2, "retries": 1},
                "example-plan": {"n": 2, "retries": 0, "direct": 1},
            },
        }
        old = dict(current, sha256="b", file="b.json", generated_with="old")
        other = dict(old, sha256="c", file="c.json")
        numbers = {"a": 1, "b": 2, "c": 3}
        self.assertEqual(
            progress.grading_summary([old, current, other], "current", numbers),
            "生成時と同じ版 5 件（[1](../a.json)）、別の版から再採点 10 件（[2](../b.json)・[3](../c.json)）",
        )
        self.assertEqual(progress.grading_summary([], "current", {}), "参考解答のみ")


class Review(unittest.TestCase):
    def setUp(self):
        self.args = SimpleNamespace(answers=[], measure=False, port=11434)
        self.info = {"mirror": {"different": []}, "sources": HEADS}

    def test_saved_review_rechecks_original_pair_after_main_moves(self):
        baseline = catalog.read_json(checks.LEAN / "sources.json")
        impact = {
            "changed": {"sections": ["lex.continuation"], "implementation": [], "other": []},
            "direct": {"layout": {"sections": ["lex.continuation"], "files": []}},
            "dependent": {},
            "removed_sections": [],
            "removed_files": [],
            "unpaired_changed_sections": [],
            "unpaired_changed_sources": [],
            "unpaired_sections": [],
            "unpaired_sources": [],
        }

        def read(**heads):
            self.assertEqual(heads, HEADS)
            return dict(self.info, paths={"emela": "/private/path"}, impact=impact, base=baseline)

        with (
            TemporaryDirectory() as tmp,
            patch.object(upstream, "CACHE", Path(tmp)),
            patch.object(upstream, "discover", return_value=(HEADS, stable())) as discover,
            patch.object(upstream, "inspect_sources", side_effect=read),
            patch.object(checks, "records", return_value=[]),
            patch.object(checks, "prepare") as prepare,
            contextlib.redirect_stdout(StringIO()) as output,
            contextlib.redirect_stderr(StringIO()) as errors,
        ):
            with patch.object(sys, "argv", ["update", "--json"]):
                self.assertEqual(upstream.main(), 0)
            selected = Path(tmp) / "selected.json"
            saved = json.loads(output.getvalue())
            self.assertNotIn("/private/path", output.getvalue())
            self.assertEqual(len(saved["review_sha256"]), 64)
            full = Path(tmp) / "review.json"
            self.assertEqual(upstream.read_review(full)["review_sha256"], saved["review_sha256"])
            original = catalog.read_json(full)
            original["impact"]["direct"]["layout"]["files"].append("changed.rs")
            catalog.write_json(full, original)
            with self.assertRaisesRegex(ValueError, "contents changed"):
                upstream.read_review(full)
            current = {**stable(), "v0.30.0": {"tag": "v0.30.0", "emela": C}}
            discover.return_value = (dict(HEADS, emela=C), current)
            args = ["update", "--prepare", "--from-review", str(selected)]
            with patch.object(sys, "argv", args):
                catalog.write_json(selected, saved)
                self.assertEqual(upstream.main(), 0)
                self.assertIn("main moved", errors.getvalue())
                prepare.assert_called_once_with(
                    dict(self.info, impact=impact, base=baseline),
                    current["v0.30.0"],
                    saved["observed_utc"],
                )
                prepare.reset_mock()
                for key, changed in [
                    ("base", HEADS),
                    ("main", dict(HEADS, spec="not-a-sha")),
                    ("observed_utc", "unknown"),
                    ("review_sha256", "0" * 64),
                    ("direct", []),
                ]:
                    with self.subTest(key=key):
                        catalog.write_json(selected, {**saved, key: changed})
                        with self.assertRaises(ValueError):
                            upstream.main()
                catalog.write_json(selected, saved)
                # A changed justification for the same group is invisible in the compact lists.
                impact["direct"]["layout"]["files"].append("new.rs")
                with self.assertRaisesRegex(ValueError, "recomputed diff"):
                    upstream.main()
                prepare.assert_not_called()

    def test_saved_review_requires_explicit_prepare(self):
        with (
            patch.object(upstream, "discover") as discover,
            patch.object(sys, "argv", ["update", "--from-review", "selected.json"]),
            contextlib.redirect_stderr(StringIO()),
            self.assertRaises(SystemExit) as exit_code,
        ):
            upstream.main()
        self.assertEqual(exit_code.exception.code, 2)
        discover.assert_not_called()

    def test_scan_does_not_build_or_modify_pins(self):
        with (
            TemporaryDirectory() as tmp,
            patch.object(upstream, "CACHE", Path(tmp)),
            patch.object(upstream, "discover", return_value=(HEADS, stable())),
            patch.object(checks, "records", return_value=[]),
            patch.object(checks, "run") as run,
            patch.object(checks, "prepare") as prepare,
        ):
            initial = (checks.LEAN / "sources.json").read_bytes()
            data = {
                **self.info,
                "base": dict(HEADS, emela=C),
                "paths": {"emela": "/private/path"},
                "mirror": {"different": ["spec/x.md"]},
                "impact": {
                    "changed": {"sections": ["key"], "implementation": [], "other": []},
                    "direct": {},
                    "dependent": {},
                    "removed_sections": [],
                    "removed_files": [],
                    "unpaired_changed_sections": ["key"],
                    "unpaired_changed_sources": [],
                    "unpaired_sections": ["key"],
                    "unpaired_sources": [],
                },
            }
            with (
                patch.object(upstream, "inspect_sources", return_value=data),
                patch.object(sys, "argv", ["update", "--prepare"]),
                contextlib.redirect_stdout(StringIO()),
                contextlib.redirect_stderr(StringIO()),
            ):
                self.assertEqual(upstream.main(), 2)
            run.assert_not_called()
            prepare.assert_not_called()
            self.assertNotIn("/private/path", (Path(tmp) / "review.json").read_text())
            self.assertIn("spec/x.md", (Path(tmp) / "REVIEW.md").read_text())
            self.assertEqual(initial, (checks.LEAN / "sources.json").read_bytes())

    def test_do_not_silently_treat_an_old_pair_as_main(self):
        with (
            patch.object(catalog, "read_json", return_value=HEADS),
            patch.object(checks, "verify") as run,
        ):
            with self.assertRaisesRegex(ValueError, "main moved"):
                upstream.verify("main", dict(HEADS, emela=C), stable(), self.args)
            run.assert_not_called()

    def test_no_verification_for_mismatched_sources(self):
        info = {"mirror": {"different": ["spec/a"]}}
        with (
            patch.object(upstream, "inspect_sources", return_value=info),
            patch.object(checks, "verify") as run,
        ):
            with self.assertRaisesRegex(ValueError, "mirror differ"):
                upstream.verify(BASE, HEADS, stable(), self.args)
            run.assert_not_called()

    def test_tag_moving_during_checks_cannot_commit_evidence(self):
        with (
            patch.object(upstream, "inspect_sources", return_value=self.info) as inspect,
            patch.object(checks, "verify", return_value=record()),
            patch.object(upstream, "discover", return_value=(HEADS, {})),
            patch.object(checks, "save") as save,
        ):
            with self.assertRaisesRegex(ValueError, "moved during verification"):
                upstream.verify(BASE, HEADS, stable(), self.args)
            inspect.assert_called_once_with(emela=A)
            save.assert_not_called()

    def test_failed_run_or_final_check_never_adds_history(self):
        with (
            patch.object(upstream, "inspect_sources", return_value=self.info),
            patch.object(upstream, "discover", return_value=(HEADS, stable())),
            patch.object(checks, "save") as save,
        ):
            for method in ("verify", "confirm"):
                with (
                    patch.object(checks, "verify", return_value=record()),
                    patch.object(checks, method, side_effect=subprocess.CalledProcessError(1, method)),
                    self.assertRaises(subprocess.CalledProcessError),
                ):
                    upstream.verify(BASE, HEADS, stable(), self.args)
            save.assert_not_called()

    def test_draft_isolated_from_uncommitted_files(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            cache, lean = root / "target", root / "emela-lean"

            def git(*args):
                return catalog.output(["git", *args], cwd=root)

            git("init", "-q")
            catalog.write_json(root / "docs/upstream.json", HEADS)
            catalog.write_json(lean / "sources.json", HEADS)
            for name in ("catalog", "inputs", "dependencies"):
                catalog.write_json(lean / "docs" / f"{name}.json", {})
            for name in ("data", "grid", "examples"):
                catalog.write_json(root / name / "verification/contract.json", {"spec": B})
            (lean / "check").write_text("#!/bin/sh\nexit 1\n")
            (lean / "check").chmod(0o755)
            (lean / "tools").mkdir()
            (lean / "tools/changes.py").write_text("print('[\"moved\"]')\n")
            git("add", ".")
            git(
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.invalid",
                "commit",
                "-qm",
                "fixture",
            )
            (root / "notes").write_text("pending")
            cache.mkdir()
            (cache / "REVIEW.md").write_text("original\n")
            old_output = catalog.output
            report = {"base": HEADS, "sources": {"spec": C, "emela": B}}
            with (
                patch.object(checks, "CACHE", cache),
                patch.object(checks, "LEAN", lean),
                patch.object(
                    catalog, "output", side_effect=lambda args, **kw: old_output(args, cwd=root, **kw)
                ),
                patch.object(
                    checks,
                    "run",
                    side_effect=lambda *args, **kw: subprocess.run(
                        args, cwd=kw.get("cwd", root), capture_output=True, check=True
                    ),
                ),
                contextlib.redirect_stdout(StringIO()),
            ):
                with self.assertRaises(subprocess.CalledProcessError):
                    checks.prepare(report, stable()[BASE], "2026-12-29T00:00:00Z")
                with self.assertRaisesRegex(ValueError, "existing draft"):
                    checks.prepare(report, stable()[BASE], "2026-12-29T00:00:00Z")
            draft = next((cache / "drafts").iterdir())
            self.assertEqual(catalog.read_json(lean / "sources.json"), HEADS)
            self.assertEqual((root / "notes").read_text(), "pending")
            self.assertFalse((draft / "notes").exists())
            self.assertEqual(
                catalog.read_json(draft / "docs/upstream.json")["review_base"],
                git("rev-parse", "HEAD").strip(),
            )
            self.assertEqual(catalog.read_json(draft / "data/verification/contract.json")["spec"], C)
            self.assertIn("moved", (draft / "REVIEW.md").read_text())


class History(unittest.TestCase):
    def test_changed_comparison_code_stops_before_writing_answers(self):
        with (
            patch.object(checks.proofdocs, "check_pins", return_value=HEADS),
            patch.object(checks, "inputs", return_value={}),
            patch.object(checks, "assessment_inputs", side_effect=["before", "edited"]),
            patch.object(checks, "build", return_value=("emela", "test")),
            patch.object(checks, "run"),
            patch.object(checks, "observe"),
            patch.object(checks, "assessment") as measure,
            self.assertRaisesRegex(ValueError, "Comparison programs changed"),
        ):
            checks.verify({"sources": HEADS, "base": HEADS}, stable()[BASE], [], True, 11434)
        measure.assert_not_called()

    def test_only_a_verified_main_pair_satisfies_offline_check(self):
        release = record()
        current = {m: v["inputs"] for m, v in release["models"].items()}
        scores = {
            **release["assessment"],
            "task_digest": checks.digest(checks.grade.SUITES["updates"].read_bytes()),
        }
        main = dict(
            release,
            release=None,
            companion={"proofs": "ok"},
            certificate_manifest="abc",
            assessment=scores,
            assessment_inputs="rules",
        )
        with (
            patch.object(checks, "records", return_value=[release]) as read,
            patch.object(checks, "inputs", return_value=current),
            patch.object(checks, "models", return_value=main["models"]),
            patch.object(checks, "check_artifacts", return_value="abc"),
            patch.object(checks, "assessment_inputs", return_value="rules"),
            patch.object(checks, "companion_record", return_value=main["companion"]),
            patch.object(catalog, "read_json", return_value=HEADS),
            patch.object(checks.proofdocs, "check_pins", return_value=HEADS),
            patch.object(checks.proofdocs, "render", return_value="ok"),
            patch.object(checks.proofdocs, "write"),
            contextlib.redirect_stdout(StringIO()),
        ):
            for versions in (
                [release],
                [dict(main, certificate_manifest="old")],
                [dict(main, assessment_inputs="changed")],
                [dict(main, sources=dict(HEADS, spec=C))],
            ):
                read.return_value = versions
                with self.assertRaisesRegex(ValueError, "No matching main"):
                    checks.check_history()
            read.return_value = [release, main]
            checks.check_history()

    def test_archive_bytes_are_bound_even_when_its_inventory_matches(self):
        with TemporaryDirectory() as tmp:
            proof = Path(tmp) / "proof.gz"
            proof.write_bytes(b"prior")
            metadata = {"models": {}, "sha256": checks.digest(proof.read_bytes())}
            with (
                patch.object(checks.certificate, "inventory", return_value=({}, [])),
                patch.object(checks.certificate, "BLOB", proof),
                patch.object(checks.certificate, "INFO", proof.with_suffix(".json")),
                patch.object(catalog, "read_json", return_value=metadata),
            ):
                catalog.write_json(checks.certificate.INFO, metadata)
                checks.check_artifacts(companion=False)
                for incomplete in ({}, {"models": {}}, []):
                    catalog.write_json(checks.certificate.INFO, incomplete)
                    with self.assertRaisesRegex(ValueError, "Changed library certificate"):
                        checks.check_artifacts(companion=False)
                catalog.write_json(checks.certificate.INFO, metadata)
                proof.write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "Changed library certificate"):
                    checks.check_artifacts(companion=False)

    def test_repeat_and_different_results_are_append_only(self):
        with TemporaryDirectory() as tmp, patch.object(checks, "HISTORY", Path(tmp)):
            item = record()
            first = checks.save(item)
            self.assertEqual(checks.save(item), first)
            self.assertNotEqual(checks.save({**item, "extra": "new evidence"}), first)
            self.assertEqual(len(checks.records()), 2)
            first.write_text("{}")
            with self.assertRaisesRegex(ValueError, "replace existing"):
                checks.save(item)

    def test_changed_record_and_missing_targets_are_rejected(self):
        with TemporaryDirectory() as tmp, patch.object(checks, "HISTORY", Path(tmp)):
            item = record()
            path = checks.save(item)
            catalog.write_json(path, {**item, "compiler": "changed"})
            with self.assertRaisesRegex(ValueError, "Changed verification"):
                checks.records()
            path.unlink()
            checks.save({**item, "targets": ["js"]})
            with self.assertRaisesRegex(ValueError, "Missing backend"):
                checks.records()

    def test_modified_answers_do_not_count_as_replayed(self):
        with (
            TemporaryDirectory() as tmp,
            patch.object(checks, "HISTORY", Path(tmp) / "history"),
            patch.object(checks, "ROOT", Path(tmp).resolve()),
            patch.object(checks, "ANSWERS", Path(tmp).resolve() / "bench/updates"),
        ):
            item = record()
            path = checks.ANSWERS / "test-v1.json"
            data = {
                "header": {
                    "suite": "updates",
                    "compiler": item["compiler"],
                    "model": {},
                    "modes": [],
                    "task_digest": "b",
                },
                "runs": [],
            }
            catalog.write_json(path, data)
            item["assessment"].update(task_digest="b", answers=[checks.answer_record(path)])
            checks.save(item)
            self.assertEqual(checks.records(), [item])
            catalog.write_json(path, {**data, "extra": "edited"})
            with self.assertRaisesRegex(ValueError, "Changed AI log"):
                checks.records()
