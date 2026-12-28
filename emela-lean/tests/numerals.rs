//! Compare the public lexer and HIR helpers, and the private range
//! check appended verbatim from emela-types, with reduced type tags.
use emela_resolve::hir::int_literal_value;
use emela_syntax::{SyntaxKind, lex};
use std::io::{self, BufRead};

enum Prim { Int, Int64, UInt8, UInt, UInt64 }
enum Ty { Prim(Prim), Other }

fn render(text: &str) -> String {
    let value = int_literal_value(text).map_or_else(|| "overflow".into(), |x| x.to_string());
    let flags: String = [Prim::Int, Prim::Int64, Prim::UInt8, Prim::UInt, Prim::UInt64]
        .into_iter()
        .map(|ty| if int_literal_fits(text, &Ty::Prim(ty)) { '1' } else { '0' })
        .collect();
    format!("{value}:{flags}")
}

fn main() {
    assert!(int_literal_fits("1", &Ty::Other));
    for line in io::stdin().lock().lines() {
        let src = line.unwrap();
        let out = lex(&src);
        if out.diagnostics.is_empty() && out.tokens.len() == 1 && out.tokens[0].kind == SyntaxKind::INT {
            let token = &src[out.tokens[0].range];
            assert_eq!(token, src);
            let digits = token.replace('_', "");
            println!("{} {}", render(&digits), render(&format!("-{digits}")));
        } else {
            println!("reject");
        }
    }
}
