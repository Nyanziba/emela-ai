"""One concrete repair for spellings that come from other languages.

The compiler says where a program stops being Emela. These rules look at that place in the source
and say what to write there. A rule fires only on an error the compiler reported.
"""

import re

from diagnostics import _is_valid_type_args

NAME = r"[a-z_]\w*"
STOPPED = r"E11(01|09)"  # the parser expected something else here
UNKNOWN = r"E2101 cannot find (value|module or trait) "
LOOPS = (
    "Emela has no `while` or `for ... in`; use `List.each(xs, |x| { ... })`, "
    "`List.fold(xs, 0, |sum, x| sum + x)`, or "
    "`loop go(i: 0) { if i < n { go(i + 1) } else { i } }`"
)
IF = "write `if c { a } else { b }`"
OR_LINE = "a line cannot start with `||`; put the whole expression in parentheses to continue it"
LAMBDA = "an anonymous function is `|x| x + 1`"
FAILS = "write `fails` once and join the errors with `|`: `fails A | B`"
NOT_ERROR = (
    "`escape` takes only errors declared with `fails`; for an Option write "
    "`x match { Some(v) -> ...` and `None -> ... }`, or `Option.or(x, default)`"
)
LOOP_TYPES = (
    "`loop` takes a first value for each name, not a type: `loop %(f)s(xs: names, out: []) {`, "
    "with no call below it. To keep the types, write `fn %(f)s(` instead of `loop %(f)s(`"
)
LOOP_CALL = (
    "`%(f)s` exists only inside `loop %(f)s(...) { ... }`, which starts by itself: give the first "
    "values there, and drop this call"
)
ESCAPE = "the types around escape"
WRAP = (
    "`x escape { ... }` is `x` itself when nothing fails, so `x` and every arm need the same type. "
    "Wrap `x` first, as in `Some(f(a)) escape { Bad(..) -> None }`"
)
WRAP_BOOL = (
    "`x escape { ... }` is `x` itself when nothing fails, so `x` and every arm need the same type. "
    "For a Bool put a block there: `{` `_ = f(a)` `True` `} escape { Bad(..) -> False }`"
)
PRINT = (
    "use `dbg(x)` to debug; to print, `import Std.Console.{Console, SystemConsole}` and "
    '`with SystemConsole {` `out <- Console` `out.print_line("...")` `}`'
)
CALLS = {
    "len": "`List.length(xs)`, `String.length(s)` or `Array.size(a)`",
    "str": '`"#{x}"`',
    "format": '`"#{x}"`',
    "sum": "`List.fold(xs, 0, |a, b| a + b)`",
    "max": "`Int.max(a, b)`; over a list `List.fold(xs, first, Int.max)`",
    "min": "`Int.min(a, b)`; over a list `List.fold(xs, first, Int.min)`",
    "sorted": "`List.sort(xs)`",
    "reversed": "`List.reverse(xs)`",
    "range": "`List.range(0, n)`, which stops before `n`",
    "int": "`Int.parse(s)` for a text, `Float.truncate(x)` for a Float",
    "float": "`Float.parse(s)` for a text, `Float.from_int(n)` for an Int",
    "parseInt": "`Int.parse(s)`, which fails with `ParseError`",
    "parseFloat": "`Float.parse(s)`, which fails with `ParseError`",
    "ord": "`String.code_points(s)`, a list of Int",
    "chr": "`String.from_code_point(n)`, which gives an Option",
    "dict": "`Map.empty()` after `import Std.Map`",
    "set": "`Set.from_list(xs)` after `import Std.Set`",
    "Math": "`Int.max(a, b)`, `Float.floor(x)` and so on",
    "JSON": "`Json.decode(text)` after `import Std.Json`",
}
WORDS = (
    "type enum error effect handler layer const trait impl opaque suspend use with loop for break "
    "provide assert fail self as var let mut in do try catch throw async defer macro mod while "
    "return finally continue null nil typeof ensure instead"
).replace(" ", "|")

