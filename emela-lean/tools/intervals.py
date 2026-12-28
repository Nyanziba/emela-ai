"""Small checked translations of array fusion guards and the interval transfer functions."""
import re

from extract import EMELA, compact, equations, function, only, parse, require

OPT = "crates/emela-core/src/opt/"
RANGES = OPT + "analysis/ranges.rs"
BOUNDS = OPT + "reduce/bounds.rs"
FUSION = OPT + "fusion/option.rs"
OPS = {"Ge": "≥", "Le": "≤", "Lt": "<", "Gt": ">", "Eq": "=", "Ne": "≠"}
REL = {"<=": "≤", ">=": "≥", "<": "<", ">": ">", "==": "=", "!=": "≠"}


def translate_guard(src):
    body = function(src, "fuse_get_match")
    template = compact("""
        let mut args = args.into_iter();
        let a = args.next().expect("two arguments");
        let i = args.next().expect("two arguments");
        let some_body = std::mem::replace(&mut arms[some_index].body, Expr::Lit(Lit::Unit));
        let none_body = std::mem::replace(&mut arms[none_index].body, Expr::Lit(Lit::Unit));
        if get == Builtin::BytesGet {
            *e = byte_or_none(binding, a, i, some_body, none_body);
            return true;
        }
        let array_ty = m.intern(Type::Array(elem));
        let a_local = m.local("a", array_ty);
        let i_local = m.local("i", TypeId::INT);
        let x_local = binding.unwrap_or_else(|| m.local("x", elem));
        let in_range = Expr::Binary {
            op: BinOp::LOGIC, ty: OpTy::Bool,
            lhs: Box::new(Expr::Binary {
                op: BinOp::LOWER, ty: OpTy::Int,
                lhs: Box::new(Expr::Var(i_local)),
                rhs: Box::new(Expr::Lit(Lit::Int(BOUND))),
            }),
            rhs: Box::new(Expr::Binary {
                op: BinOp::UPPER, ty: OpTy::Int,
                lhs: Box::new(Expr::Var(i_local)),
                rhs: Box::new(Expr::Builtin {
                    op: Builtin::ArraySize, ty_args: vec![elem], args: vec![Expr::Var(a_local)],
                }),
            }),
        };
        let load = Expr::Builtin {
            op: Builtin::ArrayLoadUnchecked, ty_args: vec![elem],
            args: vec![Expr::Var(a_local), Expr::Var(i_local)],
        };
        let then = Expr::Let {
            var: x_local, value: Box::new(load), body: Box::new(some_body),
        };
        let if_ = Expr::If {
            cond: Box::new(in_range), then: Box::new(then), else_: Box::new(none_body),
        };
        *e = Expr::Let {
            var: a_local, value: Box::new(a),
            body: Box::new(Expr::Let {
                var: i_local, value: Box::new(i), body: Box::new(if_),
            }),
        };
        true
    """)
    pattern = re.escape(template).replace("LOGIC", "(And|Or)").replace("BOUND", "([0-9]+)")
    pattern = pattern.replace("LOWER", "([A-Za-z]+)").replace("UPPER", "([A-Za-z]+)")
    op, lower, n, upper = only(pattern + "$", body, "fuse_get_match replacement").groups()
    logic = {"And": "&&", "Or": "||"}[op]
    return f"def fusedGuard (i n : Int) : Bool := decide (i {OPS[lower]} {n}) {logic} decide (i {OPS[upper]} n)"


def eliminate(src):
    test = function(src, "in_bounds")
    lo, n, hi, fallback = parse(
        r"match interval \{ Interval::Range \{ lo, hi \} => lo ([<>=!]+) (\d+) && hi ([<>=!]+) "
        r"len as i128, Interval::Bottom \| Interval::Top => (false|true), \}", test, "in_bounds").groups()
    return equations("inBounds (n : Nat)", "Interval → Bool",
                     [(".range lo hi", f"decide (lo {REL[lo]} {n} ∧ hi {REL[hi]} (n : Int))"),
                      (".bottom | .top", fallback)])


