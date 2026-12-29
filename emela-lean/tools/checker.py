"""Extract guard policy, length splits and experimental feature tables."""
import re

from diagnostic_codes import CODES
from extract import EMELA, SPEC, TYPES, compact, equations, function, only, parse, require, strings

MATCH = "crates/emela-types/src/exhaustiveness.rs"
SHAPES = "crates/emela-types/src/exhaustiveness/coverage.rs"
FEATURES = "crates/emela-driver/src/project/experimental.rs"
RESOLVE = "crates/emela-resolve/src/lib.rs"
SYNTAX = "crates/emela-syntax/src/lib.rs"
MAP = "crates/emela-core/lib/std/map.emel"
SET = "crates/emela-core/lib/std/set.emel"
PATTERNS = "crates/emela-types/src/check.rs"
TYPE_ERRORS = "crates/emela-types/src/diagnostic.rs"
DRIVER = "crates/emela-driver/src/diagnostic/types.rs"
ITEMS = "crates/emela-resolve/src/resolve/lower/exprs.rs"
TYPE_NS = "crates/emela-resolve/src/resolve/lower/types.rs"


IR = "crates/emela-core/src/ir.rs"
JS_RELEASE = "crates/emela-codegen-js/src/emit/effects.rs"
LIR_RELEASE = "crates/emela-lir/src/from_core/control.rs"


def holds(ir, js, lir):
    """Extract suspension markers and the boundary of a release-body walk."""
    for src, use in [
        (js, "let holds = r.body.may_suspend(); if holds {"),
        (lir, "let hold = release.body.may_suspend();"),
    ]:
        require(use in compact(src), "review release hold selection")
    text = compact(re.sub(r"//[^\n]*", "", ir))
    rule = only(
        r"pub fn may_suspend\(&self\) -> bool \{ match self \{ "
        r"Expr::Lambda \{ \.\. \} => (true|false), "
        r"Expr::Call \{ suspends: (true|false), \.\. \} => (true|false), "
        r"Expr::Fiber \{ op, \.\. \} if (!?)op\.suspends\(\) => (true|false), "
        r"_ => \{ let mut found = (true|false); "
        r"self\.for_each_child\(&mut \|c\| found = found (\|\||&&) c\.may_suspend\(\)\); found \} \} \}",
        text, "suspension walk")
    ops = only(
        r"pub fn suspends\(self\) -> bool \{ match self \{ "
        r"FiberOp::Kernel\(KernelOp::Capture \{ suspends, \.\. \}\) => (!?)suspends, "
        r"op => op (==|!=) FiberOp::Kernel\(KernelOp::Stop\), \} \}", text, "suspending operations")
    require(rule[6] == "false" and rule[7] == "||", "review child aggregation")
    negative = "!" if rule[2] == "false" else ""
    stop = "true" if ops[2] == "==" else "false"
    return ("inductive HoldSite where\n"
            "  | lambda | call (flag : Bool) | capture (flag : Bool) | stop | other\n"
            "  deriving DecidableEq\n\n"
            "def holdStep (children : Bool) : HoldSite → Bool\n"
            f"  | .lambda => {rule[1]}\n"
            f"  | .call flag => if {negative}flag then {rule[3]} else children\n"
            f"  | .capture flag => if {rule[4]}{ops[1]}flag then {rule[5]} else children\n"
            f"  | .stop => if {rule[4]}{stop} then {rule[5]} else children\n"
            f"  | .other => if {rule[4]}(!{stop}) then {rule[5]} else children")


UNMADE = "crates/emela-core/src/opt/unmade.rs"


