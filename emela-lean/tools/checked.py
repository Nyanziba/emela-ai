"""Recognize checked arithmetic strategies in the three runtime implementations."""
import re

import emitters
from extract import EMELA, compact, equations, function, only, parse, require

JS = emitters.JS + "runtime.mjs"
JS_CALL = emitters.JS + "emit/builtins.rs"
C = emitters.C + "emela_runtime.c"
C_CALL = emitters.C + "emit/builtin.rs"
WASM = emitters.WASM + "builtins.rs"
OPT = emitters.WASM + "runtime/number/option.rs"
TYPES = ("Int", "Int64", "UInt8", "UInt", "UInt64")
I32 = ".window (-2147483648) 2147483647"


def javascript(src, call, ty, add):
    name = ty + ("CheckedAdd" if add else "CheckedSub")
    fn = only(r'Builtin::' + name + r' => "(\$\w+)"', call, name)[1]
    body = only(r"^export function " + re.escape(fn) + r"\(a, b\) \{(.*?)^\}", src, fn)[1]
    op, predicate, yes, no = parse(r"const r = a ([+-]) b; return (.+?) \? (.*?) : (.*);",
                                    compact(body).replace("{ $tag: 0, $0: r }", "value"), fn).groups()
    require(op == ("+" if add else "-"), "wrong operation: " + fn)
    if (yes, no) == ("value", "$None"):
        signed, bits = parse(r"BigInt\.as(Ui|I)ntN\((\d+), r\) === r", predicate, fn).groups()
        return (".unsignedRound " if signed == "Ui" else ".signedRound ") + bits
    require((yes, no) == ("$None", "value"), "JS constructor: " + fn)
    if predicate in ("r < 0", "r < 0n"):
        return ".nonnegative"
    high, low = parse(r"r > (\d+)(?: \|\| r < (-\d+))?", predicate, fn).groups()
    return f".window ({low}) {high}" if low else f".cap {high}"


def native(src, call, ty, add):
    name = ty + ("CheckedAdd" if add else "CheckedSub")
    fn = only(r'Builtin::' + name + r'(?: \| Builtin::\w+)* => named\("(\w+)"\)', call, name)[1]
    body = compact(only(r"^em_ref " + fn + r"\([^)]*\) \{(.*?)^\}", src, fn)[1])
    symbol = "+" if add else "-"
    if ty == "Int":
        op, lo, hi = parse(r"int64_t r = \(int64_t\)a ([+-]) \(int64_t\)b; "
                           r"if \(r < (-\d+)LL \|\| r > (\d+)LL\) return EM_NONE; "
                           r"em_word w; w.i = \(int32_t\)r; return em_some\(w, false\);", body, fn).groups()
        require(op == symbol, fn)
        return f".window ({lo}) {hi}"
    if ty == "Int64":
        guard = ("(b > 0 && a > INT64_MAX - b) || (b < 0 && a < INT64_MIN - b)" if add else
                 "(b < 0 && a > INT64_MAX + b) || (b > 0 && a < INT64_MIN + b)")
        require(body == f"if ({guard}) return EM_NONE; return em_some_l(a {symbol} b);", fn)
        return ".precheck"
    if ty == "UInt8" and add:
        cap = parse(r"int32_t r = a \+ b; return r > (\d+) \? EM_NONE : em_some_i\(r\);", body, fn)[1]
        return ".cap " + cap
    bits, box = (64, "em_some_l") if ty == "UInt64" else (32, "em_some_i")
    u, i = f"uint{bits}_t", f"int{bits}_t"
    if add:
        require(body == f"{u} r = ({u})a + ({u})b; return r < ({u})a ? EM_NONE : {box}(({i})r);", fn)
        return f".carry {bits}"
    require(body == f"return ({u})a < ({u})b ? EM_NONE : {box}(({i})(({u})a - ({u})b));", fn)
    return ".ordered"