# A type where `loop` wants a value. `None` or `Idle` could be a value
TYPED_LOOP = rf"\bloop\s+(?P<f>{NAME})\([^)]*:\s*([A-Z]\w*\[|(U?Int\d*|Float|String|Bool)\s*[,)])"
# `a != x match {`, where the match takes `a != x`. The compiler explains it for `&&` and `||`
LOOSE_MATCH = (
    r"(?<![-=<>])(?P<op>==|!=|<=|>=|[<>*/%+-])\s*"
    r"\0(?P<x>[\w.]+(\((?:[^()]|\([^()]*\))*\))?)\s+match\b"
)
# Names that the compiler misses only after the code around them parses
OTHER_BOOL = {"true": "True", "false": "False"}
IMPORTED = ("Map", "Set", "Array")
# Words of other languages, which are no names that a program forgot to define
FOREIGN = set(f"{WORDS}|when|and|or|not|then|elif|lambda|raise|new|await|switch|is".split("|"))

# (code and message, place, repair, sure)
# `\0` in a place marks the column of the error; without it, anywhere on the line will do.
# A place is sure when it is never valid Emela, so the same text on other lines is wrong too.
# A pattern instead of True says what to look for there.
RULES = [
    # Declarations
    (
        "E1102 expected declaration",
        r"^\s*(pub\s+)?\0(function|def|func|fun|async|export|public|private|static)\s+\w",
        "declare a function with `fn name(x: Int) -> Int { ... }`; `pub fn` makes it public",
        True,
    ),
    (
        "E1102 expected declaration",
        r"^\s*\0(class|struct|interface|record|data)\s+\w+\s*[<({\[]",
        "declare a record with `type Point(x: Int)`, alternatives with `enum Shape { ... }`",
        True,
    ),
    (
        "E1109 expected newline after declaration",
        r"^\s*import\s+(?P<m>[\w.]+)\s*\0\{(?P<n>[^{}]*)\}",
        "write `import %(m)s.{%(n)s}`",
        False,
    ),
    (
        r"E11(02|09) expected (declaration|newline after declaration)",
        r"^\s*(\0(use|using|from|include|require)\b|import\b.*?\s*\0(from|as|\.\*))",
        "write `import Std.Map`, then call `Map.insert(...)`",
        False,
    ),
    (r"E1102", r"/\0?[/*]", "a comment starts with `#`; Int division is `a / b`", True),
    (
        r"E1101 expected (type|variant) name",
        r"\0(?P<n>[A-Z]\d*)\b",
        "`%(n)s` reads as a type parameter; give it a longer name",
        False,
    ),
    (
        "E1109 expected newline after declaration",
        r"^\s*(pub )?type (?P<n>\w+)\s*\0=?\s*\{",
        "a record uses parentheses: `type %(n)s(x: Int)`",
        False,
    ),
    (
        r"E1101 expected `\{`",
        r"^\s*(pub )?enum (?P<n>\w+)\s*\0=",
        "write `enum %(n)s {`, then one variant per line, then `}`",
        False,
    ),
    (
        "E1109 expected newline after declaration",
        r"\)\s*\0:\s*(?P<t>[A-Z(][\w\[\], .()]*?)\s*(\{|$)",
        "the result type follows `->`: `-> %(t)s {`",
        False,
    ),
    ("E1109 expected newline after declaration", r"\)[^=]*\0=", "a body is `{ ... }`", False),
    (
        "E1102 expected declaration",
        r"^\s*\0\{",
        "put `{` at the end of the line above, after the signature",
        False,
    ),
    (
        "E1109 expected newline after declaration",
        r"\bfails\s+(?P<a>[\w.]+)\s*\0(,|fails\b)\s*(?P<b>[\w.]+)",
        "write `fails` once and join the errors with `|`: `fails %(a)s | %(b)s`",
        False,
    ),
    ("E1109 expected newline after declaration", r"\bfails\b.*\0(,|fails\b)", FAILS, False),
    ("E1102 expected declaration", r"^\s*\0fails\b", FAILS, False),
    (
        "E1101 expected `->` before `fails`",
        r"\0fails\s+(?P<e>[\w.]+)",
        "write the result type first: `-> () fails %(e)s`",
        False,
    ),
    (
        "E1101 expected parameter name",
        r"\0\((?P<p>[^()]*)\)\s*:\s*(?P<t>\([^()]*\))",
        "a parameter is one name: write `t: %(t)s`, then `(%(p)s) = t` in the body",
        r"^\s*(pub\s+)?fn\b.*[(,]\s*\([^()]*\)\s*:",
    ),
    # Types
    (r"E11", r"(?P<t>\w+)\0<(?P<a>[^<>]*)>", "use square brackets: `%(t)s[%(a)s]`", False),
    (r"E11", r"(?P<t>\w+)\0<[^<>]*<", "use square brackets: `%(t)s[...]`", False),
    (
        "E1102 expected type",
        r"\b(?P<t>List|Option|Array|Set)\[\0\]",
        "name the type inside, as in `%(t)s[Int]`",
        False,
    ),
    ("E1102 expected type", r"(?P<t>\w+)\[\0\]", "write `List[%(t)s]`", False),
    (STOPPED, r"(?P<t>[A-Z]\w*)\0\?", "write `Option[%(t)s]`", False),
    ("E1102 expected type", r"\0(int|integer|long|i32|i64|u32|usize)\b", "write `Int`", False),
    ("E1102 expected type", r"\0number\b", "write `Int` or `Float`", False),
    ("E1102 expected type", r"\0(float|double|f32|f64)\b", "write `Float`", False),
    ("E1102 expected type", r"\0(string|str|char)\b", "write `String`", False),
    ("E1102 expected type", r"\0(bool|boolean)\b", "write `Bool`", False),
    ("E1102 expected type", r"\0(void|unit|null)\b", "write `()`", False),
    (
        "E1101 expected lower name",
        r"\b(?P<m>U?Int\d*)\.\0(?P<n>MAX|MIN)\b",
        "add `import %(m)s.{%(n)s}`, then write `%(n)s`; the number itself works too",
        False,
    ),
    # Statements
    (
        "E1102 expected type",
        rf"^\s*(?P<x>{NAME})\s*:\0=\s*(?P<v>\S.*)",
        "write `%(x)s = %(v)s`",
        False,
    ),
    (
        r"E11(01|02) expected (expression|`\}`)",
        r"(^\s+|\{\s*)\0(?P<w>let|var|mut|const)\s+(mut\s+)?(?P<v>\S.*)",
        "write `%(v)s`, without `%(w)s`",
        True,
    ),
    (
        "E1102 expected expression",
        r"\0return\b",
        "drop `return`: a block ends with its value. To stop early, " + IF,
        True,
    ),
    ("E1102 expected expression", r"\0while\b", LOOPS, True),
    (r"E1101 expected `\]`", r"\0for\b", "write `List.map(xs, |x| ...)`", False),
    (
        r"E1101 expected `\)`|E2106 expected constructor, found (type|enum)",
        rf"\bloop\s+(?P<f>{NAME})\(.*:\s*[A-Z]?\w*\0",
        LOOP_TYPES,
        TYPED_LOOP,
    ),
    (
        r"E11(01|02|09|11)",
        r"\bfor\s*(\([^)]*;|\(?\s*((const|let|var)\s+)?[\w, ()]+?\s(in|of)\s)",
        LOOPS,
        True,
    ),
    (
        "E1111",
        rf"^\s*(?P<x>{NAME})\s*(?P<op>[-+*/%])=\s*(?P<v>\S.*)",
        (
            "write `%(x)s = %(x)s %(op)s %(v)s`; "
            "a value that changes on each turn is a parameter of `loop` or `List.fold`"
        ),
        False,
    ),
    (
        "E1102 expected expression",
        rf"^\s*(?P<x>{NAME})(?P<op>[-+])(\0[-+]|[-+]\0)\s*$",
        (
            "write `%(x)s = %(x)s %(op)s 1`; "
            "a value that changes on each turn is a parameter of `loop` or `List.fold`"
        ),
        False,
    ),
    (
        "E1102 expected expression",
        r"\+\0\+",
        'there is no `++`: write `List.append(xs, ys)` for lists, `"#{a}#{b}"` for texts',
        True,
    ),
    (
        "E1111",
        rf"^\s*(?P<p>{NAME})\.(?P<f>{NAME})\s*=[^=]",
        "a value never changes; build a new one: `p2 = Type(%(f)s: ..., ..%(p)s)`",
        False,
    ),
    (
        "E1102 expected expression",
        r"\0throw\b\s*(?P<e>.*)",
        "write `fail %(e)s` and declare it with `fails`",
        True,
    ),
    (STOPPED, r"\braise\s+\0(?P<e>.*?)\s*\}?$", "write `fail %(e)s`, declared with `fails`", True),
    (
        "E1102 expected expression",
        r"\0try\b",
        "write `f(x) escape { Bad(..) -> 0 }` to handle the error `Bad`",
        False,
    ),
    (STOPPED, r"\bawait\s+\0", "drop `await`", True),
    (STOPPED, r"\bnew\s+\0(?P<n>[A-Z]\w*)", "drop `new`; for an empty one `%(n)s.empty()`", True),
    (STOPPED, r"\0elif\b", "write `else if`", True),
    (STOPPED, r"\bswitch\b.*\0\{", "write `x match { 0 -> ...`, then `_ -> ... }`", False),
    (r"E1101 expected `\{`", r"\bif\b.*\0", IF, False),
    ("E1111", r"\bif\b.*:\s*$", IF, False),
    (STOPPED, r"\s\?\s*\0[^:]*:", IF, False),
    # Matches
    (
        "E1401",
        r"\0match\s+(?P<v>[^{\s][^{]*?)\s*\{",
        "the value comes first: `%(v)s match {`",
        True,
    ),
    ("E1101 expected `->`", r"\0=>", "an arm uses `->`, not `=>`", True),
    ("E1101 expected `->`", r"\0when\b", "a guard starts with `where`", False),
    (
        STOPPED + " .*match arm",
        r"(->.*|^\s*[})\]]+\s*)\0,",
        "put each arm on its own line, without `,`",
        False,
    ),
    (
        "E1102 expected expression",
        r"->\s*\0\s*$",
        "start the value on the same line as `->`, or write `-> {` and close it with `}`",
        True,
    ),
    (r"E2106 expected error, found constructor", r"\0(Some|None|Ok|Err)\b", NOT_ERROR, False),
    (
        r"E3001 .*expected `(?P<t>(?!Option|Result).+)`, found `(Option|Result)\[",
        r"\0(Some|None|Ok|Err)\b.*->",
        "the value matched here is already `%(t)s`; use it without `match`",
        False,
    ),
    (
        r"E3001 .*expected `Option\[.*found `Result\[",
        r"\0(Ok|Err)\b.*->",
        "the value matched here is an Option; its arms are `Some(v)` and `None`",
        False,
    ),
    (
        r"E3105",
        r"\0(?P<n>[A-Z][\w.]*)(\(\w*\))?\s*(->|,|\)|$)",
        "write `%(n)s(..)`, or name every field",
        False,
    ),
    # Expressions
    (
        "E3001",
        LOOSE_MATCH,
        "`match` takes all of the expression before it: write `%(op)s (%(x)s match { ... })`",
        False,
    ),
    ("E1102 expected expression", r"\0\.\.\.", "`...` is not code; write it out in full", True),
    (
        "E1102 expected expression",
        r"(^|[^=<>!])=\s*\0\s*$",
        "start the value on the same line as `=`",
        True,
    ),
    (
        "E1102 expected expression",
        r"(?P<op>\|\||&&|\|>|[=!]=|[<>]=?|[*/%+-])\s*\0\s*$",
        "a line cannot end with `%(op)s`; put the whole expression in parentheses to continue it",
        False,
    ),
    (STOPPED, r"\}\s*\0\|>", "put the part before `|>` in parentheses, or bind it first", False),
    (
        STOPPED,
        r"\s\0as\b",
        "there is no `as`; give the type at a binding: `xs: List[Int] = []`",
        False,
    ),
    (r"E1111|E1101", r"\((?P<a>[^()]*)\)\s*\0?=>", "write `|%(a)s| ...`; " + LAMBDA, False),
    (r"E1111|E1101", rf"(?P<a>{NAME})\s*\0?=>", "write `|%(a)s| ...`; " + LAMBDA, False),
    (STOPPED, r"\blambda\s+\0(?P<a>[\w, ]+):", "write `|%(a)s| ...`; " + LAMBDA, False),
    (r"E11", r"[=!]==", "compare with `==` and `!=`", False),
    (r"E11", r"\w\s*\0::", "join names with `.`, as in `List.length(xs)`", False),
    (r"E1102 expected expression", r"(\*\0\*|\0\*\*)", "there is no `**`; write `a * a`", True),
    (
        r"E1102 expected expression",
        r">\0>",
        "write `Int.shift_right(a, n)`; `Int64` has its own `Int64.shift_right`",
        True,
    ),
    (
        r"E1102 expected expression",
        r"<\0<",
        "write `Int.shift_left(a, n)`; `Int64` has its own `Int64.shift_left`",
        True,
    ),
    (r"E1005", r"\0&", "write `&&` for Bool, `Int.bit_and(a, b)` for bits", False),
    (r"E1005", r"\0\^", "write `Int.bit_xor(a, b)`", False),
    (r"E1005", r"\0~", "write `Int.bit_not(a)`", False),
    (
        r"E1101 expected `[)}\]]`|E1109",
        r"^[^|]*(\|[^|]*\|[^|]*)*\w\)?\s*\0\|(?![^|]*\|)",
        "write `||` for Bool, `Int.bit_or(a, b)` for bits",
        False,
    ),
    (STOPPED, r"\s\0and\s", "write `&&`", True),
    (STOPPED, r"\s\0or\s", "write `||`", True),
    (STOPPED, r"\bnot\s+\0", "write `!x`", True),
    (STOPPED, r"\0is\b", "compare with `==`, or ask `Option.is_none(x)`", False),
    (
        "E1101 expected lower name",
        rf"(?<![\w.])(?P<t>{NAME})\.\0(?P<i>\d)\b",
        (
            "a tuple has no `.%(i)s`; take it apart: `(x, y) = %(t)s`, "
            "or as a parameter `|(x, y)| ...`"
        ),
        True,
    ),
    (
        "E1101 expected lower name",
        r"[)\]}]\.\0(?P<i>\d)\b",
        "a tuple has no `.%(i)s`; take it apart: `(x, y) = ...`",
        False,
    ),
    (
        STOPPED,
        r"\b\d+\0\.\.|[(\[=]\s*[a-z_]\w*\0\.\.(?!\s*[a-z_]\w*\()",
        "write `List.range(0, n)`, which stops before `n`",
        False,
    ),
    (
        STOPPED,
        r"\0\[[^\[\]]*:[^\[\]]*\]",
        (
            "there are no slices; use `List.take(xs, n)`, `List.drop(xs, n)` or "
            "`Array.slice(a, from, to)`. `String.chars(s)` gives the characters of a text"
        ),
        False,
    ),
    (
        STOPPED,
        r"[\w)]\0\[-\d+\]",
        "count from the end with `List.last(xs)`, which gives an Option",
        False,
    ),
    (
        STOPPED,
        r"(?<![\w.])(?P<a>[a-z_][\w.]*)\0\[(?P<i>[^\[\],]+)\]",
        (
            "there is no `%(a)s[%(i)s]`; `List.get(%(a)s, %(i)s)`, `Array.get` and `Map.get` "
            "give an Option"
        ),
        False,
    ),
    (
        STOPPED,
        r"\)\0\[(?P<i>[^\[\],]+)\]",
        "there is no `[%(i)s]`; `List.get(xs, %(i)s)`, `Array.get` and `Map.get` give an Option",
        False,
    ),
    (
        r"E1104",
        r"\.\.",
        "`..` comes last: `[x, ..xs]`; to add at the end `List.append(a, b)`",
        False,
    ),
    (
        STOPPED,
        r"^(?!\s*(pub )?(suspend )?fn\b[^{]*\0).*\b(?P<n>[A-Z]\w+)\s*\0\{",
        "a value is built with parentheses: `%(n)s(x: 1)`",
        False,
    ),
    (r"E1005", r"\0'", 'a string uses double quotes: `"a"`', False),
    (r"E1005", r"\0`", 'a string uses double quotes: `"text #{x}"`', False),
    (
        STOPPED,
        r'(^|[\s(\[{,=])[a-zA-Z]{1,2}\0"',
        'put the value in the string as `"#{x}"`, without a prefix',
        False,
    ),
    (
        "E1001",
        r'\\"',
        'inside `#{ }` write quotes without `\\`: `"#{f("a")}"`',
        False,
    ),
    (
        r"E3003 .*found `String`",
        r"\0([^,()]|\((?:[^()]|\([^()]*\))*\))*\+|\+\s*\0",
        'write `"#{a}#{b}"` or `String.append(a, b)`',
        False,
    ),
    (r"E3003 .*found `List\[", r"\0", "write `List.append(xs, ys)`", False),
    # Names and types that exist elsewhere
    *[
        (UNKNOWN, rf"\0{name}\b", f"write `{right}`", rf"(?<![\w.]){name}\b(?!\s*(:|=(?!=)))")
        for name, right in OTHER_BOOL.items()
    ],
    (UNKNOWN, r"\0some\b", "write `Some(x)`", False),
    (
        r"E2102 module `List` has no `(repeat|replicate|fill)`",
        r"\0",
        "write `List.map(List.range(0, n), |_| x)`",
        False,
    ),
    (
        r"E1102 expected expression|" + UNKNOWN,
        r"\0(null|nil|none|undefined)\b",
        "write `None`",
        False,
    ),
    (UNKNOWN, r"\0(print|println|printf|print_line|puts|echo|console)\b", PRINT, False),
    *[(UNKNOWN, rf"\0{name}\b", "write " + call, False) for name, call in CALLS.items()],
    (r"E1112|E3001 .*found `fn\(\) -> ", r"^\s*\0\|\|", OR_LINE, False),
    (
        r"E3001 .*(expected|found) `fn\(\) -> ",
        r"\0",
        "this is a function, not its result; where it is made, add `()`, as in `Map.empty()`",
        False,
    ),
    (
        r"E3001 .*expected `fn\(\(.*found `fn\([^()]+,",
        r"\0(?P<f>[\w.]+)",
        "each item is one tuple; take it apart: `|(a, b)| %(f)s(a, b)`",
        False,
    ),
    (
        r"E3001 .*expected `(?![^`]*Option)[^`]*`, found `(?!fn\()[^`]+Option\[",
        r"\0",
        "a value inside is an Option; take it out with `Option.or(x, default)`",
        False,
    ),
    (
        "E3202",
        r"\0.*?\bor_fail\((?P<v>[^()]*)",
        "`or_fail` takes an error; for a default value write `Option.or(x, %(v)s)`",
        False,
    ),
    (r"E3107 type `\(", r"\0", "a tuple has no names; take it apart with `(a, b) = t`", False),
    (r"E3001 .*, found `\(\)`", r"\0if\b", "add `else { ... }`; without it `if` gives `()`", False),
    (
        r"E3001 .*expected `String`, found `(Int|Float|Bool|U?Int\d*)`",
        r"\0",
        'write `"#{x}"`',
        False,
    ),
    (
        r"E3001 .*expected `Float`, found `Int`",
        r"\0\d+",
        "write it with a point, as in `2.0`",
        False,
    ),
    (r"E3001 .*expected `Float`, found `Int`", r"\0", "write `Float.from_int(n)`", False),
    (
        r"E3001 .*expected `Int`, found `Float`",
        r"\0",
        "Int and Float do not mix: `Float.from_int(n)`, or back with `Float.round(x)`",
        False,
    ),
    (r"E3001 .*expected `List\[.*found `Array\[", r"\0", "write `Array.to_list(a)`", False),
    (
        r"E3001 .*expected `List\[.*found `String`",
        r"\0",
        "a text is not a list; use `String.length(s)` or such, or `String.chars(s)` to get a list",
        False,
    ),
    (r"E3001 .*expected `Array\[.*found `List\[", r"\0", "write `Array.from_list(xs)`", False),
    (
        "E3004",
        r"(?P<t>U?Int\d+)\.from_int\(\0?-?\0?(?P<n>\d+)",
        "`from_int` takes an Int; write the number alone, with its type: `n: %(t)s = %(n)s`",
        False,
    ),
    (
        r"E3111 call to `(?P<f>\w+)`",
        r"\0",
        (
            "`%(f)s(...)` has to be the last step of its own `loop`, not inside another loop or "
            "call: bind that result first (`r = ...`), then end with `%(f)s(...)`"
        ),
        False,
    ),
    # Last, because the rules above know more about some of these words
    (
        r"E11",
        rf"\0(?P<w>{WORDS})\b(?!\s+\w)",
        "`%(w)s` is a reserved word; use another name",
        r"(?<![\w.])%(w)s\b(?!\s+\w)",
    ),
]
RULES = [(re.compile(said), place, fix, sure) for said, place, fix, sure in RULES]


