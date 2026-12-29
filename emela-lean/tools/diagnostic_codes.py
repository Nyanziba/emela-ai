"""Read Appendix A, the syntax map, the driver code registry and two diagnostic paths."""
import re

from extract import EMELA, SPEC, compact, only, parse, require
from positions import CLI

SYNTAX = "crates/emela-syntax/src/diagnostic.rs"
VALIDATION = "crates/emela-syntax/src/validation.rs"
CODES = "crates/emela-driver/src/diagnostic/code.rs"
POME = "crates/emela-pome/src/manifest.rs"
POME_ERROR = "crates/emela-pome/src/project.rs"
PROJECT = "crates/emela-driver/src/project/pome.rs"
MAIN = "crates/emela-cli/src/main.rs"
DEPS = "crates/emela-cli/src/pome.rs"
SPEC_FILE = "spec/diagnostics.md"


def number(code):
    parse(r"[EW][0-9]{4}", code, "diagnostic code")
    return int(code[1:]) + (10000 if code[0] == "W" else 0)


def specification(text):
    bands, table = text.split("`[diag.bands]`\n\n| Band | Stage | Subjects |", 1)[1].split("## List `[diag.list]`")
    subjects = []
    for line in bands.splitlines():
        if line.startswith("| E"):
            if "Reserved" in line:
                require(line == "| E6xxx to E8xxx | Reserved | |", "review reserved stages")
                continue
            stage, entries = parse(r"\| E(\d)xxx \| [^|]+ \| (.*) \|", line, "band").groups()
            codes = re.findall(r"E(\d\d)xx\b", entries)
            require(codes and all(x.startswith(stage) for x in codes), "stage/subject mismatch")
            subjects.extend(map(int, codes))
    listed, retired = [], []
    for line in table.splitlines():
        if not line.startswith("|") or line.startswith(("| Code |", "|---")):
            continue
        code, _, meaning = parse(r"\| ([^ ]+) \|([^|]*)\| (.*)\|", line, "diagnostic row").groups()
        listed.append(number(code))
        if meaning.startswith("Retired "):
            retired.append(number(code))
    require(subjects and retired and listed, "empty diagnostic table")
    return subjects, sorted(listed), sorted(retired)


def entries(syntax, driver):
    variants = only(r"^pub enum DiagnosticCode \{(.*?)^\}", syntax, "syntax variants")[1]
    names = [parse(r"\s*(\w+),", row, "variant")[1] for row in variants.splitlines()
             if row.strip() and not row.lstrip().startswith("//")]
    arms = only(r"pub const fn as_str\(self\).*?match self \{(.*?)^        \}", syntax, "as_str")[1]
    pairs = []
    for row in arms.splitlines():
        if not row.strip() or row.lstrip().startswith("//"):
            continue
        patterns, code = parse(r'\s*(Self::.*?) => "([^"]+)",', row, "code arm").groups()
        for pattern in patterns.split(" | "):
            pairs.append((parse(r"Self::(\w+)", pattern, "variant")[1], code))
    values = dict(pairs)
    require(sorted(names) == sorted(values) and len(values) == len(pairs), "incomplete syntax map")
    warning = only(r"pub const fn is_warning\(self\) -> bool \{\s*matches!\(self, (.*?)\)\s*\}", syntax,
                   "syntax warning set")[1]
    warnings = {parse(r"Self::(\w+)", token, "warning")[1] for token in warning.split(" | ")}
    require(warnings <= set(names), "unknown warning name")
    constants = []
    for line in driver.splitlines():
        if not line.strip() or line.startswith(("//", "use ")):
            continue
        name, literal, alias = parse(
            r'pub const (\w+): &str = (?:"([^"]+)"|DiagnosticCode::(\w+)\.as_str\(\));',
            line, "driver code").groups()
        constants.append((name, literal if literal else values[alias]))
    require(constants, "no driver codes")
    return [(name, code, name in warnings) for name, code in pairs], constants


def lists(name, typ, rows, width):
    groups = [", ".join(rows[i:i+width]) for i in range(0, len(rows), width)]
    return f"def {name} : List {typ} :=\n  [" + ",\n   ".join(groups) + "]"


