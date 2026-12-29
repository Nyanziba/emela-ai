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


def generate(emela=EMELA, spec=SPEC):
    require("hidden: data.is_opaque && data.module != *self.module," in (emela / SHAPES).read_text(),
            "review opaque constructor visibility")
    blocks = ["import Emela.IR", "/- Generated by tools/checker.py. -/", "namespace Emela.Checker",
              *patterns((emela / MATCH).read_text(), (spec / "spec/language/06-functions.md").read_text()),
              *features(emela, spec), *predicates(emela), *bindings(emela), "end Emela.Checker"]
    return "\n\n".join(blocks) + "\n"
