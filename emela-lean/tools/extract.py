"""Fail-closed readers for small, explicitly supported fragments of the pinned sources.

These readers translate data and branch choices. They are part of the trusted
boundary, not a parser or proof of Rust or Emela in general.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EMELA = ROOT / ".sources/emela"
SPEC = ROOT / ".sources/spec"
FOLD = "crates/emela-core/src/opt/reduce/fold.rs"
INFIX = "crates/emela-syntax/src/parser/grammar/expressions.rs"
NAMES = "crates/emela-syntax/src/lexer/name.rs"
TYPES = "crates/emela-types/src/body.rs"
LIR = "crates/emela-lir/src/from_core/value.rs"
PROCESS = "crates/emela-core/lib/std/process.emel"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def only(pattern, text, what):
    matches = list(re.finditer(pattern, text, re.S | re.M))
    require(len(matches) == 1, f"{what}: expected one match, got {len(matches)}")
    return matches[0]


def parse(pattern, text, what):
    m = re.fullmatch(pattern, text, re.S)
    require(m, f"{what}: unsupported source near {text[:120]!r}")
    return m


def compact(text):
    return " ".join(text.split())


def function(text, name):
    # The supported top-level functions have their own unindented closing brace.
    m = only(r"^(?:pub )?fn " + re.escape(name) + r"(?=[(<\[])[^{]*\{(.*?)^\}",
             text, name)
    return compact(re.sub(r"//[^\n]*", "", m[1]))


def equations(name, typ, rows):
    return f"def {name} : {typ}\n" + "\n".join(f"  | {lhs} => {rhs}" for lhs, rhs in rows)


def strings(name, words):
    require(len(words) == len(set(words)), f"{name}: duplicate word")
    return f"def {name} : List String :=\n  " + json.dumps(words, ensure_ascii=False)


def fold_recipes(text, name, tag):
    body = function(text, name)
    if tag == "Unsigned":
        mask = "let mask = u64::MAX >> (64 - bits); "
        require(body.startswith(mask), f"{name}: changed mask")
        body = body[len(mask):]
    tail = ("BinOp::Eq | BinOp::Ne | BinOp::Lt | BinOp::Le | BinOp::Gt | BinOp::Ge => { "
            "match compare(op, a, b) { Some(value) => Value::Folded(Lit::Bool(value)), "
            "None => Value::Keep, } } BinOp::And | BinOp::Or => Value::Keep, }")
    require(body.startswith("match op { ") and body.endswith(tail), f"{name}: match shape")
    arms = body[len("match op { "):-len(tail)].strip()
    guards, methods = set(), {}
    for arm in arms.rstrip(",").split(", "):
        m = parse(r"BinOp::(Add|Sub|Mul|Div|Rem)( if b == 0)? => (.*)", arm, name)
        op, guarded, value = m.groups()
        require(op not in methods, f"{name}: duplicate or shadowed arm")
        if guarded:
            require(value == "Value::Deopt" and op not in guards, f"{name}: guard")
            guards.add(op)
            continue
        if tag == "Unsigned":
            expr = parse(r"Value::Folded\(make\((.*)\)\)", value, name)[1]
            if expr in ("a / b", "a % b"):
                method = "div" if expr == "a / b" else "rem"
            else:
                method = parse(r"a\.wrapping_(add|sub|mul)\(b\) & mask", expr, name)[1]
        else:
            method = parse(r"Value::Folded\(Lit::" + tag +
                           r"\(a\.wrapping_(add|sub|mul|div|rem)\(b\)\)\)", value, name)[1]
        methods[op] = method
    require(len(methods) == 5, f"{name}: missing arm")
    return equations("fold" + tag, "Arith → Recipe", [
        ("." + op.lower(), f"⟨.{method}, {str(op in guards).lower()}⟩")
        for op, method in methods.items()])


def comparisons(text):
    body = function(text, "compare")
    tail = ("BinOp::Add | BinOp::Sub | BinOp::Mul | BinOp::Div | BinOp::Rem | "
            "BinOp::And | BinOp::Or => { return None; } })")
    require(body.startswith("Some(match op { ") and body.endswith(tail), "compare: shape")
    ops = {"==": "=", "!=": "≠", "<": "<", "<=": "≤", ">": ">", ">=": "≥"}
    rows = []
    for arm in body[len("Some(match op { "):-len(tail)].strip().rstrip(",").split(", "):
        op, rel = parse(r"BinOp::(Eq|Ne|Lt|Le|Gt|Ge) => a ([!<>=]+) b", arm, "compare").groups()
        rows.append(("." + op.lower(), "decide (a " + ops[rel] + " b)"))
    return equations("compareInt (a b : Int)", "Cmp → Bool", rows)


def ranges(text):
    body = function(text, "int_literal_fits")
    arms = parse(r"let range = match ty \{ (.*?)_ => return true, \}; "
                 r"int_literal_value\(literal\).is_some_and\(\|n\| range.contains\(&n\)\)",
                 body, "int_literal_fits")[1]
    rows = []
    for arm in arms.strip().rstrip(",").split(", "):
        ty, lower, kind, width = parse(
            r"Ty::Prim\(Prim::(Int|Int64|UInt|UInt8|UInt64)\) => (0|i(?:32|64)::MIN as i128)"
            r"\.\.=([iu])(8|32|64)::MAX as i128", arm, "integer range").groups()
        lo = 0 if lower == "0" else -(1 << (int(lower[1:3])-1))
        hi = (1 << (int(width) - (kind == "i"))) - 1
        rows.append(("." + ty.lower(), f"({lo}, {hi})"))
    return equations("limits", "Width → Int × Int", rows)


def process(text):
    body = function(text, "exit_code")
    lo, hi = parse(r'if code < ([0-9]+) \|\| code > ([0-9]+) \{ panic\("[^"]*"\) \} '
                   r'else \{ ExitCode\(code\) \}', body, "exit_code").groups()
    require(function(text, "exit_code_to_int") == "ExitCode(n) = code n", "unbox")
    skip = parse(r'n = exit_code_to_int\(code\) if n == ([0-9]+) \{ \(\) \} '
                 r'else \{ set_exit_code\(n\) \}', function(text, "exit_with"), "exit_with")[1]
    return (f"def exitCode (n : Int) : Option Int :=\n"
            f"  if n < {lo} ∨ n > {hi} then none else some n\n\n"
            f"def exitWith (n : Int) : Option Int := if n = {skip} then none else some n")


def generate(emela=EMELA, spec=SPEC):
    from emitters import selectors

    def read(path):
        return (emela / path).read_text(encoding="utf-8")
    fold = read(FOLD)
    blocks = ["import Emela.IR", "/- Generated by tools/extract.py. Do not edit by hand. -/",
              "namespace Emela.Extracted",
              fold_recipes(fold, "fold_int", "Int"), fold_recipes(fold, "fold_int64", "Int64"),
              fold_recipes(fold, "fold_unsigned", "Unsigned"), comparisons(fold),
              ranges(read(TYPES)), process(read(PROCESS))]
    blocks.extend(frontend(read, spec))
    blocks.extend(arrays(read, spec))
    blocks.extend(library(read))
    blocks.append(sort_selector(read("crates/emela-core/lib/core/list.emel")))
    blocks.extend(targets(read))
    blocks.extend(selectors(read))
    blocks.extend(supplies(read, spec))
    blocks.append(tail_call(read("crates/emela-core/src/tail.rs")))
    blocks.append("end Emela.Extracted")
    return "\n\n".join(blocks) + "\n"


# Token spelling is the bridge between SyntaxKind and the operator table.
OPS = {"PIPE_GT": "|>", "PIPE2": "||", "AMP2": "&&", "EQ2": "==", "NEQ": "!=",
       "LT": "<", "LTEQ": "<=", "GT": ">", "GTEQ": ">=", "PLUS": "+",
       "MINUS": "-", "STAR": "*", "SLASH": "/", "PERCENT": "%"}


def precedence(text, spec):
    body = function(text, "infix_power")
    arms = parse(r"Some\(match kind \{ (.*?)_ => return None, \}\)", body, "infix")[1]
    rows, names = [], []
    for arm in arms.strip().rstrip(",").split(", "):
        ks, power = parse(r"([A-Z2_ |]+) => ([0-9]+)", arm, "infix arm").groups()
        for kind in ks.split(" | "):
            require(kind in OPS, "unrecognized operator: " + kind)
            names.append(kind)
            rows.append(("." + kind, power))
    require(sorted(names) == sorted(OPS), "infix_power: operators changed")
    table = {}
    for rank, cells, assoc in re.findall(r"^\| ([3-8]) \| [^|]+ \| (.*?) \| ([^|]+) \|$", spec, re.M):
        for token in re.findall(r"`([^`]+)`", cells):
            token = token.replace("\\|", "|")
            require(token not in table, "duplicate infix spelling")
            table[token] = (rank, "Non-associative" in assoc)
    require(sorted(table) == sorted(OPS.values()), "fn.operator: infix rows")
    rules = [("." + k, str(table[s][0])) for k, s in OPS.items()]
    nonassoc = [("." + k, str(table[s][1]).lower()) for k, s in OPS.items()]
    expr = function(text, "expr_bp")
    limit = only(r"if power < min \{ break; \} let is_comparison = power == (\d+); "
                 r"if is_comparison && after_comparison", expr, "comparison guard")[1]
    inc = only(r"expr_bp\(p, power \+ (\d+)\); lhs = m.complete\(p, BIN_EXPR\); "
               r"after_comparison = is_comparison;", expr, "Pratt recursion")[1]
    return ["inductive Op where\n  | " + " | ".join(OPS) + "\n  deriving DecidableEq, Repr",
            "def infixOps : List Op := [" + ", ".join("." + k for k in OPS) + "]",
            equations("spelling", "Op → String", [("." + k, json.dumps(v)) for k, v in OPS.items()]),
            equations("power", "Op → Nat", rows), equations("rank", "Op → Nat", rules),
            equations("nonassoc", "Op → Bool", nonassoc),
            f"def comparisonPower : Nat := {limit}\ndef rhsIncrement : Nat := {inc}"]


def keywords(read, spec):
    body = function(read(NAMES), "keyword")
    arms = parse(r"use SyntaxKind::\*; let kind = match word \{ (.*?)_ => return None, \}; "
                 r"Some\(kind\)", body, "keyword")[1]
    ordinary, guarded, future = [], [], []
    for arm in arms.strip().rstrip(",").split(", "):
        ks, feature, token = parse(r'("[A-Za-z]+"(?: \| "[A-Za-z]+")*)( if features.ensure)?'
                                   r' => ([A-Z_]+_KW)', arm, "keyword arm").groups()
        for word in re.findall('"([A-Za-z]+)"', ks):
            if token == "RESERVED_KW":
                require(not feature, "unsupported future guard")
                future.append(word)
            else:
                expected = "SELF_TYPE_KW" if word == "Self" else word.upper() + "_KW"
                require(token == expected, "keyword token changed: " + word)
                (guarded if feature else ordinary).append(word)
    warnings = only(r'const RESERVED_FROM_0_30: &\[&str\] = &\[(.*?)\];',
                    read("crates/emela-syntax/src/validation.rs"), "W1001")[1]
    words = lambda t: re.findall(r"`([a-zA-Z]+)`", t)
    reserved = only(r"\[kw.reserved\]`\n(.*?)\n\n`as` is reserved", spec, "kw.reserved")[1]
    ext = only(r"Experimental \(`ensure`\). (.*?) are also reserved words", spec, "ensure")[1]
    later = only(r"\[kw.future\]`\n\n.*?\n\n(`var`.*?)\n\nUntil 0.30, (.*?) can be used",
                 spec, "kw.future")
    contextual = only(r"\[kw.contextual\]`\n(.*?)^## 3.3", spec, "kw.contextual")[1]
    columns = [s.split("|")[1] for s in contextual.splitlines() if s.startswith("| ")]
    return [strings(name, sorted(values)) for name, values in [
        ("rustReserved", ordinary), ("rustEnsure", guarded), ("rustFuture", future),
        ("rustWarning", re.findall('"([a-z]+)"', warnings)),
        ("specReserved", words(reserved)), ("specEnsure", words(ext)),
        ("specFuture", words(later[1])), ("specWarning", words(later[2])),
        ("specContext", words(" ".join(columns)))]]


def branches(text):
    region = only(r"if let BinOp::And \| BinOp::Or = op \{(.*?)\n        \}", text, "LIR")[1]
    m = parse(r"let a = self.expr\(lhs\)\?; "
              r"let cond = a.op.unwrap_or\(Operand::Const\(Const::Bool\(false\)\)\); "
              r"let short = Operand::Const\(Const::Bool\(op == BinOp::(And|Or)\)\); "
              r"let \(right, _\) = self.branch\(rhs\); self.open\(\); "
              r"self.term\(Term::Yield\(Some\(short\)\)\); let shorted = self.close\(\); "
              r"let \(then, else_\) = if op == BinOp::(And|Or) \{ \((right|shorted), (right|shorted)\) "
              r"\} else \{ \((right|shorted), (right|shorted)\) \}; "
              r"let dst = self.var\(TMP, TypeId::BOOL\); self.push\(Stmt::If \{ dst: Some\(dst\), "
              r"cond, then, else_, \}\); return self.val\(Some\(Operand::Var\(dst\)\), TypeId::BOOL\);",
              compact(region), "LIR logical branch")
    arm = {"right": ".rhs", "shorted": ".shorted"}
    logic = {"And": ".both", "Or": ".either"}
    return (f"def shortValue (op : Logic) : Bool := decide (op = {logic[m[1]]})\n\n"
            f"def branches (op : Logic) : Branch × Branch :=\n"
            f"  if op = {logic[m[2]]} then ({arm[m[3]]}, {arm[m[4]]}) else ({arm[m[5]]}, {arm[m[6]]})")


def frontend(read, spec):
    return (keywords(read, (spec / "spec/language/03-keywords.md").read_text()) +
            precedence(read(INFIX), (spec / "spec/language/06-functions.md").read_text()) +
            [branches(read(LIR))])


def sort_selector(src):
    rules = {
        "sort": "sort_by(xs, Ord.compare)",
        "sort_by": "merge_all(xs.map(|x| [x]), f)",
        "merge_all": "runs match { [] -> [] [run] -> run _ -> merge_all(merge_pairs_onto(runs, f, []), f) }",
        "merge_pairs_onto": ("runs match { [a, b, ..rest] -> merge_pairs_onto(rest, f, "
                             "[merge_onto(a, b, f, []), ..acc]) [a] -> reverse([a, ..acc]) _ -> reverse(acc) }"),
    }
    for name, body in rules.items():
        require(function(src, name) == body, "review list " + name)
    head = ("(xs, ys) match { ([], _) -> reverse_onto(acc, ys) (_, []) -> reverse_onto(acc, xs) "
            "([x, ..xs_rest], [y, ..ys_rest]) -> f(x, y) match { ")
    body = function(src, "merge_onto")
    require(body.startswith(head) and body.endswith(" } }"), "review merge_onto")
    left = "merge_onto(xs_rest, ys, f, [x, ..acc])"
    right = "merge_onto(xs, ys_rest, f, [y, ..acc])"
    values = {}
    for arm in body[len(head):-4].split("]) "):
        tag, expr = arm.removesuffix("])").split(" -> ")
        expr += "])"
        require(tag in {"Less", "Equal", "Greater", "_"} and tag not in values and "_" not in values,
                "unsupported merge order")
        require(expr in (left, right), "unexpected merge case")
        values[tag] = "true" if expr == left else "false"
    rows = []
    for tag, lean in (("Less", ".lt"), ("Equal", ".eq"), ("Greater", ".gt")):
        selected = values.get(tag, values.get("_"))
        require(selected, "non-exhaustive comparison")
        rows.append((lean, selected))
    return equations("takeLeft", "Ordering → Bool", rows)


def supplies(read, spec):
    layer = read("crates/emela-types/src/decl/layer.rs")
    selector = only(r"^pub\(crate\) fn handler_has_parens\([^{]+\{([^{}]*)^\}", layer,
                    "handler_has_parens")[1]
    expr = parse(r"matches!\(program.item\(def\), Some\(Item::Handler\(h\)\) if (.+)\)",
                 compact(selector), "handler_has_parens")[1]
    columns = {"h.is_intrinsic": "isBuilt", "h.init.is_some()": "hasInit",
               "!h.fields.is_empty()": "hasFields", "h.release.is_some()": "hasRelease"}
    choices = expr.split(" || ")
    require(choices and all(k in columns for k in choices), "handler fields")
    selector = " || ".join(columns[k] for k in choices)
    check = compact(read("crates/emela-types/src/body/with.rs"))
    require(('Some(Target::Layer(def)) => { self.item_without_parens(span, '
             '&program.defs[def].name, "layer"); }') in check, "layer without ()")
    require("pub layer Process {" in read(PROCESS), "Process layer changed")
    message = only(r"TypeDiagnosticKind::ItemWithoutParens \{ name, kind \} => \{"
                   r"[^;]*;\s*\(\s*Severity::(\w+),\s*Some\(code::ITEM_WITHOUT_PARENS\),",
                   read("crates/emela-driver/src/diagnostic/types.rs"), "parens severity")
    severity = {"Error": "true", "Warning": "false"}[message[1]]
    code = only(r'^pub const ITEM_WITHOUT_PARENS: &str = "([WE][0-9]+)";$',
                read("crates/emela-driver/src/diagnostic/code.rs"), "diagnostic id")[1]
    version = only(r'^\[workspace\.package\]\s+edition = "[0-9]+"\s+version = "0\.([0-9]+)\.[0-9]+"',
                   read("Cargo.toml"), "compiler minor")[1]
    diagnostics = (spec / "spec/diagnostics.md").read_text()
    w = only(r"^\| (W[0-9]+) \| \| Until 0\.([0-9]+), what (E[0-9]+) reports from 0\.\2 "
             r"\(8\.3\)\. The item is opened as with `\(\)`\.", diagnostics, "supply transition")
    return [f"def needsParens (isBuilt hasInit hasFields hasRelease : Bool) := {selector}",
            f"def driverParens : Bool × String := ({severity}, \"{code}\")",
            f"def packageMinor : Nat := {version}",
            f"def specParens (minor : Nat) : Bool × String :=\n"
            f"  if minor < {w[2]} then (false, \"{w[1]}\") else (true, \"{w[3]}\")"]


def tail_call(src):
    require(function(src, "is_self_call") == (
            "matches!(e, Expr::Call { callee: Callee::Direct { f: g, .. }, args, .. } "
            "if *g == f && args.len() == arity)"), "self call recognition")
    detector = function(src, "has_tail_self_call")
    positions = parse(r"if is_self_call\(e, f, arity\) \{ return true; \} match e \{ "
          r"Expr::Let \{ body, \.\. \} => has_tail_self_call\(body, f, arity\), "
          r"Expr::If \{ then, else_, \.\. \} => \{ has_tail_self_call\(then, f, arity\) \|\| "
          r"has_tail_self_call\(else_, f, arity\) \} "
          r"Expr::Match \{ arms, \.\. \} \| Expr::Escape \{ arms, \.\. \} => \{ "
          r"arms\.iter\(\)\.(any|all)\(\|a\| has_tail_self_call\(&a\.body, f, arity\)\) \} "
          r"Expr::Binary \{ op: BinOp::And \| BinOp::Or, rhs, \.\. \} => has_tail_self_call\(rhs, f, arity\), "
          r"_ => false, \}", detector, "tail positions")
    body = function(src, "rewrite_tail")
    require("*e = Expr::Recur(args);" in body and "&& has_tail_self_call(rhs, f, arity)" in body,
            "review loopification")
    require(body.endswith("Expr::Match { arms, .. } | Expr::Escape { arms, .. } => { "
                          "for arm in arms { rewrite_tail(&mut arm.body, f, arity); } } _ => {} }"),
            "review tail rewriting in escape arms")
    choice = only(r"let \(then, else_\) = if op == BinOp::(And|Or) \{ "
                  r"\(rhs, Box::new\(Expr::Lit\(Lit::Bool\((true|false)\)\)\)\) \} else \{ "
                  r"\(Box::new\(Expr::Lit\(Lit::Bool\((true|false)\)\)\), rhs\) \};",
                  body, "loop short circuit")
    op = {"And": ".both", "Or": ".either"}[choice[1]]
    return ("def tailInArms {α : Type} (check : α → Bool) (arms : List α) : Bool :=\n"
            f"  arms.{positions[1]} check\n\n"
            "def rewriteArms {α β : Type} (rewrite : α → β) (arms : List α) := arms.map rewrite\n\n"
            "def tailArms {τ : Type} (op : Logic) (rhs : τ) (literal : Bool → τ) : τ × τ :=\n"
            f"  if op = {op} then (rhs, literal {choice[2]}) else (literal {choice[3]}, rhs)")


def arrays(read, spec):
    """Read the scalar bounds predicates, and the midpoint in the search loop."""
    native = read("crates/emela-codegen-c/src/emela_runtime.c")
    js = read("crates/emela-codegen-js/src/runtime.mjs")
    wasm = read("crates/emela-codegen-wasm/src/emit/runtime/array.rs")
    array = read("crates/emela-core/lib/std/array.emel")
    loop = function(array, "bisect")
    divisor = parse(r"if low < high \{ mid = \(low \+ high\) / ([1-9][0-9]*) get\(a, mid\) match \{ "
                    r"Some\(x\) where x < value -> bisect\(a, value, mid \+ 1, high\) "
                    r"_ -> bisect\(a, value, low, mid\) \} \} else \{ low \}", loop, "bisect")[1]
    require(function(array, "lower_bound") == "bisect(a, value, 0, size(a))", "lower_bound")
    require(function(array, "binary_search") == ("i = lower_bound(a, value) get(a, i) match { "
            "Some(x) where x == value -> Some(i) _ -> None }"), "binary_search")
    api = (spec / "spec/library/api.md").read_text()
    formula = only(r"^-\s+`lower_bound` bisects [^\n]*?let `mid = \(low \+ high\) / ([1-9][0-9]*)`",
                   api, "array bisection formula")[1]
    result = [f"def midpoint (lo hi : Int) : Int := ((lo + hi).bmod (2 ^ 32)).tdiv {divisor}",
              f"def specifiedMid (lo hi : Int) : Int := ((lo + hi).bmod (2 ^ 32)).tdiv {formula}"]
    rel = {">=": "≥", "<=": "≤", ">": ">", "<": "<"}
    for name in ("Get", "Set"):
        sym = name.lower()
        c = only(r"^em_ref em_array_" + sym + r"\([^{}]*?\) \{(.*?)^\}", native, sym)[1]
        bounds = only(r"if \(index ([<>]=?) 0 \|\| index ([<>]=?) (EM_ARRAY_LEN\(a\)|n)\)", c, sym)
        if bounds[3] == "n":
            require("int64_t n = EM_ARRAY_LEN(a);" in c, f"{sym}: unknown length")
        result.append(f"def c{name}Reject (i n : Int) : Prop := i {rel[bounds[1]]} 0 ∨ i {rel[bounds[2]]} n")
        j = only(r"^export function \$array" + name + r"\([^\n]*\) \{(.*?)^\}", js, name)[1]
        prefix = r"return " if name == "Get" else r"if \(!\("
        m = only(prefix + r"i ([<>]=?) 0 && i ([<>]=?) a.length", j, name)
        result.append(f"def js{name}Valid (i n : Int) : Prop := i {rel[m[1]]} 0 ∧ i {rel[m[2]]} n")
        w = function(wasm, "array_" + sym)
        load = r"len\(ins, 0\);" if name == "Get" else r"ins.local_get\(N\);"
        if name == "Set":
            require("len(ins, 0); ins.local_set(N);" in w, "wasm array_set length")
        instruction = only(r"ins.local_get\(1\); " + load +
                           r" ins.i32_(ge|gt|lt|le)_u\(\); ins.if_\(BlockType::Empty\);", w, sym)[1]
        relation = {"ge": "≥", "gt": ">", "lt": "<", "le": "≤"}[instruction]
        result.append(f"def wasm{name}Reject (i : BitVec 32) (n : Nat) : Prop := i.toNat {relation} n")
    return result


# This fragment has just a scrutinee and exhaustive constructor arms. The
# symbols below are a closed vocabulary, never arbitrary source pasted into Lean.
MATCHES = [
    ("option", "map", "opt", "optMap (f : α → β)", "Option α → Option β"),
    ("option", "and_then", "opt", "optBind (f : α → Option β)", "Option α → Option β"),
    ("option", "or", "opt", "optOr (fallback : α)", "Option α → α"),
    ("option", "is_some", "opt", "isSome", "Option α → Bool"),
    ("option", "is_none", "opt", "isNone", "Option α → Bool"),
    ("option", "or_fail", "opt", "orFail (err : ε)", "Option α → Except ε α"),
    ("result", "ok", "r", "okValue", "Except ε α → Option α"),
    ("result", "err", "r", "errValue", "Except ε α → Option ε"),
    ("result", "or", "r", "resultOr (fallback : α)", "Except ε α → α"),
    ("result", "is_ok", "r", "isOk", "Except ε α → Bool"),
    ("result", "is_err", "r", "isErr", "Except ε α → Bool"),
    ("bool", "to_string", "b", "boolText", "Bool → String"),
    ("bool", "parse", "s", "parseBool", "String → Except String Bool"),
]
PATTERNS = {
    "Some(x)": ".some x", "Some(_)": ".some _", "None": ".none",
    "Ok(v)": ".ok v", "Ok(_)": ".ok _", "Err(e)": ".error e", "Err(_)": ".error _",
    "True": "true", "False": "false", '"True"': '"True"', '"False"': '"False"', "_": "s",
}
VALUES = {
    "Some(f(x))": "some (f x)", "f(x)": "f x", "None": "none", "x": "x",
    "default": "fallback", "True": "true", "False": "false", "Some(v)": "some v",
    "Some(e)": "some e", "v": "v", '"True"': '"True"', '"False"': '"False"',
}


def library(read):
    blocks = ["variable {α β ε : Type}"]
    for module, name, arg, decl, typ in MATCHES:
        src = read(f"crates/emela-core/lib/core/{module}.emel")
        body = function(src, name)
        arms = parse(arg + r" match \{ (.*) \}", body, name)[1]
        rows = []
        while arms:
            m = re.match(r"([^ ]+) -> (fail ParseError\(input: s\)|fail err|[^ ]+)(?: |$)", arms)
            require(m, f"{module}.{name}: unexpected branch {arms}")
            pattern, rhs = m.groups()
            if rhs.startswith("fail "):
                value = {"fail err": ".error err", "fail ParseError(input: s)": ".error s"}[rhs]
            else:
                value = VALUES[rhs]
                if "→ Except" in typ:
                    value = ".ok (" + value + ")"
            rows.append((PATTERNS[pattern], value))
            arms = arms[m.end():]
        blocks.append(equations(decl, typ, rows))
    return blocks


def targets(read):
    driver = read("crates/emela-driver/src/target.rs")
    cli = read("crates/emela-cli/src/main.rs")
    default = only(r"#\[default\]\s*(Js|Native|Wasm),", driver, "default target")[1]
    blocks = ["inductive Backend where\n  | js | native | wasm\n  deriving DecidableEq, Repr",
              "def defaultTarget : Backend := ." + default.lower()]
    for method, pattern, result in [
        ("name", r'Target::([A-Za-z]+) => "([a-z]+)",', "targetText"),
        ("language", r'Target::([A-Za-z]+) => "([a-z]+)",', "hostText"),
        ("select", r'TargetArg::([A-Za-z]+) => Target::([A-Za-z]+),', "flagTarget")
    ]:
        code = cli if method == "select" else driver
        arms = only(r"^    (?:pub )?fn " + method + r"\(self\)[^\n]*\{\s*match self \{(.*?)\n        \}\n    \}",
                    code, method)[1]
        data = []
        for line in arms.strip().splitlines():
            k, v = parse(pattern, line.strip(), method).groups()
            require(k in {"Js", "Native", "Wasm"}, k)
            data.append(("." + k.lower(), "." + v.lower() if method == "select" else json.dumps(v)))
        blocks.append(equations(result, "Backend → " + ("Backend" if method == "select" else "String"), data))
    arms = only(r"^    pub fn parse\(name: &str\) -> Option<Target> \{\s*match name \{(.*?)\n        \}\n    \}",
                driver, "parse target")[1].strip().splitlines()
    require(arms.pop().strip() == "_ => None,", "target parse fallback")
    rows = []
    for line in arms:
        word, tag = parse(r'"([a-z]+)" => Some\(Target::(Js|Native|Wasm)\),', line.strip(), "target parse").groups()
        rows.append((json.dumps(word), "some ." + tag.lower()))
    blocks.append(equations("parseTarget", "String → Option Backend", rows + [("_", "none")]))
    return blocks


if __name__ == "__main__":
    print(generate(), end="")
