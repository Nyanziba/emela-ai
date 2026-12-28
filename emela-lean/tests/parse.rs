//! Inspect the public syntax tree returned by the actual emela-syntax crate.
use emela_syntax::{DiagnosticCode, SyntaxKind, SyntaxNode, parse};
use std::io;

fn shape(n: SyntaxNode) -> String {
    if n.kind() != SyntaxKind::BIN_EXPR {
        return n.text().to_string().trim().to_owned();
    }
    let mut children = n.children();
    let left = shape(children.next().unwrap());
    let right = shape(children.next().unwrap());
    assert!(children.next().is_none());
    let operator: String = n.children_with_tokens()
        .filter_map(|x| x.into_token())
        .map(|t| t.text().trim().to_owned())
        .collect();
    format!("({left}{operator}{right})")
}

fn main() {
    for line in io::stdin().lines() {
        let chain = line.unwrap();
        let src = format!("fn example() {{ {chain} }}\n");
        let parsed = parse(&src);
        let root = parsed.syntax();
        assert_eq!(root.text().to_string(), src);
        for d in parsed.diagnostics() {
            assert_eq!(d.code, DiagnosticCode::ChainedComparison, "{chain}");
        }
        let expr = root.descendants().find(|n| n.kind() == SyntaxKind::BIN_EXPR).unwrap();
        println!("{chain}\t{}\t{}", shape(expr), !parsed.diagnostics().is_empty());
    }
}