def release_roots(ir, unmade):
    """Extract only the scheduler requests of a With sequence, before graph closure."""
    code = compact(re.sub(r"//[^\n]*", "", unmade))
    only(r"fn expr_if\(&mut self, runs: bool, e: &'a Expr\) -> bool \{ "
         r"if runs \{ return self.expr\(e\); \} "
         r"if !matches!\(e, Expr::Var\(_\) \| Expr::Lit\(_\)\) && !is_panic\(e\) "
         r"\{ self.dead.push\(std::ptr::from_ref\(e\)\); \} false \}", code, "conditional walk")
    flow = only(
        r"Expr::With \{ binds, body \} => \{ let mut runs = true; for b in binds \{ "
        r"runs = self.expr_if\(runs, &b.value\) (&&|\|\|) self.has_value\(m.locals\[b.var\].ty\); "
        r"if let Some\(r\) = &b.release \{ self.expr_if\(runs, &r.body\); "
        r"if (!?)runs \{ self.scheduled\(\|s\| s.for_release\(\)\); "
        r"if (!?)r.body.may_suspend\(\) \{ self.scheduled\(\|s\| s.for_hold\(\)\); "
        r"\} \} \} \} self.expr_if\(runs, body\) \}", code, "scheduler roots in With")
    entries = []
    for name, size in (("release", 1), ("hold", 2)):
        fields = only(rf"pub fn for_{name}\(&self\) -> \[FnId; {size}\] \{{ \[([^]]+)\] \}}",
                      compact(ir), f"Scheduler::for_{name}")[1].split(", ")
        require(len(fields) == size and all(x in {"self.release_failed", "self.hold", "self.released"}
                                             for x in fields), "unknown scheduler entry")
        entries.append("[" + ", ".join(x[4:] for x in fields) + "]")
    return ("inductive ReleaseRoot where\n"
            "  | release_failed | hold | released\n"
            "  deriving DecidableEq\n\n"
            "def nextInit (runs ends inhabited : Bool) : Bool :=\n"
            f"  (runs && ends) {flow[1]} inhabited\n\n"
            "def releaseRoots (runs suspends : Bool) : List ReleaseRoot :=\n"
            f"  if {flow[2]}runs then {entries[0]} ++ (if {flow[3]}suspends then {entries[1]} else [])\n"
            "  else []")


OPTIMIZER = "crates/emela-core/src/opt/mod.rs"
FUSION_SWEEP = "crates/emela-core/src/opt/fusion/mod.rs"
FUSION_LIST = "crates/emela-core/src/opt/fusion/list.rs"


def fusion_cache(sweep, opt, pipeline):
    """Match the memoized part of the loop, including the cached absence of a pipeline."""
    def body(src):
        return compact(re.sub(r"//[^\n]*", "", src))

    loop = only(
        r"let mut summaries = None; for law in self::laws\(\) \{ "
        r"if !law.in_sweeps\(\) \|\| !laws.is_enabled\(law.id\) \{ continue; \} "
        r"if applied >= budget \{ stats.deopt \+= 1; continue; \} "
        r"let done = match law.stage \{ Stage::Sweep\(body\) => body\(m, core_fns\), "
        r"Stage::Pipeline\(body\) => \{ match summaries.get_or_insert_with\(\|\| "
        r"list::pipeline_summaries\(m, core_fns\)\) \{ Some\(summaries\) => "
        r"body\(m, core_fns, summaries\), None => LawRun::default\(\), \} \} "
        r"Stage::Monomorphic \| Stage::Reserved => continue, \}; "
        r"if done.applied (>|==|>=) 0 \{ summaries = None; \} applied \+= done.applied; "
        r"stats.merge\(done.stats\); super::check_after\(m, done.applied (>|==|>=) 0\); \} applied \}",
        body(sweep), "pipeline summary lifetime")
    gate = only(r"fn check_after\(m: &Module, rewrote: bool\) \{ if (!?)rewrote \{ check\(m\); \} \} "
                r"pub\(crate\) fn check\(m: &Module\) \{ #\[cfg\(debug_assertions\)\] "
                r"if let Err\(errors\) = crate::ir::verify\(m\)", body(opt), "debug-only IR check")
    require(".any(|(_, f)| has_pipeline(&f.body, core_fns)) .then(|| effect::of_module(m))"
            in body(pipeline), "review pipeline summary construction")
    op = {">": ">", "==": "=", ">=": "≥"}
    return ("def prepareSummary {α : Type} (needs : Bool) (c : Option (Option α)) (build : Unit → Option α) :=\n"
            "  match needs, c with\n"
            "  | true, none => some (build ())\n"
            "  | _, _ => c\n\n"
            "def finishSummary {α : Type} (applied : Nat) (c : Option (Option α)) :=\n"
            f"  if applied {op[loop[1]]} 0 then none else c\n\n"
            "def checkSummary (applied : Nat) : Bool :=\n"
            f"  {gate[1]}decide (applied {op[loop[2]]} 0)")