def mask(text):
    """Blank comments and the text of strings. Columns stay, and so does the code in `#{ }`."""
    out, inside, i = [], [], 0  # inside: the quotes and braces that are open
    while i < len(text):
        quote = inside[-1] if inside and inside[-1] != "{" else ""
        step, keep = 1, not quote
        if text[i] == "\n":
            keep = True
            if '"' in inside:  # only a """ string goes on to the next line
                del inside[inside.index('"') :]
        elif quote and text.startswith(quote, i):
            step, keep = len(inside.pop()), True
        elif quote and text.startswith("#{", i):
            step = 2
            inside.append("{")
        elif quote:
            step = 2 if text[i] == "\\" and text[i + 1 : i + 2] != "\n" else 1
        elif text[i] == '"':
            inside.append('"""' if text.startswith('"""', i) else '"')
            step = len(inside[-1])
        elif text[i] == "#":
            end = text.find("\n", i)
            step, keep = (len(text) if end < 0 else end) - i, False
        elif text[i] == "{":
            inside.append("{")
        elif text[i] == "}" and inside:
            inside.pop()
            keep = not inside or inside[-1] == "{"
        out.append(text[i : i + step] if keep else " " * len(text[i : i + step]))
        i += step
    return "".join(out)


class Source:
    def __init__(self, text):
        self.lines = text.split("\n")
        self.code = mask(text).split("\n")


