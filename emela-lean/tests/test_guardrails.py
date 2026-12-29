"""Negative controls. All changes are confined to memory or a temporary directory."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import catalog
import changes
import extract
import sources
from pairs import CLAIMS


class Guardrails(unittest.TestCase):
    def test_changes_preserve_deletions_and_unpaired_work(self):
        removed, new = "crates/a/src/old.rs", "crates/a/src/new.rs"
        old = {"sections": {"gone": "a", "changed": "a"}, "implementation": {removed: "a"}}
        current = {"sections": {"added": "b", "changed": "b", "note": "b"},
                   "implementation": {new: "b", "crates/a/tests/item.rs": "b"}}
        sections = {key: {"kind": "参考" if key == "note" else "対象"}
                    for key in current["sections"]}
        pairs = [{"id": "A", "sections": ["gone"], "implementation": [{"path": removed}]}]
        groups = {"A": {"reaches": []}, "B": {"reaches": ["A"]}, "C": {"reaches": []}}
        report = changes.differences(old, current, pairs, groups, sections)
        self.assertEqual(report["direct"], {"A": {"sections": ["gone"], "files": [removed]}})
        self.assertEqual(report["dependent"], {"B": ["A"]})
        self.assertEqual(report["unpaired_changed_sources"], [new])
        self.assertEqual(report["unpaired_changed_sections"], ["added", "changed"])
        self.assertEqual(report["removed_files"], [removed])
        self.assertEqual(report["removed_sections"], ["gone"])

    def test_inspection_rejects_stale_proof_graph(self):
        pins = sources.pins()
        with patch.object(changes.dependencies, "hashes", return_value={}):
            with self.assertRaisesRegex(ValueError, "stale proof graph"):
                changes.inspect(pins["emela"], pins["spec"], extract.ROOT / ".scratch")

    def test_missing_link_is_an_error(self):
        proofs, _ = catalog.theorem_sources()
        sections = catalog.sections()
        del sections["dyn.order"]
        files = set(catalog.tracked(extract.EMELA, "crates"))
        with self.assertRaisesRegex(ValueError, "missing specification"):
            catalog.bindings(sections, files, proofs)

    def test_missing_theorem_is_an_error(self):
        proofs, _ = catalog.theorem_sources()
        del proofs["Emela.Frontend.all_words"]
        with self.assertRaisesRegex(ValueError, "missing theorem"):
            catalog.bindings(catalog.sections(), set(catalog.tracked(extract.EMELA, "crates")), proofs)

    def test_stale_output_is_an_error(self):
        with tempfile.TemporaryDirectory(dir=extract.ROOT) as tmp:
            path = Path(tmp) / "stale.md"
            path.write_text("old\n")
            with patch.object(catalog, "publications", return_value={path: "new\n"}):
                with self.assertRaisesRegex(ValueError, "stale files"):
                    catalog.check_catalog()
            self.assertEqual(path.read_text(), "old\n")

    def test_missing_anchor_is_an_error(self):
        first = CLAIMS[0]._replace(sources=[(extract.NAMES, "deliberately absent anchor")])
        with patch.object(catalog, "CLAIMS", [first]):
            with self.assertRaisesRegex(ValueError, "anchor"):
                catalog.bindings(catalog.sections(), {extract.NAMES}, catalog.theorem_sources()[0])

    def test_stale_refs_are_an_error(self):
        new = dict(sources.pins(), spec="1" * 40)
        with patch.object(sources, "heads", return_value=new):
            with self.assertRaisesRegex(ValueError, "main moved"):
                sources.compare_main()

    def test_cached_lookahead_rejects_unmodeled_slices(self):
        import layout
        source = (extract.EMELA / layout.BREAKS).read_text()
        for old, new in [
            ("let mut next = 0;", "let mut next = 1;"),
            ("tokens[i + 1..]", "tokens[i..]"),
            ("&tokens[next..]", "&tokens[next + 1..]"),
            ("is_skipped(t.kind)", "t.kind.is_trivia()"),
            ("if next <= i", "if next >= i"),
            ("starts_postfix_match(line)", "starts_postfix_match(&tokens[i..])"),
        ]:
            with self.subTest(old=old):
                self.assertIn(old, source)
                with self.assertRaises(ValueError):
                    layout.position(source.replace(old, new))

    def test_unknown_rust_fails_closed(self):
        text = (extract.EMELA / extract.FOLD).read_text()
        other = text.replace("a.wrapping_add(b)", "a.saturating_add(b)")
        with self.assertRaisesRegex(ValueError, "unsupported source"):
            extract.fold_recipes(other, "fold_int", "Int")

    def test_dirty_source_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            sources.git(path, "init", "-q")
            f = path / "test"
            f.write_text("initial")
            sources.git(path, "add", "test")
            sources.git(path, "-c", "user.name=Local Test", "-c", "user.email=test@invalid.example",
                        "-c", "commit.gpgsign=false", "commit", "-q", "-m", "fixture")
            sha = sources.git(path, "rev-parse", "HEAD").strip()
            sources.clean_checkout(path, sha)
            f.write_text("tampered")
            with self.assertRaisesRegex(ValueError, "changes in"):
                sources.clean_checkout(path, sha)

    def test_lean_rejects_unguarded_division_and_wrong_operation(self):
        # Two mutations are translated successfully. Each must break the real
        # arithmetic proof, rather than merely being caught by string hashes.
        original = (extract.EMELA / extract.FOLD).read_text()
        arith = (extract.ROOT / "Emela/Arithmetic.lean").read_text()
        for old, new in [
                ("BinOp::Div if b == 0 => Value::Deopt,", ""),
                ("a.wrapping_add(b)", "a.wrapping_sub(b)")]:
            with self.subTest(old=old), tempfile.TemporaryDirectory(dir=extract.ROOT) as tmp:
                changed = original.replace(old, new, 1)
                recipe = extract.fold_recipes(changed, "fold_int", "Int")
                base = extract.fold_recipes(original, "fold_int", "Int")
                self.assertNotEqual(base, recipe)
                source = extract.generate().replace(base, recipe)
                combined = source + "\n" + arith.replace("import Emela.Extracted", "")
                p = Path(tmp) / "Mutation.lean"
                p.write_text(combined)
                proc = subprocess.run(["lake", "env", "lean", p], cwd=extract.ROOT,
                                      text=True, capture_output=True, timeout=90)
                self.assertNotEqual(proc.returncode, 0)
                error = proc.stdout + proc.stderr
                self.assertIn("unsolved goals", error, error[:1300])
                self.assertNotIn("unknown module", error.lower())

    def test_impacted_pairs_follow_content_and_removed_inputs(self):
        import review
        previous = {"sections": {"number": "1", "list": "2"}, "implementation": {"src": "a"}}
        candidate = {"sections": {"number": "1", "new": "3"}, "implementation": {"src": "b"}}
        pairs = [{"id": "sort", "sections": ["list"], "implementation": []},
                 {"id": "entry", "sections": ["number"], "implementation": [{"path": "src"}]},
                 {"id": "unaffected", "sections": ["number"], "implementation": []}]
        touched, links = review.impact(previous, candidate, pairs)
        self.assertEqual(touched["sections"], {"list", "new"})
        self.assertEqual(links, {"sort": (["list"], []), "entry": ([], ["src"])})

    def test_impact_follows_theorems_not_shared_group_labels(self):
        import dependencies
        import review
        groups = [dict(id=k, kind="モデル", theorems=list(names), sections=[k], implementation=[])
                  for k, names in [("first", "a"), ("middle", "bc"), ("end", "d"), ("separate", "e")]]
        edges = [("rule", []), ("a", ["rule"]), ("b", ["aux"]), ("aux", ["b", "a"]),
                 ("c", []), ("d", ["b"]), ("e", ["c"])]
        with patch.object(dependencies, "generated_definitions", return_value={"rule": {}}):
            data = dependencies.index(edges, {"pairs": groups, "theorems": list("abcde")})
        self.assertEqual(data["theorems"]["d"], dict(uses=["b"], reaches=["a", "b"], extracted=["rule"]))
        self.assertEqual(dependencies.downstream(data["groups"], ["first"]),
                         {"middle": ["first"], "end": ["first"]})
        before = dict(implementation={}, sections={"first": "v1"}, other={})
        after = dict(implementation={}, sections={"first": "v2"}, other={"spec/proposals/new": "x"})
        pins = dict(spec="1", emela="2")
        text, changed, affected = review.report(before, after, groups, pins, pins, data["groups"])
        self.assertEqual(changed["other"], {"spec/proposals/new"})
        self.assertEqual(list(affected), ["first"])
        self.assertIn("docs/PAIRS.md#end", text)
        self.assertNotIn("#separate", text)

    def test_extraction_requires_real_references(self):
        import dependencies
        db = dict(theorems=["a"], pairs=[dict(id="claim", kind="抽出＋モデル", theorems=["a"])])
        with patch.object(dependencies, "generated_definitions", return_value={"rule": {}}):
            with self.assertRaisesRegex(ValueError, "no references"):
                dependencies.index([("a", []), ("rule", [])], db)
            with self.assertRaisesRegex(ValueError, "missing Lean declarations"):
                dependencies.index([("a", ["rule"])], db)

    def test_block_hash_ignores_line_offsets_but_catches_subsections(self):
        import review
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = "# A\ntext\n```\n# not a heading\n```\n## X\nbody\n# B\nbody\n"
            def fingerprint(txt, n):
                (root / "file").write_text(txt)
                return review.section_blocks(root, {"a": {"path": "file", "line": n},
                                                    "b": {"path": "file", "line": n + 7}})
            orig = fingerprint(first, 1)
            self.assertEqual(orig, fingerprint("\n" + first, 2))
            self.assertEqual(review.delta(orig, fingerprint(first.replace("body", "word", 1), 1)), {"a"})

    def test_lean_rejects_a_sort_that_takes_the_right_tie_first(self):
        src = (extract.EMELA / "crates/emela-core/lib/core/list.emel").read_text()
        other = src.replace("Greater -> merge_onto(xs, ys_rest, f, [y, ..acc])",
                            "Greater -> merge_onto(xs, ys_rest, f, [y, ..acc])\n"
                            "Equal -> merge_onto(xs, ys_rest, f, [y, ..acc])", 1)
        a, b = extract.sort_selector(src), extract.sort_selector(other)
        self.assertNotEqual(a, b)
        model = (extract.ROOT / "Emela/StableSort.lean").read_text()
        proof = model[model.index("theorem ties_go_left"):model.index("def mergeOnto")]
        with tempfile.TemporaryDirectory(dir=extract.ROOT) as tmp:
            path = Path(tmp) / "Unstable.lean"
            path.write_text("import Std\n" + b + "\n\n" + proof)
            result = subprocess.run(["lake", "env", "lean", path], cwd=extract.ROOT,
                                    capture_output=True, text=True, timeout=90)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("rfl", result.stdout + result.stderr)
            self.assertIn("takeLeft Ordering.eq", result.stdout + result.stderr)

    def test_audit_rejects_an_unfinished_proof(self):
        audit = (extract.ROOT / "Audit.lean").read_text()
        source = audit.replace("run_cmd do",
                               "theorem Emela.Temporary.unproved : False := by sorry\n\nrun_cmd do", 1)
        with tempfile.TemporaryDirectory(dir=extract.ROOT) as tmp:
            path = Path(tmp) / "Pending.lean"
            path.write_text(source)
            proc = subprocess.run(["lake", "env", "lean", path], cwd=extract.ROOT, text=True,
                                  capture_output=True, timeout=120)
            error = proc.stdout + proc.stderr
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("Unexpected dependency", error)
            self.assertIn("sorryAx", error)
            self.assertIn("Temporary.unproved", error)

    def test_offline_report_covers_every_registered_theorem(self):
        import json
        import re
        html = (catalog.DOCS / "index.html").read_text()
        raw = re.search(r'<script type="application/json" id="data">(.*?)</script>', html, re.S)
        self.assertIsNotNone(raw)
        data = json.loads(raw[1])
        self.assertEqual(set(data["proofText"]), set(catalog.theorem_sources()[0]))
        self.assertEqual(data["graph"], json.loads((catalog.DOCS / "dependencies.json").read_text()))
        self.assertEqual(set(data["graph"]["theorems"]), set(data["proofText"]))
        self.assertEqual(set(data["definitionText"]), set(data["graph"]["definitions"]))
        for name, body in data["definitionText"].items():
            self.assertTrue(body.startswith("def " + name.split(".")[-1]), name)
            self.assertTrue(":=" in body or "=>" in body, name)
        for name, body in data["proofText"].items():
            self.assertTrue(body.startswith("theorem " + name.split(".")[-1]))
            self.assertIn(":=", body, name)
        for group in data["pairs"]:
            for spot in group["implementation"]:
                self.assertIn(group["id"], data["files"][spot["path"]]["pairs"])
                self.assertIn(spot["anchor"], data["sourceText"][spot["path"] + ":" + str(spot["line"])])
        self.assertNotIn("<", raw[1])

    def test_every_diagnostic_link_points_to_its_definition(self):
        import json
        import diagnostic_codes as codes
        data = json.loads((catalog.DOCS / "catalog.json").read_text())
        rows = data["diagnostics"]
        groups = {p["id"] for p in data["pairs"]}
        self.assertEqual(rows, codes.index(groups))
        self.assertEqual(len(rows), 214)
        self.assertEqual(sum(bool(r["bindings"]) for r in rows.values()), 204)
        self.assertEqual(sum(len(r["bindings"]) for r in rows.values()), 208)
        self.assertEqual({k for k,r in rows.items() if not r["bindings"] and not r["retired"]},
                         {"E1406", "E1501", "E1502", "E1503", "W4101", "W9001"})
        for code in ("E1501", "E1502", "E1503"):
            self.assertIn("markup-stage", rows[code]["pairs"])
        self.assertEqual(rows["W3003"]["bindings"][0]["name"], "code::OMITTED_ANNOTATIONS")
        self.assertIn("public-signature", rows["W3003"]["pairs"])
        self.assertEqual({k for k,r in rows.items() if r["bindings"] and r["retired"]}, {"E4202"})
        self.assertEqual(rows["E2308"]["bindings"][0]["name"], "code::DEPENDENCY_IN_BOTH")
        self.assertIn("manifest-code", rows["E2308"]["pairs"])
        self.assertIn("binding-const", rows["E3108"]["pairs"])
        self.assertEqual(rows["E3108"]["bindings"][0]["name"], "code::REFUTABLE_BINDING")
        appendix = (extract.SPEC / codes.SPEC_FILE).read_text().splitlines()
        rust = {p: (extract.EMELA / p).read_text().splitlines() for p in [codes.SYNTAX, codes.CODES]}
        for code, row in rows.items():
            self.assertTrue(appendix[row["line"]-1].startswith("| " + code + " |"))
            for binding in row["bindings"]:
                source = rust[binding["path"]][binding["line"]-1]
                self.assertIn(binding["name"].split("::")[1], source)
                if binding["path"] == codes.SYNTAX:
                    self.assertIn(f'=> "{code}"', source)
                    self.assertEqual(binding["warning"], code.startswith("W"))
                else:
                    self.assertIsNone(binding["warning"])
        with self.assertRaisesRegex(ValueError, "review links for E2308"):
            codes.index(groups - {"manifest-code"})

    def test_swapped_diagnostic_and_unexpected_path_are_detected(self):
        import diagnostic_codes as codes
        syntax = (extract.EMELA / codes.SYNTAX).read_text()
        driver = (extract.EMELA / codes.CODES).read_text()
        with self.assertRaisesRegex(ValueError, "incomplete syntax map"):
            codes.entries(syntax.replace("Self::GuardAfterIf =>", "Self::Unregistered =>"), driver)
        with self.assertRaisesRegex(ValueError, "driver code"):
            codes.entries(syntax, driver + "\npub const UNHANDLED: &str = choose();\n")

    def test_export_requires_actual_theorems(self):
        import bundle
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "tiny.ndjson"
            p.write_text('{"in":1,"str":{"pre":0,"str":"Emela"}}\n'
                         '{"in":2,"str":{"pre":1,"str":"example"}}\n'
                         '{"def":{"name":2}}\n')
            with self.assertRaisesRegex(ValueError, "missing exported theorems"):
                bundle.inspect_export(p, ["Emela.example"])
            p.write_text(p.read_text().replace('"def"', '"thm"') +
                         '{"in":3,"str":{"pre":0,"str":"foreign"}}\n{"axiom":{"name":3}}\n')
            with self.assertRaisesRegex(ValueError, "unexpected axioms"):
                bundle.inspect_export(p, ["Emela.example"])

    def test_bundle_does_not_include_checkouts(self):
        import bundle
        import zipfile
        files = bundle.project_files()
        self.assertIn("check", files)
        self.assertIn("Emela.lean", files)
        self.assertTrue(all(k == ".gitignore" or not k.startswith(".") for k in files))
        self.assertFalse(any("__pycache__" in k or ".." in k or k.startswith("/") for k in files))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.zip"
            bundle.write_archive(path, files)
            with zipfile.ZipFile(path) as archive:
                info = archive.getinfo("emela-lean/check")
                self.assertTrue(info.external_attr >> 16 & 0o111)
                self.assertEqual(archive.read(info), files["check"])

    def test_bundle_refuses_changed_input(self):
        import bundle
        with patch.object(bundle, "project_files", return_value={"file": b"changed"}):
            with self.assertRaisesRegex(ValueError, "project changed"):
                bundle.seal(bundle.digests({"file": b"before"}), b"", None)

    def test_finding_links_follow_the_same_revisions(self):
        import re
        findings = (catalog.DOCS / "FINDINGS.md").read_text()
        for name, rev in sources.pins().items():
            prefix = f"https://github.com/emela-lang/{name}/"
            self.assertIn(f"{name} の {rev[:7]}]({prefix}tree/{rev})", findings)
            refs = re.findall(re.escape(prefix) + r"(?:tree|blob)/([^/)]+)", findings)
            self.assertEqual(set(refs), {rev})
            self.assertGreater(len(refs), 1)
        cited = list(sources.LINE_LINK.finditer(findings))
        self.assertEqual(len(cited), len(re.findall(r"https://github\.com/emela-lang/[^/]+/blob/", findings)))
        for link in cited:
            repo, _, name, lo, hi = link.groups()
            lines = (sources.REPOS[repo] / name).read_text().splitlines()
            self.assertTrue(1 <= int(lo) <= int(hi or lo) <= len(lines), link[0])

    def test_manual_findings_move_only_when_unambiguous(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            before = root / "old" / "spec"
            after = root / "new" / "spec"
            before.mkdir(parents=True)
            after.mkdir(parents=True)
            a, b = "1" * 40, "2" * 40
            page = root / "FINDINGS.md"
            link = f"https://github.com/emela-lang/spec/blob/{a}/item.md#L1-L2"
            page.write_text(link)
            (before / "item.md").write_text("text\nstays\n")
            def update():
                return sources.repin_findings(page, before.parent, after.parent,
                                              {"spec": a}, {"spec": b})
            for changed in ["text\nchanged\n", "top\ntext\nstays\ntext\nstays\n"]:
                (after / "item.md").write_text(changed)
                self.assertEqual(update(), [link])
                self.assertEqual(page.read_text(), link)
            (after / "item.md").write_text("top\ntext\nstays\n")
            self.assertEqual(update(), [])
            self.assertEqual(page.read_text(), link.replace(a, b).replace("L1-L2", "L2-L3"))

    def test_links_in_markdown_are_resolvable(self):
        import re
        for page in [extract.ROOT / "README.md", *catalog.DOCS.glob("*.md")]:
            for url in re.findall(r'\]\(([^)\s]*)\)', page.read_text()):
                if url.startswith("https://"):
                    continue
                path, _, anchor = url.partition("#")
                file = (page.parent / path).resolve() if path else page
                self.assertTrue(file.exists(), (page, url))
                if not anchor:
                    continue
                if anchor.startswith("L") and anchor[1:].isdecimal():
                    self.assertIn(int(anchor[1:]), range(1, len(file.read_text().splitlines()) + 1), url)
                else:
                    self.assertIn("## " + anchor, file.read_text().splitlines(), (page, url))

    def test_name_resolution_checks_both_handler_lookups(self):
        import checker
        exprs = (extract.EMELA / checker.ITEMS).read_text()
        types = (extract.EMELA / checker.TYPE_NS).read_text()
        rule = checker.twin_handler(exprs, types)
        self.assertNotEqual(rule, checker.twin_handler(
            exprs.replace("s.arg_list().is_some()", "s.arg_list().is_none()"), types))
        for item, lookup in [
            (exprs.replace("Expected::BoundItem", "Expected::WithItem"), types),
            (exprs, types.replace("twin_handler(def)", "other(def)")),
            (exprs.replace("res = Res::Def(handler);", "res = Res::Def(effect);"), types),
        ]:
            with self.assertRaises(ValueError):
                checker.twin_handler(item, lookup)

    def test_shared_object_walk_rejects_unmodeled_runtime_and_emitter_changes(self):
        import emitters
        for source, before, after in [
            ("runtime.mjs", "seen?.has(x)", "seen?.has(y)"),
            ("runtime.mjs", "++walked", "walked++"),
            ("runtime.mjs", "stack.push(x[k], y[k])", "stack.push(y[k], y[k])"),
            ("emit/equality.rs", "Type::Float | Type::Any", "Type::Float"),
            ("emit/equality.rs", "seen.insert(t)", "seen.contains(&t)"),
        ]:
            def read(name):
                content = (extract.EMELA / name).read_text()
                if name == emitters.JS + source:
                    self.assertIn(before, content)
                    return content.replace(before, after)
                return content
            with self.subTest(source=source, before=before), self.assertRaises(ValueError):
                emitters.structural(read)

    def test_mutations_in_compiler_rules_break_specific_theorems(self):
        import checker
        import checked
        import intervals
        import digits
        import layout
        import inference
        import positions
        import rawlex
        guards = (extract.EMELA / intervals.FUSION).read_text()
        bounds = (extract.EMELA / intervals.BOUNDS).read_text()
        patterns = (extract.EMELA / checker.MATCH).read_text()
        spec = (extract.SPEC / "spec/language/06-functions.md").read_text()
        def policy(code):
            return list(checker.patterns(code, spec))[2]

        lexer = (extract.EMELA / digits.LEXER).read_text()
        breaks = (extract.EMELA / layout.BREAKS).read_text()
        infer = (extract.EMELA / inference.INFER).read_text()
        runtime = (extract.EMELA / checked.JS).read_text()
        def shortcut(source):
            import emitters
            return emitters.structural(lambda path: source if path == checked.JS
                                        else (extract.EMELA / path).read_text())

        def release_hold(source):
            return checker.holds(source, (extract.EMELA / checker.JS_RELEASE).read_text(),
                                 (extract.EMELA / checker.LIR_RELEASE).read_text())

        def release_roots(source):
            return checker.release_roots((extract.EMELA / checker.IR).read_text(), source)

        def fusion_cache(source):
            return checker.fusion_cache(source, (extract.EMELA / checker.OPTIMIZER).read_text(),
                                        (extract.EMELA / checker.FUSION_LIST).read_text())

        def byte_cap(source):
            guard = checked.javascript(source, (extract.EMELA / checked.JS_CALL).read_text(), "UInt8", True)
            return ".js, .uint8, .add => " + guard

        array_file = "crates/emela-core/lib/std/array.emel"

        def midpoint(source):
            def read(path):
                return source if path == array_file else (extract.EMELA / path).read_text()
            return extract.arrays(read, extract.SPEC)[0]

        mutations = [
            ("binding-priority", checker.binding_sites, (extract.EMELA / extract.TYPES).read_text(),
             "if !result.missing.is_empty()", "if result.missing.is_empty()",
             "Checker", "BindingCheck", "whole_iff", "location_iff"),
            ("fusion-cache", fusion_cache, (extract.EMELA / checker.FUSION_SWEEP).read_text(),
             "if done.applied > 0 {", "if done.applied == 0 {",
             "Checker", "PipelineCache", "preserves", "same_trace"),
            ("release-roots", release_roots, (extract.EMELA / checker.UNMADE).read_text(),
             "if r.body.may_suspend()", "if !r.body.may_suspend()",
             "Checker", "ReleaseRoots", "hold_iff", "paired"),
            ("release-lambda", release_hold, (extract.EMELA / checker.IR).read_text(),
             "Expr::Lambda { .. } => false,", "Expr::Lambda { .. } => true,",
             "Checker", "Suspension", "step_iff", "scan_iff"),
            ("float-shortcut", shortcut, runtime, "!floats || typeof", "floats || typeof",
             "Extracted", "Structural", "shortcut_object", "shortcut_leaf"),
            ("midpoint", midpoint, (extract.EMELA / array_file).read_text(),
             "(low + high) / 2", "(low + high) / 3",
             "Extracted", "Search", "midpoint_small", "lower_bound"),
            ("spaces", rawlex.selectors, lexer, r"[ \t]+", "[ ]+",
             "SourceRules", "Source", "horizontal", "classify_exact"),
            ("diagnostic-column", positions.cli, (extract.EMELA / positions.CLI).read_text(),
             "before.chars().count() + 1", "before.chars().count() + 0",
             "PositionRules", "Positions", "command_position", "editor_position"),
            ("byte-overflow", byte_cap, runtime, "r > 255", "r > 256",
             "CheckedRules", "Checked", "check_exact", "widened"),
            ("literal", digits.token_rules, lexer, "[0-9][0-9_]*", "[0-8][0-8_]*",
             "DigitRules", "Numerals", "alphabet", "radix_exact"),
            ("continuation", layout.transitions, breaks, "(ErrorSet::AfterItem, DOT)",
             "(ErrorSet::BeforeItem, DOT)", "LayoutRules", "Layout", "phase_correct", "item_finishes"),
            ("cache-boundary", layout.position, breaks, "if next <= i", "if next < i",
             "LayoutRules", "LayoutCache", "refresh", "hold"),
            ("cache-offset", layout.position, breaks, "next = i + 1 +", "next = i + 0 +",
             "LayoutRules", "LayoutCache", "refresh", "hold"),
            ("constraint", inference.state_changes, infer, " || self.is_int_var(*y)", " && self.is_int_var(*y)",
             "InferenceRules", "IntegerVars", "record_iff", "committed"),
            ("guard", intervals.translate_guard, guards, "op: BinOp::Lt,", "op: BinOp::Le,",
             "RangeRules", "Bounds", "guard_iff", "provable"),
            ("removal", intervals.eliminate, bounds, "hi < len as i128", "hi <= len as i128",
             "RangeRules", "Bounds", "provable", "exact_for_range"),
            ("guarded", policy, patterns, "if !arm.guarded {", "if arm.guarded {",
             "Checker", "Matching", "eligible", "useful_iff"),
        ]
        for key, translate, original, old, new, gen, mod, proof, stop in mutations:
            with self.subTest(key=key), tempfile.TemporaryDirectory(dir=extract.ROOT) as tmp:
                before = translate(original)
                after = translate(original.replace(old, new))
                self.assertNotEqual(before, after)
                root = extract.ROOT / "Emela"
                rules = (root / (gen + ".lean")).read_text()
                self.assertEqual(rules.count(before), 1)
                model = (root / (mod + ".lean")).read_text()
                start = model.index("namespace Emela." + mod)
                model = model[start:model.index("theorem " + stop)].rstrip()
                if model.endswith("-/"):
                    model = model[:model.rindex("/--")]
                if mod == "ReleaseRoots":
                    uses = (root / "Suspension.lean").read_text()
                    model = uses[uses.index("namespace Emela.Suspension"):] + "\n" + model
                if mod == "Bounds":
                    # A witness for the same parsed condition avoids importing
                    # the unmutated generated definitions through Ranges.
                    model = model.replace("open RangeRules Ranges Folding", "open RangeRules")
                    uses = (root / "Ranges.lean").read_text()
                    model = model.replace("theorem guard_iff", uses[uses.index("def Contains"):uses.index("theorem range_iff")] +
                                          "theorem guard_iff")
                path = Path(tmp) / "Mutation.lean"
                header = "import Emela.Arrays\n" if mod == "Bounds" else ""
                suffix = "\n" + model + "\nend Emela." + mod + "\n"
                path.write_text(header + rules + suffix)
                baseline = subprocess.run(["lake", "env", "lean", path], cwd=extract.ROOT,
                                          capture_output=True, text=True, timeout=90)
                self.assertEqual(baseline.returncode, 0, baseline.stdout + baseline.stderr)
                path.write_text(header + rules.replace(before, after) + suffix)
                result = subprocess.run(["lake", "env", "lean", path], cwd=extract.ROOT,
                                        capture_output=True, text=True, timeout=90)
                diagnostic = result.stdout + result.stderr
                self.assertNotEqual(result.returncode, 0, proof)
                self.assertNotIn("Unknown identifier", diagnostic)
                self.assertNotIn("unknown module", diagnostic.lower())
                if key == "float-shortcut":
                    self.assertIn("eqShortcut true false true", diagnostic)
                    self.assertIn("is not definitionally equal", diagnostic)
                else:
                    self.assertRegex(diagnostic, "unsolved goals|omega could not prove|[Tt]ype mismatch")

    def test_report_has_checkable_pair_references(self):
        import json
        data = json.loads((catalog.DOCS / "catalog.json").read_text())
        names = []
        for pair in data["pairs"]:
            names.extend(pair["theorems"])
            for key in pair["checks"]:
                for source in data["checks"][key]["sources"]:
                    body = (extract.ROOT / source["path"]).read_text().splitlines()
                    self.assertIn(source["line"], range(1, len(body) + 1))
        self.assertCountEqual(names, list(data["theorems"]))
        self.assertEqual(set(data["checks"]), {name for p in data["pairs"] for name in p["checks"]})

    def test_unexpected_inference_side_effect_fails_closed(self):
        import inference
        body = (extract.EMELA / inference.INFER).read_text()
        changed = body.replace("self.int_vars.push(root);", "self.int_vars.clear();")
        with self.assertRaisesRegex(ValueError, "union side effects"):
            inference.state_changes(changed)

    def test_coverage_includes_auxiliary_git_trees(self):
        import json
        records = json.loads((catalog.DOCS / "inputs.json").read_text())
        self.assertIn("spec/tools/spec/src/main.emel", records["other"])
        for repo, path in (("emela", extract.EMELA), ("spec", extract.SPEC)):
            prefix = repo + "/"
            seen = {name[len(prefix):] for name in records["other"] if name.startswith(prefix)}
            if repo == "emela":
                self.assertTrue(seen.isdisjoint(records["implementation"]))
                seen.update(records["implementation"])
            self.assertEqual(seen, set(catalog.tracked(path, ".")))