def twin_handler(exprs, types):
    """Read both places where resolution can switch from an effect to its built-in handler."""
    exprs = compact(re.sub(r"//[^\n]*", "", exprs))
    types = compact(re.sub(r"//[^\n]*", "", types))
    for dispatch in (
        "Some(s) => self.supply_item(&s, Expected::BoundItem)?",
        "self.supplied(&s, Expected::HandlerOrEffect)",
        "Some((self.supply_item(&s, Expected::WithItem)?, None))",
        "let item = self.supplied(s, expected)?;",
    ):
        require(dispatch in exprs, "review name resolution of with/by items")
    sites = {"WithItem": "plain", "HandlerOrLayer": "layer", "BoundItem": "named", "HandlerOrEffect": "byItem"}
    expected = r"Expected::(\w+) \| Expected::(\w+)"
    first = only(r"let def = match expected \{ " + expected +
                 r" => \{ self\.r\.twin_handler\(def\)\.unwrap_or\(def\) \} _ => def, \};",
                 types, "unconditional handler contexts")
    second = only(r"let mut res = self\.resolve_type_ns\(&p, expected\); if matches!\(expected, " +
                  expected + r"\) && s\.arg_list\(\)\.is_(some|none)\(\) && let Res::Def\(effect\) = res "
                  r"&& let Some\(handler\) = self\.r\.twin_handler\(effect\) \{ res = Res::Def\(handler\); \} "
                  r"let label = self\.member_label\.take\(\); let args = self\.supply_args\(s, res\);",
                  exprs, "parenthesized handler contexts")
    require(set(first.groups() + second.groups()[:2]) == sites.keys(), "review handler contexts")
    test = "args" if second[3] == "some" else "!args"
    return ("inductive SupplySite where\n  | plain | layer | named | byItem\n  deriving DecidableEq\n\n"
            "def opensBuiltin (site : SupplySite) (args twin : Bool) : Bool :=\n"
            "  twin && match site with\n"
            f"    | .{sites[first[1]]} | .{sites[first[2]]} => true\n"
            f"    | .{sites[second[1]]} | .{sites[second[2]]} => {test}")


def binding_sites(body):
    """Keep the order of the two early exits and where each error points."""
    arm = only(r"^ +CoverageSite::Binding \{ pat, ty \} => \{(.*?)^ {16}\}$", body, "binding coverage")[1]
    branch = parse(re.escape(compact("""
        let ty = self.ctx.resolve(&ty);
        if ty == Ty::Error { continue; }
        let arm = shapes.arm(pat, &ty, false);
        let result = check_match(&shapes, &ty, &[arm]);
        if NEGATEresult.missing.is_empty() {
            self.diags.push(Diagnostic {
                span: Some(self.program.pats[pat].span),
                kind: DiagnosticKind::RefutableBinding {
                    missing: witnesses(&result.missing),
                    ensure: self.sees_feature(emela_resolve::ENSURE),
                },
            });
            continue;
        }
        for (def, span) in crate::check::pat_consts(self.program, pat) {
            self.diags.push(Diagnostic {
                span: Some(span),
                kind: DiagnosticKind::ConstInBinding {
                    name: self.program.defs[def].name.clone(),
                },
            });
        }
    """)).replace("NEGATE", r"(!?)"), compact(re.sub(r"//[^\n]*", "", arm)), "binding guard")
    return f"""def bindingSites (typeError exhaustive : Bool) (spans : List Nat) : List (Option Nat) :=
  if typeError then []
  else if {branch[1]}exhaustive then [none]
  else spans.map some"""


def bindings(emela):
    check = (emela / PATTERNS).read_text()
    require("collect_pat_refs(program, pat, &mut refs); refs.defs }" in compact(check)
            and "PatKind::Const(Res::Def(def)) => out.defs.push((*def, p.span))," in function(check, "collect_pat_refs"),
            "review resolved const spans")
    require("ConstInBinding { name: SmolStr }," in (emela / TYPE_ERRORS).read_text(),
            "review const diagnostic payload")
    code = only(r'^pub const REFUTABLE_BINDING: &str = "E(\d+)";', (emela / CODES).read_text(), "binding code")
    for name in ("ConstInBinding", "RefutableBinding"):
        arm = only(r"^ +TypeDiagnosticKind::" + name + r" \{[^\n]*\} => \{(.*?)^ {12}\}$",
                   (emela / DRIVER).read_text(), name)[1]
        require("Severity::Error, Some(code::REFUTABLE_BINDING)," in compact(arm), "review " + name)
    yield binding_sites((emela / TYPES).read_text())
    yield "def bindingCode : Nat := " + code[1]


def predicates(emela):
    tree, values = ((emela / path).read_text() for path in (MAP, SET))
    for name in ("any", "all"):
        match = parse(
            r"m match \{ Empty -> (True|False) Node\(key:, value:, left:, right:, \.\.\) -> "
            + name + r"\(left, f\) (\|\||&&) f\(key, value\) \2 " + name + r"\(right, f\) \}",
            function(tree, name), "ordered " + name)
        require(match[1] == {"||": "False", "&&": "True"}[match[2]], "non-neutral empty tree")
        require(function(values, name) == f"s.inner.{name}(|x, _| f(x))", "set delegation changed")
        yield f"def {name}Neutral : Bool := {match[1].lower()}"