def cmp_table(src, name, output):
    body = function(src, name)
    rows = re.findall(r"BinOp::([A-Za-z]+) => BinOp::([A-Za-z]+),", body)
    if name == "swap":
        require("BinOp::Eq | BinOp::Ne | BinOp::Add" in body and body.endswith("=> op, }"),
                "review swap")
        rows += [("Eq", "Eq"), ("Ne", "Ne")]
    require(sorted(k for k, v in rows) == sorted(OPS) and all(v in OPS for k, v in rows),
            "review comparison mappings in " + name)
    return equations(output, "Cmp → Cmp", [("." + k.lower(), "." + v.lower()) for k, v in rows])


def lattice(src):
    part = only(r"^impl Interval \{(.*?)^\}", src, "Interval implementation")[1]

    def method(name):
        return compact(only(r"^    pub fn " + name + r"\([^{]*\{(.*?)^    \}", part, name)[1])

    condition = parse(r"if lo ([<>=!]+) hi \{ Interval::Range \{ lo, hi \} \} else \{ Interval::Bottom \}",
                      method("range"), "range")[1]
    yield ("inductive Interval where\n  | bottom | range (lo hi : Int) | top\n"
           "  deriving Repr, DecidableEq")
    yield f"def interval (lo hi : Int) : Interval := if lo {REL[condition]} hi then .range lo hi else .bottom"
    for name in ("join", "meet"):
        fixed, identity, lo, hi = parse(
            r"match \(self, other\) \{ \(Interval::(Top|Bottom), _\) \| \(_, Interval::\1\) => Interval::\1, "
            r"\(Interval::(Top|Bottom), x\) \| \(x, Interval::\2\) => x, "
            r"\(Interval::Range \{ lo: a, hi: b \}, Interval::Range \{ lo: c, hi: d \}\) => "
            r"\{ Interval::range\(a\.(min|max)\(c\), b\.(min|max)\(d\)\) \} \}", method(name), name).groups()
        require(fixed != identity, "non-exhaustive " + name)
        f, e = fixed.lower(), identity.lower()
        yield equations(name, "Interval → Interval → Interval",
                        [(f".{f}, _ | _, .{f}", "." + f), (f".{e}, x | x, .{e}", "x"),
                         (".range a b, .range c d", f"interval ({lo} a c) ({hi} b d)")])


