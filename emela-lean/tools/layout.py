"""Translate the finite tables used by lexer::continuation in code mode."""
import re

from extract import EMELA, SPEC, OPS, compact, function, only, parse, require

BREAKS = "crates/emela-syntax/src/lexer/continuation.rs"
KINDS = "crates/emela-syntax/src/syntax_kind.rs"
TAGS = {"ELSE_KW": "otherwise", "INSTEAD_KW": "insteadKw", "THIN_ARROW": "arrow", "DOT": "dot",
        "ESCAPE_KW": "escapeKw", "PIPE": "bar", "TYPE_NAME": "typeName", "UPPER_NAME": "upper",
        "L_PAREN": "round", "L_BRACK": "square", "L_BRACE": "brace", "INTERP_START": "interp"}
STATES = {"Outside": "out", "BeforeItem": "before", "AfterItem": "done", "AfterDot": "dot"}


def tag(raw):
    return ".op ." + raw if raw in OPS else "." + TAGS[raw]


def alternatives(expr):
    return " | ".join(tag(k) for k in expr.strip().split(" | "))


def transitions(code):
    arms = only(r"match \(self, token.kind\) \{(.+?)\n        \}", code, "error set")[1]
    rows = []
    for line in arms.strip().splitlines():
        pat, rhs = parse(r"(.*) => ErrorSet::(\w+),", compact(line), "error transition").groups()
        if pat == r'(_, LOWER_NAME) if &src[token.range] == "fails"':
            inputs = ["_, .fails"]
        elif pat == "_":
            inputs = ["_, _"]
        else:
            phase, kind = parse(r"\(([^,]+), ([A-Z_]+)\)", pat, "phase pattern").groups()
            inputs = ["." + STATES[parse(r"ErrorSet::(\w+)", s, "phase")[1]] + ", " + tag(kind)
                      for s in phase.split(" | ")]
        rows += [f"  | {lhs} => .{STATES[rhs]}" for lhs in inputs]
    return "def advance : Phase → Token → Phase\n" + "\n".join(rows)


def position(code):
    """Extract the cache comparison and offset, guarding the surrounding control flow."""
    body = function(code.replace("pub(super) fn mark_continuations", "fn mark_continuations"),
                    "mark_continuations")
    op = only(r"if next (<=|<) i \{", body, "cache guard")[1]
    offset = only(r"next = i \+ ([01]) \+ skipped.count\(\);", body, "cache offset")[1]
    push = only(r"([A-Z_]+(?: \| [A-Z_]+)*) => stack.push\(kind\)", body, "opening bracket")[1]
    bracket = only(r"NEWLINE if matches!\(stack.last\(\), Some\((.*?)\)\)", body, "bracket rule")[1]
    require(body == compact(f"""
        use SyntaxKind::*; let mut stack = Vec::new(); let mut error_set = ErrorSet::Outside;
        let mut next = 0;
        for i in 0..tokens.len() {{
            let kind = tokens[i].kind;
            if !kind.is_trivia() && kind != NEWLINE {{ error_set = error_set.next(src, tokens[i]); }}
            match kind {{
                {push} => stack.push(kind),
                R_PAREN | R_BRACK | R_BRACE | INTERP_END => {{ stack.pop(); }}
                NEWLINE if matches!(stack.last(), Some({bracket})) => {{ tokens[i].kind = NEWLINE_CONT; }}
                NEWLINE => {{
                    if next {op} i {{
                        let skipped = tokens[i + 1..].iter().take_while(|t| is_skipped(t.kind));
                        next = i + {offset} + skipped.count();
                    }}
                    let line = &tokens[next..];
                    let first = line.first().map(|t| t.kind);
                    let continues = first.is_some_and(starts_continuation)
                        || starts_postfix_match(line) || starts_instead_block(src, line) || starts_clause(src, line)
                        || (error_set == ErrorSet::AfterItem && first == Some(PIPE));
                    if continues {{ tokens[i].kind = NEWLINE_CONT; }} else {{ error_set = ErrorSet::Outside; }}
                }}
                _ => {{}}
            }}
        }}
    """), "cached continuation scan changed")
    cond = "≤" if op == "<=" else "<"
    return ("def position (i next skipped : Nat) : Nat :=\n"
            f"  if next {cond} i then i + {offset} + skipped else next")


def generate():
    code = (EMELA / BREAKS).read_text()
    rule = parse(r"use SyntaxKind::\*; matches!\( kind, (.*?) \)",
                 function(code, "starts_continuation"), "continuation tokens")[1]
    bracket = only(r"NEWLINE if matches!\(stack.last\(\), Some\((.*?)\)\)", code, "bracket rule")[1]
    push = only(r"^ +([A-Z_ |]+) => stack.push\(kind\)", code, "opening bracket")[1]
    clause = parse(
        r'use SyntaxKind::\*; line.first\(\) .is_some_and\(\|t\| t.kind == LOWER_NAME && '
        r'matches!\(&src\[t.range\], "fails" \| "uses"\)\) && '
        r'matches!\(second_on_line\(line\), Some\((.*?)\)\)',
        function(code, "starts_clause"), "clause")[1]
    require(function(code, "is_skipped") == "kind.is_trivia() || kind == SyntaxKind::NEWLINE" and
            function(code, "second_on_line") == "let mut rest = line.iter().skip(1).map(|t| t.kind); "
            "rest.find(|kind| !kind.is_trivia())", "line scan changed")
    require(function(code, "starts_postfix_match") ==
            "let mut kinds = line.iter().map(|t| t.kind); kinds.next() == Some(SyntaxKind::MATCH_KW) && "
            "kinds.find(|&kind| !is_skipped(kind)) == Some(SyntaxKind::L_BRACE)" and
            function(code, "starts_instead_block") ==
            'line.first() .is_some_and(|t| t.kind == SyntaxKind::LOWER_NAME && &src[t.range] == "instead") '
            "&& second_on_line(line) == Some(SyntaxKind::L_BRACE)", "contextual continuation changed")
    require("Self::WHITESPACE | Self::NEWLINE_CONT | Self::COMMENT | Self::DOC_COMMENT" in
            compact((EMELA / KINDS).read_text()), "new trivia")
    require("type_ref = [ module_path \".\" ] type_name" in compact((SPEC / "spec/grammar.md").read_text()),
            "review type_ref grammar")
    return f"""import Emela.Extracted

/- Generated by tools/layout.py. Lexical tokens with equal roles for
   continuation have been combined, including the four closing tokens. -/
namespace Emela.LayoutRules

inductive Token where
  | op (symbol : Extracted.Op)
  | fails | uses | typeName | upper | dot | bar | insteadName | insteadKw
  | matchKw | escapeKw | otherwise | arrow | round | square | brace | interp
  | close | trivia | newline | other
  deriving DecidableEq, Repr

inductive Phase where
  | out | before | done | dot
  deriving DecidableEq, Repr

{transitions(code)}

{position(code)}

def direct : Token → Bool
  | {alternatives(rule)} => true
  | _ => false

def pushes : Token → Bool
  | {alternatives(push)} => true
  | _ => false

def inside : Token → Bool
  | {alternatives(bracket)} => true
  | _ => false

def setHead : Token → Bool
  | {alternatives(clause)} => true
  | _ => false

end Emela.LayoutRules
"""
