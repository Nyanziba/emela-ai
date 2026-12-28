//! Use the public IR range analysis and the private in_bounds function
//! appended verbatim by the test driver.
use emela_core::opt::Rules;
use emela_core::opt::analysis::ranges::{Env, Interval, of_expr};
use emela_core::{BinOp, Expr, Module, OpTy, TypeId};
use std::io::{self, BufRead};

fn parse(s: &str) -> Interval {
    match s {
        "T" => Interval::Top,
        "B" => Interval::Bottom,
        _ => {
            let (lo, hi) = s.split_once(':').unwrap();
            Interval::range(lo.parse().unwrap(), hi.parse().unwrap())
        }
    }
}

fn describe(r: Interval) -> String {
    match r {
        Interval::Bottom => "B".to_string(),
        Interval::Top => "T".to_string(),
        Interval::Range { lo, hi } => format!("{lo}:{hi}"),
    }
}

fn main() {
    assert!(!Rules::default().bounds);
    for input in io::stdin().lock().lines() {
        let input = input.unwrap();
        let mut fields = input.split_whitespace();
        let (ty, id) = match fields.next().unwrap() {
            "32" => (OpTy::Int, TypeId::INT),
            "64" => (OpTy::Int64, TypeId::INT64),
            _ => panic!("unexpected width"),
        };
        let l = parse(fields.next().unwrap());
        let r = parse(fields.next().unwrap());
        assert!(fields.next().is_none());
        let mut module = Module::new();
        let x = module.local("x", id);
        let y = module.local("y", id);
        let mut env = Env::new();
        env.set(x, l);
        env.set(y, r);
        let mut result = vec![input, describe(l.join(r)), describe(l.meet(r))];
        for op in [BinOp::Add, BinOp::Sub, BinOp::Mul, BinOp::Div, BinOp::Rem] {
            let expr = Expr::Binary {
                op,
                ty,
                lhs: Box::new(Expr::Var(x)),
                rhs: Box::new(Expr::Var(y)),
            };
            result.push(describe(of_expr(&module, &expr, &env)));
        }
        for n in [0, 3, 2147483647] {
            result.push(in_bounds(l, n).to_string());
        }
        println!("{}", result.join(" "));
    }
}
