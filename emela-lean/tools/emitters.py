"""Restricted readers for binary code selection, its guards and exceptional cases."""
import re

from extract import compact, equations, function, only, parse, require

JS = "crates/emela-codegen-js/src/"
C = "crates/emela-codegen-c/src/"
WASM = "crates/emela-codegen-wasm/src/emit/"
DEFECTS = "crates/emela-lir/src/heap/defects.rs"
ARITH = ("add", "sub", "mul", "div", "rem")


def js_table(read, width):
    emit, runtime = read(JS + "emit.rs"), read(JS + "runtime.mjs")
    ty, prefix = ("Int64", "l") if width == 64 else ("Int", "i")
    choices = {}
    for symbol, op in zip("+-*", ARITH):
        if width == 64:
            template = 'BigInt.asIntN(64, {a} ' + symbol + ' {b})'
        elif op == "mul":
            template = 'Math.imul({a}, {b})'
        else:
            template = '(({a} ' + symbol + ' {b}) | 0)'
        choices[f'"{template}"'] = op
    for op, symbol in (("div", "/"), ("rem", "%")):
        name = "$" + prefix + op
        call = '"{}({a}, {b})", self.rt("' + name + '")'
        body = only(r"^export function " + re.escape(name) + r"\(a, b\) \{(.*?)^\}",
                    runtime, name)[1]
        test = "0n" if width == 64 else "0"
        result = f"(a {symbol} b) | 0" if width == 32 else (
            "BigInt.asIntN(64, a / b)" if op == "div" else "a % b")
        require(compact(body) == f'if (b === {test}) throw new $Defect("division by zero"); return {result};',
                f"review {name} runtime")
        choices[call] = op
    def select(op):
        fmt = only(r"^ +\(OpTy::" + ty + r", BinOp::" + op.title() +
                   r"\) => format!\(([^\n]+)\),$", emit, "JS " + ty + op)[1]
        require(fmt in choices, "unsupported JS format " + fmt)
        return choices[fmt]
    return [select(op) for op in ARITH]


def native_table(read, width):
    emit, runtime = read(C + "emit/mod.rs"), read(C + "emela_runtime.h")
    body = function(emit, "prim")
    prefix = "em_i" if width == 32 else "em_l"
    require('let p = if ty == PrimTy::I32 { "em_i" } else { "em_l" };' in body,
            "review helper selection")
    signed, unsigned = f"int{width}_t", f"uint{width}_t"
    for op, symbol in zip(ARITH + ("neg",), ("+", "-", "*", "/", "%", "-")):
        header = f"static inline {signed} {prefix}{op}({signed} a"
        header += ")" if op == "neg" else f", {signed} b)"
        b = only("^" + re.escape(header) + r" \{ return ([^;]+); \}$", runtime, prefix + op)[1]
        if op == "neg":
            expected = f"({signed})(0u - ({unsigned})a)"
        elif op in ("div", "rem"):
            special = prefix + "neg(a)" if op == "div" else "0"
            expected = f"b == -1 ? {special} : a {symbol} b"
        else:
            expected = f"({signed})(({unsigned})a {symbol} ({unsigned})b)"
        require(b == expected, f"review C {prefix}{op}")
    return [only(r"PrimOp::" + op.title() + r' => format!\("\{p\}(add|sub|mul|div|rem)'
                 r'\(\{\}, \{\}\)", a\[0\], a\[1\]\)', body, "C " + op)[1] for op in ARITH]


def wasm_table(read, width):
    emit = compact(read(WASM + "lower.rs"))
    runtime = read(WASM + "runtime/number/numeric.rs")
    name, prefix, ty = ("int_binop", "i", "I32 | PrimTy::Pos") if width == 32 else (
        "l_int_binop", "l", "I64")
    ops = only(r"PrimTy::" + re.escape(ty) + r" => match op \{ (Add => \{ .*?) Neg =>",
               emit, "Wasm " + ty)[1]
    values = []
    for op in ARITH:
        ins = only(op.title() + r" => \{ ([^{}]+) \}", ops, "Wasm " + op)[1]
        m = re.fullmatch(r"ins\.i" + str(width) + r"_(add|sub|mul)\(\);", ins)
        if m:
            values.append(m[1])
        else:
            values.append(parse(r'let f = self.rt\("' + prefix + r'(div|rem)"\); ins.call\(f\);',
                                ins, "Wasm division")[1])
    body = function(runtime, name)
    neg = f"ins.i{width}_const(0); ins.local_get(0); ins.i{width}_sub();"
    expected = 'let neg = |ins: &mut InstructionSink| { ' + neg + ' }; match name { "' + prefix + 'neg" => neg(ins), '
    for op in ("div", "rem"):
        special = "neg(ins);" if op == "div" else f"ins.i{width}_const(0);"
        expected += (f'"{prefix}{op}" => {{ ins.local_get(1); ins.i{width}_const(-1); ins.i{width}_eq(); '
                     f'ins.if_(BlockType::Result(ValType::I{width})); {special} ins.else_(); '
                     f'ins.local_get(0); ins.local_get(1); ins.i{width}_{op}_s(); ins.end(); }} ')
    require(body == expected + "_ => {} }", f"review Wasm {name} semantics")
    return values


