//! The rustc driver links emela-types. Inputs contain arm descriptions only.
use emela_types::{Arm, CtorTable, Lit, Pat, TyShape, VariantShape, WITNESS_LIMIT, check_match};
use std::io::{self, BufRead};

struct Table;

impl CtorTable for Table {
    type Ty = &'static str;

    fn shape(&self, ty: &&'static str) -> TyShape<Self::Ty> {
        match *ty {
            "byte" => TyShape::Opaque,
            "list" => TyShape::List("tag"),
            "tuple" => TyShape::Tuple(vec!["tag", "tag"]),
            "large" | "tag" | "finite" | "hidden" => {
                let n = match *ty {
                    "large" => 80,
                    "finite" => 256,
                    "hidden" => 5,
                    _ => 2,
                };
                TyShape::Enum(
                    (0..n)
                        .map(|i| VariantShape {
                            name: format!("V{i}").into(),
                            fields: vec![],
                            hidden: *ty == "hidden" && i > 0,
                        })
                        .collect(),
                )
            }
            _ => panic!("unknown type"),
        }
    }
}

fn pattern(ty: &str, p: &str) -> Pat {
    if p == "*" {
        return Pat::Wild;
    }
    match ty {
        "tuple" => Pat::Tuple(
            p.chars()
                .map(|c| {
                    if c == '*' {
                        Pat::Wild
                    } else {
                        Pat::variant(c.to_digit(10).unwrap() as usize, vec![])
                    }
                })
                .collect(),
        ),
        "finite" => Pat::variant(p.parse().unwrap(), vec![]),
        "byte" => Pat::Lit(Lit::Int(p.parse().unwrap())),
        "list" => Pat::List {
            prefix: vec![Pat::Wild; p[1..].parse().unwrap()],
            rest: p.starts_with('R'),
        },
        _ => panic!("invalid pattern"),
    }
}

fn main() {
    assert_eq!(WITNESS_LIMIT, 64);
    let one = Arm {
        pat: Pat::variant(0, vec![]),
        guarded: false,
    };
    let missing = check_match(&Table, &"large", &[one]).missing;
    assert_eq!(missing.len(), 64);
    let seen = Arm { pat: Pat::variant(0, vec![]), guarded: false };
    let hidden = check_match(&Table, &"hidden", &[seen]);
    assert!(!hidden.is_exhaustive());
    assert_eq!(hidden.missing.iter().map(ToString::to_string).collect::<Vec<_>>(), ["_"]);
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let mut data = line.split_whitespace();
        let ty = match data.next().unwrap() {
            "tuple" => "tuple",
            "list" => "list",
            "byte" => "byte",
            "finite" => "finite",
            _ => unreachable!(),
        };
        let arms: Vec<_> = data
            .map(|s| Arm {
                guarded: s.starts_with('?'),
                pat: pattern(ty, s.trim_start_matches('?')),
            })
            .collect();
        let check = check_match(&Table, &ty, &arms);
        let mut flags = vec!['0'; arms.len()];
        for i in &check.redundant {
            flags[*i] = '1';
        }
        println!(
            "{line}\t{}{}",
            u8::from(check.is_exhaustive()),
            flags.iter().collect::<String>()
        );
    }
}