def transfer(src):
    body = function(src, "arithmetic")
    pre = compact("""
        if l.is_bottom() || r.is_bottom() { return Interval::Bottom; }
        let (Some(ll), Some(lh), Some(rl), Some(rh)) = (l.lo(), l.hi(), r.lo(), r.hi()) else {
            return Interval::Top;
        };
        let (min, max) = width.bounds();
        let (lo, hi) = match op {
    """)
    require(body.startswith(pre), "unsupported range inputs")
    code, last = body[len(pre):].split("BinOp::Eq | BinOp::Ne | BinOp::Lt | BinOp::Le | BinOp::Gt | "
                                      "BinOp::Ge | BinOp::And | BinOp::Or => unreachable!", 1)
    condition = parse(r'\("handled by `binary`"\), \}; if lo ([<>=!]+) min \|\| hi ([<>=!]+) max '
                      r'\{ return Interval::Top; \} Interval::range\(lo, hi\)', last, "range overflow guard")
    yield ("def restrict (w : Width) (p : Int × Int) : Interval :=\n"
           f"  if p.1 {REL[condition[1]]} (limits w).1 ∨ p.2 {REL[condition[2]]} (limits w).2 then .top\n"
           "  else interval p.1 p.2")
    variables = {"ll": "a", "lh": "b", "rl": "c", "rh": "d"}
    branches = re.split(r"BinOp::([A-Za-z]+) => ", code.strip())
    require(branches[0] == "" and branches[1::2] == ["Add", "Sub", "Mul", "Div", "Rem"],
            "unrecognized arithmetic branches")
    rows = []
    for op, source in zip(branches[1::2], branches[2::2]):
        arm = source.strip()
        if op in ("Add", "Sub"):
            ends = parse(r"\((\w+) ([-+]) (\w+), (\w+) ([-+]) (\w+)\),", arm, op)
            pair = f"({variables[ends[1]]} {ends[2]} {variables[ends[3]]}, "
            pair += f"{variables[ends[4]]} {ends[5]} {variables[ends[6]]})"
        elif op == "Mul":
            require(arm == ('{ let products = [ll * rl, ll * rh, lh * rl, lh * rh]; '
                            '( products.iter().copied().min().expect("four products"), '
                            'products.iter().copied().max().expect("four products"), ) }'), "review product corners")
            pair = "(Corners.box (· * ·) a b c d)"
        else:
            head = "{ if r.contains(0) { return Interval::Top; } "
            require(arm.startswith(head), "review zero divisor guard")
            if op == "Div":
                require(arm[len(head):] == compact("""
                    let quotients = [ ll.checked_div(rl), ll.checked_div(rh),
                        lh.checked_div(rl), lh.checked_div(rh), ];
                    let mut lo = i128::MAX; let mut hi = i128::MIN;
                    for quotient in quotients {
                        let Some(q) = quotient else { return Interval::Top; };
                        lo = lo.min(q); hi = hi.max(q);
                    }
                    (lo, hi) }
                """), "review quotient corners")
                pair = "(Corners.box Int.tdiv a b c d)"
            else:
                require(arm[len(head):] == compact("""
                    let magnitude = rl.abs().max(rh.abs()) - 1;
                    let (lo, hi) = if ll >= 0 { (0, magnitude) } else if lh <= 0 { (-magnitude, 0) }
                        else { (-magnitude, magnitude) };
                    (lo, hi) }
                """), "review remainder extremes")
                pair = "(Corners.remBounds a b c d)"
        zero = "if c ≤ 0 ∧ 0 ≤ d then .top else " if op in ("Div", "Rem") else ""
        rows.append(("." + op.lower(), zero + "restrict w " + pair))
    yield equations("bounded (w : Width) (a b c d : Int)", "Arith → Interval", rows)
    yield equations("transfer (w : Width) (op : Arith)", "Interval → Interval → Interval",
                    [(".bottom, _ | _, .bottom", ".bottom"),
                     (".range a b, .range c d", "bounded w a b c d op"), ("_, _", ".top")])


def generate(emela=EMELA):
    ranges, bounds, fusion = [(emela / p).read_text() for p in (RANGES, BOUNDS, FUSION)]
    negate = cmp_table(bounds, "negate", "negate")
    require(negate == cmp_table(ranges, "negate", "negate"), "comparison negation differs")
    sections = ["import Emela.Corners", "/- Generated by tools/intervals.py. -/",
                "namespace Emela.RangeRules", "open Extracted", *lattice(ranges),
                *transfer(ranges), negate, cmp_table(ranges, "swap", "swap"),
                translate_guard(fusion), eliminate(bounds), *counters(ranges, bounds), "end Emela.RangeRules"]
    return "\n\n".join(sections) + "\n"