def type_arguments(line, start):
    """Read `name[Types](` when its bracket is at `start`. Indexing has no types in it."""
    callee = re.search(r"(?<![\w.])(?:[A-Za-z_]\w*\.)*[A-Za-z_]\w*$", line[:start])
    if line[start] != "[" or not callee or re.search(r"\bfn\s+$", line[: callee.start()]):
        return None
    depth = 0
    for end in range(start, len(line)):
        depth += (line[end] in "[({") - (line[end] in "])}")
        if not depth:
            types = line[start + 1 : end].strip()
            if line[end + 1 :].lstrip().startswith("(") and _is_valid_type_args(types):
                return {"kind": "explicit_type_args", "callee": callee[0], "type_args": types}
            return None
    return None


def escaped(source, line, at):
    """Whether the value at this place is `x` in `x escape { ... }`, or one of its arms."""
    before, after = source.code[line - 1][:at], source.code[line - 1][at:]
    if re.search(r"(^|=|->|\{)\s*$", before) and re.match(r"[^{}]*\bescape\s*\{", after):
        return True
    if not re.search(r"->\s*$", before):
        return False
    depth = 0
    for text in [before, *reversed(source.code[: line - 1])]:
        for i in range(len(text) - 1, -1, -1):
            depth += (text[i] == "}") - (text[i] == "{")
            if depth < 0:
                return re.search(r"\bescape\s*$", text[:i]) is not None
    return False