def zero_guard(read):
    body = function(read(DEFECTS), "needs_zero_test")
    detected = only(r"^matches!\(op, ([A-Za-z:| ]+)\)", body, "integer zero test")
    suffix = (" && matches!( ty, PrimTy::I32 | PrimTy::I64 | PrimTy::U8 | PrimTy::U32 | PrimTy::U64 )"
              " && !matches!( args.get(1), Some(Operand::Const(Const::Int(n))) if *n != 0 )"
              " && !matches!( args.get(1), Some(Operand::Const(Const::Int64(n))) if *n != 0 )")
    require(body[detected.end():] == suffix, "known nonzero test")
    guarded = {s.removeprefix("PrimOp::").lower() for s in detected[1].split(" | ")}
    require(guarded and guarded.issubset(ARITH), "unknown guarded operator")
    return equations("heapChecks", "Arith → Bool",
                     [("." + op, str(op in guarded).lower()) for op in ARITH])


def structural(read):
    """Extract the self-reference shortcut and memoization interval from $eq."""
    js = read(JS + "runtime.mjs")
    raw = only(r"^export function \$eq\(a, b, floats = false\) \{(.*?)^\}",
               js, "JS structural equality")[1]
    body = compact(re.sub(r"//[^\n]*", "", raw))
    guard = only(
        r'^const stack = \[a, b\]; let walked = 0; let seen; while \(stack.length > 0\) \{ '
        r'const y = stack.pop\(\); const x = stack.pop\(\); if \(x === y\) \{ '
        r'if \((!?)floats \|\| typeof x !== "object" \|\| x === null \|\| seen\?\.has\(x\)\) continue; '
        r'if \(\+\+walked % ([1-9][0-9]*) === 0\) \(seen \?\?= new Set\(\)\).add\(x\); \} ',
        body, "JS identity shortcut")
    require(body[guard.end():] == (
        'if (typeof x !== "object" || typeof y !== "object" || x === null || y === null) '
        '{ return false; } if (Array.isArray(x)) { '
        'if (!Array.isArray(y) || x.length !== y.length) return false; '
        'for (let i = x.length - 1; i >= 0; i--) stack.push(x[i], y[i]); continue; } '
        'const keys = Object.keys(x); if (keys.length !== Object.keys(y).length) return false; '
        'for (let i = keys.length - 1; i >= 0; i--) { const k = keys[i]; '
        'if (!Object.hasOwn(y, k)) return false; stack.push(x[k], y[k]); } } return true;'
    ), "review order of equality traversal")
    rust = read(JS + "emit/equality.rs")
    emitter = compact(rust)
    require('let floats = if may_hold_float(typer, ty) { ", true" } else { "" };' in emitter
            and 'format!("{}({a}, {b}{floats})", self.rt("$eq"))' in emitter,
            "review emission of the float flag")
    analysis = function(rust, "may_hold_float")
    limit = only(r"^const MOST_TYPES: usize = ([1-9][0-9]*); ", analysis, "type walk limit")[1]
    require("Type::Float | Type::Any => return true," in analysis
            and "Type::Tuple(ts) => ts," in analysis
            and analysis.endswith("open.extend(inside.into_iter().filter(|&t| seen.insert(t))); "
                                  "if seen.len() > MOST_TYPES { return true; } } false"),
            "review possible float types")
    return (f"def eqMemoPeriod : Nat := {guard[2]}\n\n"
            f"def eqOverTypeLimit (count : Nat) : Bool := decide ({limit} < count)\n\n"
            "def eqSkip (identical floats object remembered : Bool) : Bool :=\n"
            f"  identical && ({guard[1]}floats || !object || remembered)\n\n"
            "def eqShortcut (identical floats object : Bool) : Bool :=\n"
            "  eqSkip identical floats object false")


def selectors(read):
    rows = []
    for target, table in (("native", native_table), ("wasm", wasm_table), ("js", js_table)):
        for bits in (32, 64):
            wide = str(bits == 64).lower()
            for op, impl in zip(ARITH, table(read, bits)):
                rows.append((f".{target}, {wide}, .{op}", "." + impl))
    return [zero_guard(read), equations("emitted", "Backend → Bool → Arith → Arith", rows), structural(read)]