def wasm(src, option):
    # Read operand order, widths, instructions and both sides of the
    # compile-time add/sub and i32/i64 branches. Boxing is an assumption.
    def arm(label, program):
        raw = only(r"^            " + re.escape(label) + r" => \{(.*?)^            \}$", src, label)[1]
        raw = re.sub(r"//[^\n]*", "", raw)
        tokens = re.findall(r"ins\.(\w+)\(([^)]*)\);|&args\[(\d+)\]|if (op == Int64CheckedAdd|wide) \{", raw)
        ops = ["$" + a if a else ("?add" if b.startswith("op") else "?wide") if b
               else op + ("(" + v + ")" if v else "") for op, v, a, b in tokens]
        require(" ".join(ops) == program and raw.count("ins.") == sum(1 for op, *_ in tokens if op),
                "Wasm sequence: " + label)
        if "UInt64" in label:
            wide = "UInt64CheckedAdd" if "CheckedAdd" in label else "UInt64CheckedSub"
            require(f"let wide = op == {wide};" in raw, "Wasm width: " + label)

    require('IntCheckedAdd => self.option_call(cx, ins, dst, args, "int_checked_add")' in src, "wasm add")
    body = function(option, "int_checked_add")
    require("ins.local_get(0); ins.i64_extend_i32_s(); ins.local_get(1); ins.i64_extend_i32_s(); "
            "ins.i64_add(); ins.local_set(R); ins.local_get(R); ins.i64_const(-2147483648); "
            "ins.i64_lt_s(); ins.local_get(R); ins.i64_const(2147483647); ins.i64_gt_s(); "
            "ins.i32_or(); ins.if_(BlockType::Empty); ins.local_get(3); ins.return_(); ins.end();" in body
            and "ins.local_get(R); ins.i32_wrap_i64(); ins.i32_store" in body, "Wasm checked Int addition")
    arm("IntCheckedSub", "$0 i64_extend_i32_s $1 i64_extend_i32_s i64_sub local_set(r) local_get(r) "
        "i64_const(1 << 31) i64_add i64_const(u32::MAX as i64) i64_le_u local_get(r) i32_wrap_i64")
    arm("Int64CheckedAdd | Int64CheckedSub", "$0 $1 ?add i64_add i64_sub local_set(r) $0 local_get(r) "
        "i64_xor ?add $1 local_get(r) $0 $1 i64_xor i64_and i64_const(0) i64_ge_s local_get(r)")
    arm("UInt8CheckedAdd", "$0 $1 i32_add local_set(r) local_get(r) i32_const(0xFF) i32_le_u local_get(r)")
    arm("UIntCheckedAdd | UInt64CheckedAdd", "?wide $0 $1 ?wide i64_add i32_add local_set(r) "
        "local_get(r) $0 ?wide i64_ge_u i32_ge_u local_get(r)")
    arm("UInt8CheckedSub | UIntCheckedSub | UInt64CheckedSub",
        "?wide $0 $1 ?wide i64_ge_u i32_ge_u $0 $1 ?wide i64_sub i32_sub")
    return {"Int": (I32, ".biased"), "Int64": (".signs", ".signs"), "UInt8": (".cap 255", ".ordered"),
            "UInt": (".carry 32", ".ordered"), "UInt64": (".carry 64", ".ordered")}


def generate():
    def read(path):
        return (EMELA / path).read_text()
    strategies = wasm(read(WASM), read(OPT))
    rows = []
    for ty in TYPES:
        api = read("crates/emela-core/lib/core/" + ty.lower() + ".emel")
        for i, add in enumerate([True, False]):
            op = "add" if add else "sub"
            require(f"@intrinsic\npub fn checked_{op}(a: {ty}, b: {ty}) -> Option[{ty}]" in api, "API " + ty)
            for target, test in [("js", javascript(read(JS), read(JS_CALL), ty, add)),
                                 ("native", native(read(C), read(C_CALL), ty, add)),
                                 ("wasm", strategies[ty][i])]:
                rows.append((f".{target}, .{ty.lower()}, .{op}", test))
    return """import Emela.Frontend

/- Generated by tools/checked.py. Selection and guards, before boxing. -/
namespace Emela.CheckedRules

inductive Op where
  | add | sub
  deriving DecidableEq, Repr

inductive Test where
  | window (lo hi : Int)
  | signedRound (width : Nat)
  | unsignedRound (width : Nat)
  | cap (hi : Int)
  | nonnegative | precheck | ordered | biased | signs
  | carry (width : Nat)
  deriving DecidableEq, Repr

""" + equations("strategy", "Extracted.Backend → Width → Op → Test", rows) + "\n\nend Emela.CheckedRules\n"