def patterns(src, functions):
    limit = only(r"^pub const WITNESS_LIMIT: usize = (\d+);", src, "WITNESS_LIMIT")[1]
    cut = only(r"The examples are cut off at (\d+)\.", functions, "witness cap")[1]
    yield "def witnessLimit : Nat := " + limit
    yield "def exampleLimit : Nat := " + cut
    loop = parse(re.escape(compact("""
        let cx = Cx { table }; let tys = [ty.clone()]; let mut rows: Vec<Row<'_>> = Vec::new();
        let mut redundant = Vec::new();
        for (i, arm) in arms.iter().enumerate() {
            if cx.useful(&rows, &[&arm.pat], &tys, 1).is_empty() { redundant.push(i); }
            if GUARD { rows.push(vec![&arm.pat]); }
        }
        let mut missing = Vec::new();
        for mut ws in cx.useful(&rows, &[&WILD], &tys, WITNESS_LIMIT) {
            let witness = ws.pop().expect("a one-column witness");
            if !missing.contains(&witness) { missing.push(witness); }
        }
        MatchCheck { missing, redundant }
    """)).replace("GUARD", r"(!?)arm\.guarded"), function(src, "check_match"), "check_match")
    yield f"def includeArm (guarded : Bool) : Bool := {loop[1]}guarded"
    require("(TyShape::Enum(variants), Ctor::Variant(v)) if variants[*v].hidden => Witness::Wild,"
            in function(src, "wrap"), "review hidden constructors")
    yield """def visibleTag (hidden : Bool) (tag : Nat) : Option Nat :=
  if hidden then none else some tag"""
    yield """def addExample (seen : List (Option Nat)) (item : Option Nat) : List (Option Nat) :=
  if seen.contains item then seen else seen ++ [item]"""
    split = function(src, "split_ctors")
    offset = only(r"n = n\.max\(if \*rest \{ prefix\.len\(\) \} else \{ prefix\.len\(\) \+ (\d+) \}\);",
                  split, "list partition")[1]
    require("(0..n) .map(Ctor::ListFixed) .chain([Ctor::ListAtLeast(n)]) .collect()" in split,
            "review list constructors")
    yield ("def listThreshold (n : Nat) (rest : Bool) : Nat := "
           f"if rest then n else n + {offset}")
    covers = function(src, "covers")
    relation = {"<=": "≤", "<": "<", "==": "=", "!=": "≠", ">": ">", ">=": "≥"}
    lower = only(r"Ctor::ListAtLeast\(n\)\) => \{ prefix.len\(\) ([<>=!]+) \*n \}", covers, "list rest")[1]
    fixed = only(r"Ctor::ListFixed\(n\), \) => prefix.len\(\) ([<>=!]+) \*n,", covers, "list fixed")[1]
    require("(Pat::List { rest: false, .. }, Ctor::ListAtLeast(_)) => false," in covers, "list tail")
    yield ("def listCovers (k n : Nat) (rest tail : Bool) : Bool :=\n"
           f"  if rest then decide (k {relation[lower]} n) else !tail && decide (k {relation[fixed]} n)")
    opaque = parse(r"lits\.into_iter\(\) \.map\(Ctor::Lit\)( \.chain\(\[Ctor::Other\]\))? \.collect\(\) \} \}",
                   split[split.index("lits.into_iter()"):], "literal fallback")
    yield "def other : Bool := " + ("true" if opaque[1] else "false")
    require("(Pat::Wild, _) => true" in covers and "(Pat::Lit(a), Ctor::Lit(b)) => a == *b" in covers
            and "(Pat::Lit(_), Ctor::Other) => false" in covers, "review literal coverage")
    require("out.truncate(limit);" in src, "review witness output")


