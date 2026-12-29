//! Exercise the structural query only. These test trees are never run as programs.
use emela_core::{Callee, EnumId, Expr, FiberOp, KernelOp, TypeId};

fn fiber(op: KernelOp, args: Vec<Expr>) -> Expr {
    Expr::Fiber {
        op: FiberOp::Kernel(op),
        args,
    }
}

fn leaf(mask: usize, bit: usize) -> Expr {
    if mask & (1 << bit) == 0 {
        Expr::Tuple(vec![])
    } else {
        fiber(KernelOp::Stop, vec![])
    }
}

fn node(kind: usize, left: Expr, right: Expr) -> Expr {
    match kind {
        0 => Expr::Lambda {
            params: vec![],
            ty: TypeId::INT,
            body: Box::new(Expr::Tuple(vec![left, right])),
            suspends: true,
        },
        1 | 2 => Expr::Call {
            callee: Callee::Indirect(Box::new(left)),
            args: vec![right],
            fails: false,
            suspends: kind == 2,
        },
        3 | 4 => fiber(
            KernelOp::Capture {
                exit: EnumId::from_raw(0.into()),
                suspends: kind == 4,
            },
            vec![left, right],
        ),
        5 => fiber(KernelOp::Stop, vec![left, right]),
        6 => Expr::Fiber {
            op: FiberOp::CauseToString,
            args: vec![left, right],
        },
        7 => Expr::Tuple(vec![left, right]),
        _ => unreachable!(),
    }
}

fn main() {
    for i in 0..8 {
        for j in 0..8 {
            for k in 0..8 {
                for mask in 0..16 {
                    let l = node(j, leaf(mask, 0), leaf(mask, 1));
                    let r = node(k, leaf(mask, 2), leaf(mask, 3));
                    let hold = node(i, l, r).may_suspend();
                    println!("{i} {j} {k} {mask} {hold}");
                }
            }
        }
    }
}
