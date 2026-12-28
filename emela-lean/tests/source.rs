//! The opening parenthesis ensures that line breaks are continuations.
//! The corpus contains only trivia, arithmetic symbols, lowercase names
//! and whole valid numerals, plus invalid whitespace and unrelated scalars.
use emela_syntax::{SyntaxKind, lex};
use std::io::{self, BufRead};

fn main() {
    for row in io::stdin().lock().lines() {
        let row = row.unwrap();
        let src = format!("({}", &row[1..])
            .replace("\\n", "\n")
            .replace("\\r", "\r")
            .replace("\\t", "\t");
        let lexed = lex(&src);
        if !lexed.diagnostics.is_empty() {
            println!("error");
            continue;
        }
        let mut ts = lexed.tokens.into_iter();
        let first = ts.next().unwrap();
        assert_eq!(first.kind, SyntaxKind::L_PAREN);
        let mut next = 1;
        let mut tokens = Vec::new();
        for tok in ts {
            assert_eq!(u32::from(tok.range.start()) as usize, next);
            let text = &src[tok.range];
            next += text.len();
            tokens.push(format!("{:?}:{}", tok.kind, text.len()));
        }
        assert_eq!(next, src.len());
        println!("{}", tokens.join(","));
    }
}
