//! Public emela-types API only. Recreate the context per primitive probe
//! to keep one successful binding from affecting the next observation.
use emela_types::{InferCtx, Ty};
use std::io::{self, BufRead};

fn observe(mask: u8, ops: &str, fail: bool) -> String {
    let mut out = String::new();
    for probe in 0..3 {
        let mut c = InferCtx::new();
        let vars: Vec<Ty> = (0..3)
            .map(|i| if mask & (1 << i) == 0 { c.new_var() } else { c.new_int_var() })
            .collect();
        let mut lhs = Vec::new();
        let mut rhs = Vec::new();
        for d in ops.bytes() {
            let j = usize::from(d - b'0');
            lhs.push(vars[j / 3].clone());
            rhs.push(vars[j % 3].clone());
        }
        lhs.push(Ty::BOOL);
        rhs.push(if fail { Ty::STRING } else { Ty::BOOL });
        let result = c.unify(&Ty::tuple(lhs), &Ty::tuple(rhs));
        assert_eq!(result.is_err(), fail);
        let value = c.resolve(&vars[probe]);
        let rep = vars.iter().position(|t| *t == value).unwrap();
        let Ty::Var(v) = vars[probe] else { panic!("invalid variable") };
        out.push(char::from(b'0' + rep as u8));
        out.push(if c.is_int_var(v) { 'i' } else { 'a' });
        out.push(if c.unify(&vars[probe], &Ty::BOOL).is_ok() { '+' } else { '-' });
    }
    out
}

fn main() {
    for line in io::stdin().lock().lines() {
        let row = line.unwrap();
        let (raw, ops) = row.split_once(' ').unwrap();
        let mask = raw.parse::<u8>().unwrap();
        println!("{row} {} {}", observe(mask, ops, false), observe(mask, ops, true));
    }
}