def paths(appendix, syntax):
    def read(path):
        return compact((EMELA / path).read_text())
    require("if let Some(both) = dev_dependencies .keys() .find(|p| dependencies.contains_key(*p)) "
            "{ return Err(ManifestError::InBoth(both.clone())); }" in read(POME), "duplicate manifest rule")
    require("Manifest::parse(&text).map_err(|e| PomeError::of_manifest(&manifest_file, &e))?" in read(PROJECT)
            and "ManifestError::InBoth(_) => PomeError::InBoth { manifest: file.to_path_buf(), "
                "message: e.to_string(), }" in read(POME_ERROR),
            "driver manifest path")
    binding = only(r"PomeError::InBoth \{ manifest, message \} => Some\( "
                   r"Diagnostic::error\(message.clone\(\)\) .with_code\(code::(\w+)\) "
                   r".at\(Location::Path\(manifest.clone\(\)\)\), \),", read(PROJECT),
                   "dependency diagnostic")[1]
    emitted = only(r'pub const ' + re.escape(binding) + r': &str = "(E\d{4})";',
                   read(CODES), "dependency code")[1]
    require("let dependencies = emela_driver::project_dependencies(" in read(DEPS), "dependency driver")
    require("Err(error) => return Err(InputError::Dependencies(Box::new(input), error))" in read(MAIN)
            and "return match emela_driver::dependency_diagnostic(&error) { Some(diagnostic) => "
                "request.failure(Some(&input), &[diagnostic], &SourceDb::new())," in read(MAIN)
            and "Err(InputError::Dependencies(_, error)) => { print_dependency_error(&error);" in read(MAIN)
            and "match emela_driver::dependency_diagnostic(error) { Some(diagnostic) => "
                "print_diagnostics(&[diagnostic], &SourceDb::new())," in read(MAIN),
            "dependency failures")
    require("self.answer(input, diagnostics, sources, &rendered, None)" in read(CLI)
            and '"code": diagnostic.code,' in read(CLI), "compiler check manifest failures")
    spec = (SPEC / "spec/language/04-modules.md").read_text()
    expected = only(r"Writing the same Pome in both .*?is a compile error \((E[0-9]+)\)", spec,
                    "duplicate Pome")[1]
    require(f"| {expected} |" in appendix and "is in both [dependencies] and [dev-dependencies]" in read(POME),
            "dependency diagnostic")
    require("code: DiagnosticCode::GuardAfterIf," in read(VALIDATION), "guard diagnostic")
    old, new = [only(r"\| ([EW][0-9]+) \| \| " + phase + r" 0\.30, the guard of an arm written after `if`",
                     appendix, "guard transition")[1] for phase in ("Until", "From")]
    guard = next((code, warn) for name, code, warn in syntax if name == "GuardAfterIf")
    return f"""def expectedCollision : Nat := {number(expected)}

def overlap (deps dev : List String) : Option String :=
  dev.find? fun p => deps.contains p

def emittedCollision : Nat := {number(emitted)}

def actualGuard : Bool × String := ({str(not guard[1]).lower()}, "{guard[0]}")

def expectedGuard (minor : Nat) : Bool × String :=
  if minor < 30 then (false, "{old}") else (true, "{new}")"""


def generate():
    appendix = (SPEC / SPEC_FILE).read_text()
    subjects, official, retired = specification(appendix)
    syntax, driver = entries((EMELA / SYNTAX).read_text(), (EMELA / CODES).read_text())
    table = [(number(code), "some " + str(w).lower()) for _, code, w in syntax]
    table.extend((number(code), "none") for _, code in driver)
    codes = sorted({n for n, _ in table})
    data = [lists(name, "Nat", list(map(str, entries)), 12) for name, entries in
            [("subjects", subjects), ("official", official), ("retired", retired), ("registry", codes)]]
    data.append(lists("bindings", "(Nat × Option Bool)", [f"({n}, {w})" for n, w in sorted(table)], 5))
    return """import Emela.Supplies

/- Generated by tools/diagnostic_codes.py. Edddd = dddd, Wdddd = 10000 + dddd.
   A present Bool records is_warning on a syntax variant, none a driver constant. -/
namespace Emela.DiagnosticRules

""" + "\n\n".join(data + [paths(appendix, syntax)]) + "\n\nend Emela.DiagnosticRules\n"