def counters(src, bounds):
    """Translate the counting fragment after IR shape and exact-point checks."""
    raw = only(r"^    fn iteration_count\([^{]*\{(.*?)^    \}", src, "iteration_count")[1]
    body = compact(re.sub(r"//[^\n]*", "", raw))
    start = compact("""
        if step == 0 || sites.len() != 1 { return None; }
        let start = init.as_point()?;
        let width = IntWidth::of_type(self.m.locals[var].ty)?;
        let (min, max) = width.bounds();
        let (guard, recur_in_then) = loop_guard(body)?;
        let (op, lhs, rhs, _) = comparison(guard)?;
        let (var_on_left, bound) = if is_var(lhs, var) { (true, rhs) }
            else if is_var(rhs, var) { (false, lhs) } else { return None; };
        if super::uses::of_expr(bound, var) != 0 { return None; }
        let bound_interval = of_expr(self.m, bound, pre_env);
        let bound = bound_interval.as_point()?;
        let mut op = if recur_in_then { op } else { negate(op) };
        if !var_on_left { op = swap(op); }
        let steps = if step > 0 {
    """)
    require(body.startswith(start), "review induction assumptions")
    yield ("def normalize (left truth : Bool) (op : Cmp) : Cmp :=\n"
           "  let actual := if truth then op else negate op\n"
           "  if left then actual else swap actual")
    formula, check = body[len(start):].strip().split(" }; let steps: u64 = steps.try_into().ok()?; ")
    up, down = formula.split(" } else { let stride = -step; ")
    # Descending counts use the same recipe on the negated line.
    reverse = {"Lt": "Gt", "Le": "Ge", "Gt": "Lt", "Ge": "Le", "<": ">", ">": "<",
               "step": "stride", "bound - start": "start - bound"}
    mirror = re.sub(r"bound - start|\b(?:Lt|Le|Gt|Ge|step)\b|[<>]", lambda m: reverse[m[0]],
                    up.replace("=>", "@")).replace("@", "=>")
    require(mirror == down, "ascending and descending count formulas no longer dual")
    cases = parse(
        r"match op \{ BinOp::Lt => \{ if start ([<=>]+) bound \{ ceil_div\(bound - start, step\)\? \} else \{ 0 \} \} "
        r"BinOp::Le => \{ if start ([<=>]+) bound \{ \(bound - start\) / step \+ (\d+) \} else \{ 0 \} \} "
        r"BinOp::Gt \| BinOp::Ge => \{ if start > bound \|\| \(op == BinOp::Ge && start == bound\) "
        r"\{ return None; \} 0 \} _ => return None, \}", up, "induction cases")
    offset = parse(r"debug_assert!\(a >= 0 && b > 0\); a.checked_add\(b - (\d+)\)\?.checked_div\(b\)",
                   function(src, "ceil_div"), "ceil_div")[1]
    yield equations("ascending (x b s : Int)", "Cmp → Option Nat", [
        (".lt", f"some (if x {REL[cases[1]]} b then ((b - x + (s - {offset})) / s).toNat else 0)"),
        (".le", f"some (if x {REL[cases[2]]} b then ((b - x) / s + {cases[3]}).toNat else 0)"),
        (".gt", "if x > b then none else some 0"),
        (".ge", "if x ≥ b then none else some 0"),
        (".eq | .ne", "none")])
    m = parse(r"let end = start \+ i128::from\(steps\) \* step; if end ([<>]=?) min \|\| end ([<>]=?) max "
              r"\{ return None; \} Some\(steps\)", check, "induction last step")
    yield ("def count (w : Width) (x b s : Int) (op : Cmp) : Option Nat :=\n"
           "  if s = 0 then none else\n"
           "  let raw := if 0 < s then ascending x b s op else ascending (-x) (-b) (-s) (swap op)\n"
           "  raw.bind fun n =>\n"
           "    let last := x + (n : Int) * s\n"
           f"    if n ≥ 2^64 ∨ last {REL[m[1]]} (limits w).1 ∨ last {REL[m[2]]} (limits w).2 then none\n"
           "    else some n")
    entry = parse(r"let iterations = induction.iterations\?; let start = induction.init.as_point\(\)\?; "
                  r"let delta = i128::from\(iterations\).checked_mul\(induction.step\)\?; "
                  r"let end = start.checked_add\(delta\)\?; "
                  r"Some\(Interval::range\(start\.(min|max)\(end\), start\.(min|max)\(end\)\)\)",
                  function(bounds, "entry_interval"), "entry_interval")
    yield ("def entry (x s : Int) (n : Nat) : Interval :=\n"
           "  let last := x + (n : Int) * s\n"
           f"  interval ({entry[1]} x last) ({entry[2]} x last)")