def features(emela, spec):
    registry = (emela / FEATURES).read_text()
    table = only(r"^pub const FEATURES: &\[Feature\] = &\[(.*?)^\];", registry, "FEATURES")[1]
    stages = []
    for line in re.findall(r"^    Feature \{(.*?)^    \},", table, re.M | re.S):
        name = only(r"name:\s*([a-z_:A-Z]+),", line, "feature name")[1]
        stage = only(r"stage:\s*Stage::(Experimental|Stable|Removed),", line, name)[1]
        fields = name.split("::")
        owner = {"emela_resolve": RESOLVE, "emela_syntax": SYNTAX}[fields[0]] if len(fields) == 2 else FEATURES
        key = only(r'^pub const ' + fields[-1] + r': &str = "([a-z-]+)";',
                   (emela / owner).read_text(), name)[1]
        stages.append((f'"{key}"', f"some .{stage.lower()}"))
    require(len(stages) == table.count("Feature {") > 0, "unsupported feature table")
    require("FEATURES.iter().filter(|f| f.stage == Stage::Experimental)" in registry, "feature filter")
    require("Stage::Experimental => return Ok(feature)" in function(registry, "lookup"), "experimental lookup")
    yield "inductive Stage where\n  | experimental | stable | removed\n  deriving DecidableEq, Repr"
    yield equations("stage", "String → Option Stage", stages + [("_", "none")])
    text = (spec / "spec/language/01-principles.md").read_text()
    table = only(r"^\| Name \| Since \| What it changes \|(.*?)^Each proposal", text, "experimental spec")[1]
    words = re.findall(r"^\| `([a-z-]+)` \|", table, re.M)
    require(len(words) == table.count("\n|") - 1 and words, "experimental feature names")
    yield strings("experimental", words)
    yield strings("switches", [key[1:-1] for key, s in stages if s == "some .experimental"])


LINTS = "crates/emela-driver/src/check/lints.rs"


def annotations(emela):
    """Read the ordered clauses of the W3003 lint after name and type resolution."""
    src = (emela / LINTS).read_text()
    require("if !analysis.is_bundled_or_dependency(module) { omitted_annotations(program, "
            "analysis, module, &mut lints); }" in compact(src), "review lint scope")
    body = function(src, "omitted_annotations")
    checks = only(
        r"if (!?)data.is_pub \|\| item.body.is_(none|some)\(\) \{ continue; \} "
        r"let params = &sig.scheme.params; let declared = item.sig.type_params.len\(\) as u32; "
        r"let mut omitted = Vec::new\(\); if item.sig.ret.is_(none|some)\(\) \{ "
        r'omitted.push\(format!\("-> \{\}", ty.ret.display_with\(cons, params\)\)\); '
        r"let fails = visible\(&ty.fails, declared\); if (!?)fails.is_empty\(\) \{ "
        r'omitted.push\(format!\("fails \{\}", fails.display_with\(cons, params\)\)\); \} \} '
        r"if item.sig.uses.is_(none|some)\(\) \{ let uses = visible\(&ty.uses, declared\); "
        r"if (!?)uses.is_empty\(\) \{ "
        r'omitted.push\(format!\("uses \{\}", uses.display_uses\(cons, params\)\)\); \} \} '
        r"if omitted.is_empty\(\) \{ continue; \} lints.push\( Diagnostic::warning\("
        r'.*?omitted.join\(" "\) \)\) .with_code\(code::([A-Z_]+)\) '
        r".with_span\(Span::new\(file, span.range\)\), \); \}$", body, "public signature lint")
    warn = only(r'pub const ' + checks[7] + r': &str = "W([0-9]{4})";',
                (emela / CODES).read_text(), "public signature warning")
    scope = "exported" if checks[1] else "!exported"
    body_present = "body" if checks[2] == "none" else "!body"
    ret = "!typed" if checks[3] == "none" else "typed"
    fails = "fails" if checks[4] else "!fails"
    missing = "!annotated" if checks[5] == "none" else "annotated"
    uses = "uses" if checks[6] else "!uses"
    return (f"def lintCode : Nat := {10000 + int(warn[1])}\n\n"
            "def omittedClauses (localModule exported body typed annotated fails uses : Bool) : List String :=\n"
            f"  if localModule && {scope} && {body_present} then\n"
            f'    (if {ret} then "return" :: (if {fails} then ["fails"] else []) else []) ++\n'
            f'    (if {missing} && {uses} then ["uses"] else [])\n'
            "  else []")


def generate(emela=EMELA, spec=SPEC):
    require("hidden: data.is_opaque && data.module != *self.module," in (emela / SHAPES).read_text(),
            "review opaque constructor visibility")
    blocks = ["import Emela.IR", "/- Generated by tools/checker.py. -/", "namespace Emela.Checker",
              *patterns((emela / MATCH).read_text(), (spec / "spec/language/06-functions.md").read_text()),
              *features(emela, spec), *predicates(emela), *bindings(emela), annotations(emela),
              twin_handler((emela / ITEMS).read_text(), (emela / TYPE_NS).read_text()),
              holds((emela / IR).read_text(), (emela / JS_RELEASE).read_text(), (emela / LIR_RELEASE).read_text()),
              release_roots((emela / IR).read_text(), (emela / UNMADE).read_text()),
              fusion_cache((emela / FUSION_SWEEP).read_text(), (emela / OPTIMIZER).read_text(),
                           (emela / FUSION_LIST).read_text()),
              "end Emela.Checker"]
    return "\n\n".join(blocks) + "\n"
