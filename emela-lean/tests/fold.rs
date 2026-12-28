//! Standalone driver. Only the five integer types and Bool are constructed.
//! The file included below is copied byte-for-byte from the pinned compiler.
use std::io;

#[derive(Clone, Copy)]
enum BinOp {
    Add, Sub, Mul, Div, Rem, Eq, Ne, Lt, Le, Gt, Ge, And, Or,
}

#[derive(Clone, Copy, Debug, PartialEq)]
enum OpTy {
    Int, Int64, UInt8, UInt, UInt64, Bool,
}

enum Lit {
    Int(i32), Int64(i64), UInt8(u8), UInt(u32), UInt64(u64), Bool(bool),
}

enum Expr {
    Lit(Lit),
}

include!("fold_body.rs");

fn operand(ty: OpTy, x: &str) -> Expr {
    Expr::Lit(match ty {
        OpTy::Int => Lit::Int(x.parse().unwrap()),
        OpTy::Int64 => Lit::Int64(x.parse().unwrap()),
        OpTy::UInt8 => Lit::UInt8(x.parse().unwrap()),
        OpTy::UInt => Lit::UInt(x.parse().unwrap()),
        OpTy::UInt64 => Lit::UInt64(x.parse().unwrap()),
        OpTy::Bool => Lit::Bool(x.parse().unwrap()),
    })
}

fn render(result: Outcome, expected: OpTy) -> String {
    let lit = match result {
        Outcome::Deopt => return "zero".into(),
        Outcome::Keep => return "keep".into(),
        Outcome::Folded(Expr::Lit(lit)) => lit,
    };
    let (ty, value) = match lit {
        Lit::Int(n) => (OpTy::Int, n.to_string()),
        Lit::Int64(n) => (OpTy::Int64, n.to_string()),
        Lit::UInt8(n) => (OpTy::UInt8, n.to_string()),
        Lit::UInt(n) => (OpTy::UInt, n.to_string()),
        Lit::UInt64(n) => (OpTy::UInt64, n.to_string()),
        Lit::Bool(b) => (OpTy::Bool, if b { "True" } else { "False" }.to_owned()),
    };
    assert_eq!(ty, expected);
    value
}

fn main() {
    use BinOp::*;
    for row in io::stdin().lines() {
        let line = row.unwrap();
        let fields: Vec<_> = line.split('\t').collect();
        let [name, x, y] = fields.as_slice() else { panic!("invalid vector") };
        let ty = match *name {
            "Int" => OpTy::Int,
            "Int64" => OpTy::Int64,
            "UInt8" => OpTy::UInt8,
            "UInt" => OpTy::UInt,
            "UInt64" => OpTy::UInt64,
            "Bool" => OpTy::Bool,
            _ => panic!("unexpected type"),
        };
        let (a, b) = (operand(ty, x), operand(ty, y));
        let answer = |op| fold_binary(op, ty, &a, &b);
        assert!(matches!(answer(And), Outcome::Keep));
        assert!(matches!(answer(Or), Outcome::Keep));
        let values = [Add, Sub, Mul, Div, Rem, Eq, Ne, Lt, Le, Gt, Ge].map(|op| {
            let target = match op {
                Eq | Ne | Lt | Le | Gt | Ge => OpTy::Bool,
                _ => ty,
            };
            render(answer(op), target)
        });
        println!("{line}\t{}", values.join(","));
    }
}
