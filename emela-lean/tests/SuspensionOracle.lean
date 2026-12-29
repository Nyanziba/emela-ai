import Emela.Suspension
open Emela.Suspension

def leaf (mask bit : Nat) : Tree :=
  if mask.testBit bit then .wrap .stop .empty else .empty

def node (kind : Nat) (l r : Tree) : Tree :=
  let both := Tree.pair l r
  match kind with
  | 0 => .wrap .lambda both
  | 1 => .wrap (.call false) both
  | 2 => .wrap (.call true) both
  | 3 => .wrap (.capture false) both
  | 4 => .wrap (.capture true) both
  | 5 => .wrap .stop both
  | 6 => .wrap .other both
  | _ => both

def main : IO Unit := do
  for i in [0:8] do
    for j in [0:8] do
      for k in [0:8] do
        for mask in [0:16] do
          let l := node j (leaf mask 0) (leaf mask 1)
          let r := node k (leaf mask 2) (leaf mask 3)
          IO.println s!"{i} {j} {k} {mask} {scan (node i l r)}"