def typed_loops(source):
    """The names of loops that have types in place of first values."""
    return {found["f"] for text in source.code if (found := re.search(TYPED_LOOP, text))}


def ahead(source):
    """What the compiler will say once the file parses, with the repair and where to look."""
    code = "\n".join(source.code)
    for name, right in OTHER_BOOL.items():
        if not re.search(rf"\b{name}\s*(:|=(?!=))|\|[^|\n]*\b{name}\b[^|\n]*\|", code):
            where = rf"(?<![\w.]){name}\b"
            yield name, "E2101", "cannot find value", f"write `{right}`", where
    for name in IMPORTED:
        here = rf"(?m)^(import\b.*\{{[^}}]*|.*\b(type|enum)\s+){name}\b"
        if not re.search(here, code):
            fix = f"write `import Std.{name}.{{{name}}}`"
            yield name, "E2106", "cannot find type", fix, rf"(?<![\w.]){name}\["


def _elsewhere(source, line, starts):
    """Lines that have the mistake too, with this line again when it has more than one."""
    return [n for n, text in enumerate(source.code, 1) if len(starts(text)) > (n == line)]


def find(source, code, message, line, column):
    """Return what to write at one error and where else that applies, or None.

    `also` is None when the place alone does not prove the mistake. `rule` tells mistakes apart."""
    if not 1 <= line <= len(source.code) or not 1 <= column <= len(source.code[line - 1]) + 1:
        return None
    text, shown, at = source.code[line - 1], source.lines[line - 1], column - 1
    bracket = code.startswith("E11") and text[at : at + 1] == "["
    if bracket and (detail := type_arguments(text, at)):
        also = _elsewhere(
            source, line, lambda t: [i for i in range(len(t)) if type_arguments(t, i)]
        )
        return {"rule": "type arguments", "detail": detail, "also": also}
    if code == "E3001" and escaped(source, line, at):
        fix = WRAP_BOOL if "`Bool`" in message else WRAP
        return {"rule": ESCAPE, "fix": fix, "also": None}
    unknown = re.match(r"cannot find value `(?P<f>\w+)` in this scope", message)
    if unknown and any(re.search(rf"\bloop\s+{unknown[1]}\(", t) for t in source.code):
        return {"rule": "loop call", "fix": LOOP_CALL % unknown.groupdict(), "also": None}
    below = next((t for t in source.code[line:] if t.strip()), "")
    if "expected `{`" in message and not text[at:].strip() and re.match(r"\s*\|\|", below):
        return {"rule": "line of ||", "fix": OR_LINE, "also": None}
    for said, place, fix, sure in RULES:
        heard = said.match(f"{code} {message}")
        if not heard:
            continue
        pointed = r"\0" in place
        found = re.search(place, text[:at] + "\0" + text[at:] if pointed else text)
        if not found:
            continue
        original = shown[:at] + "\0" + shown[at:] if pointed else shown
        groups = heard.groupdict() | {
            key: original[slice(*found.span(key))].replace("\0", "").strip()
            for key in found.groupdict()
        }
        also = None
        if sure:
            wrong = place.replace(r"\0?", "").replace(r"\0", r"(?<!\w)")
            wrong = re.compile(wrong if sure is True else sure % groups)
            also = _elsewhere(source, line, wrong.findall)
        rule = sure if isinstance(sure, str) else place
        return {"rule": rule, "fix": fix % groups, "also": also}
    return None