# These links point to a particular observation or model. They do not claim
# full coverage of all conditions under which a code may be produced.
EXAMPLES = {
    "E1101": ("整形に失敗したファイルの保持", "format"),
    "W1001": ("予約語への移行", "keywords"),
    "E1106": ("比較演算子の連鎖", "precedence"),
    "E1406": ("if ガードのエラーへの移行", "diagnostic-transition"),
    "W1401": ("if ガードの警告", "diagnostic-transition"),
    "E2101": ("未定義名の診断位置", "diagnostic-location editor-position"),
    "E1501": ("markup の字句。2つの診断表に未登録", "markup-stage"),
    "E1502": ("markup の終了タグ。2つの診断表に未登録", "markup-stage"),
    "E1503": ("markup の要素名と属性名。2つの診断表に未登録", "markup-stage"),
    "W2304": ("実験機能の名前と安定化", "feature-flags unsigned-stage markup-stage"),
    "W2305": ("実験機能の値の型", "feature-flags"),
    "E2308": ("通常依存と開発依存で同じ Pome を指定", "manifest-code manifest-overlap"),
    "E3001": ("型の不一致後に残る整数制約", "integer-rollback integer-alternative union-trace"),
    "W3001": ("main の戻り値", "main"),
    "W3003": ("公開関数の型と効果の省略", "public-signature"),
    "E4202": ("仕様では廃止。ドライバの定数が残る", ""),
    "E3004": ("整数リテラルの範囲と最小値の表し方", "literals numerals int-spelling"),
    "E3102": ("UInt8 を列挙したパターンの網羅性", "byte-match finite-match"),
    "E3108": ("束縛の中の定数と、失敗し得るパターン全体の診断位置", "binding-const"),
    "W3101": ("UInt8 の末尾のワイルドカードと冗長性", "byte-match finite-match"),
    "E4108": ("Process の丸括弧の省略", "diagnostic-transition process-parens"),
    "W4101": ("丸括弧の省略に対する警告の移行", "diagnostic-transition process-parens"),
    "W9001": ("公開時の版の引上げ幅。公開操作は未検査", ""),
}


def index(groups):
    appendix = (SPEC / SPEC_FILE).read_text()
    syntax_text, driver_text = [(EMELA / path).read_text() for path in (SYNTAX, CODES)]
    _, official, retired = specification(appendix)
    syntax, driver = entries(syntax_text, driver_text)
    rows = {}
    for line, text in enumerate(appendix.splitlines(), 1):
        match = re.match(r"^\| ([EW][0-9]{4}) \|", text)
        if not match:
            continue
        code = match[1]
        note, examples = EXAMPLES.get(code, ("", ""))
        pairs = examples.split() + ["diagnostic-codes"]
        require(set(pairs) <= groups and len(set(pairs)) == len(pairs), "review links for " + code)
        require(code not in rows, "duplicate diagnostic " + code)
        rows[code] = dict(line=line, retired=number(code) in retired, note=note, pairs=pairs, bindings=[])
    require(sorted(map(number, rows)) == official and set(EXAMPLES) <= rows.keys(), "review diagnostic rows")

    def bind(code, path, name, matches, warning=None):
        require(code in rows and len(matches) == 1, "review binding " + name)
        rows[code]["bindings"].append(dict(path=path, name=name, line=matches[0], warning=warning))

    for name, code, warning in syntax:
        pattern = re.compile(r"\bSelf::" + re.escape(name) + r"\b")
        bind(code, SYNTAX, "DiagnosticCode::" + name,
             [i for i, line in enumerate(syntax_text.splitlines(), 1)
              if pattern.search(line) and f'=> "{code}"' in line], warning)
    for name, code in driver:
        bind(code, CODES, "code::" + name,
             [i for i, line in enumerate(driver_text.splitlines(), 1) if line.startswith(f"pub const {name}:")])
    return rows
