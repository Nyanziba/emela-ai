//! Exercise the actual public induction analysis on a one-variable Core loop.
use emela_core::opt::analysis::{Fact, ranges::inductions};
use emela_core::{BinOp, Expr, Lit, Module, OpTy, TypeId};
use std::io::{self, BufRead};

fn main() {
    for input in io::stdin().lock().lines() {
        let line = input.unwrap();
        let mut fields = line.split_whitespace();
        let (ty, id) = match fields.next().unwrap() {
            "32" => (OpTy::Int, TypeId::INT),
            "64" => (OpTy::Int64, TypeId::INT64),
            _ => panic!("unexpected width"),
        };
        let lit = |n: &str| {
            Expr::Lit(match ty {
                OpTy::Int => Lit::Int(n.parse().unwrap()),
                OpTy::Int64 => Lit::Int64(n.parse().unwrap()),
                _ => unreachable!(),
            })
        };
        let start = lit(fields.next().unwrap());
        let bound = lit(fields.next().unwrap());
        let step = lit(fields.next().unwrap());
        let op = match fields.next().unwrap() {
            "lt" => BinOp::Lt,
            "le" => BinOp::Le,
            "gt" => BinOp::Gt,
            "ge" => BinOp::Ge,
            "eq" => BinOp::Eq,
            "ne" => BinOp::Ne,
            _ => panic!("unexpected comparison"),
        };
        let left = fields.next().unwrap().parse::<bool>().unwrap();
        let truth = fields.next().unwrap().parse::<bool>().unwrap();
        assert!(fields.next().is_none());
        let mut module = Module::new();
        let i = module.local("i", id);
        let binary = |op, lhs, rhs| Expr::Binary {
            op,
            ty,
            lhs: Box::new(lhs),
            rhs: Box::new(rhs),
        };
        let cond = if left {
            binary(op, Expr::Var(i), bound)
        } else {
            binary(op, bound, Expr::Var(i))
        };
        let recur = Expr::Recur(vec![binary(BinOp::Add, Expr::Var(i), step)]);
        let done = Expr::Var(i);
        let (then, else_) = if truth { (recur, done) } else { (done, recur) };
        let body = Expr::Loop {
            vars: vec![i],
            inits: vec![start],
            body: Box::new(Expr::If {
                cond: Box::new(cond),
                then: Box::new(then),
                else_: Box::new(else_),
            }),
        };
        let f = module.declare("loop_counter", false);
        module.define(f, Vec::new(), id, body);
        let Fact::Known(found) = inductions(&module, f) else {
            panic!("unknown analysis");
        };
        assert!(found.len() <= 1 && found.iter().all(|ind| ind.var == i));
        let steps = found.first().and_then(|ind| ind.iterations);
        println!(
            "{} {}",
            line,
            steps.map_or_else(|| "-".to_owned(), |n| n.to_string())
        );
    }
}
