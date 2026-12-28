//! Examine every newline tag and span using the actual lexer.
use emela_syntax::{SyntaxFeatures, SyntaxKind, lex_with};
use std::io::{self, BufRead};

fn main() {
    for input in io::stdin().lock().lines() {
        let row = input.unwrap();
        let (flag, encoded) = row.split_once('\t').unwrap();
        let src = encoded.replace("\\n", "\n").replace("\\r", "\r").replace("\\t", "\t");
        let out = lex_with(&src, SyntaxFeatures { ensure: flag == "1" });
        assert!(out.diagnostics.is_empty(), "{src:?} {:?}", out.diagnostics);
        let mut text = String::new();
        let mut mask = String::new();
        for tok in out.tokens {
            let part = &src[tok.range];
            text.push_str(part);
            match tok.kind {
                SyntaxKind::NEWLINE | SyntaxKind::NEWLINE_CONT => {
                    assert!(matches!(part, "\n" | "\r\n"));
                    mask.push(if tok.kind == SyntaxKind::NEWLINE_CONT { '1' } else { '0' });
                }
                SyntaxKind::COMMENT | SyntaxKind::DOC_COMMENT => {
                    assert!(!part.contains(['\r', '\n']));
                    assert_eq!(part.starts_with("##"), tok.kind == SyntaxKind::DOC_COMMENT);
                }
                _ => {}
            }
        }
        assert_eq!(text, src);
        assert_eq!(mask.len(), src.matches('\n').count());
        println!("{row}\t{mask}");
    }
}
