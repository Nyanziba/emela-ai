import Emela.Counters

open Emela Emela.RangeRules

def tag : Cmp → String
  | .lt => "lt"
  | .le => "le"
  | .gt => "gt"
  | .ge => "ge"
  | .eq => "eq"
  | .ne => "ne"

def triples (wide : Bool) : List (Int × Int × Int) := Id.run do
  let q : Int := 2 ^ (Backend.width wide - 1)
  let mut cases := [(-q, q-1, 1), (q-1, -q, -1), (-q, -q, -1), (q-1, q-1, 1),
    (q-2, q-1, 2), (-q+1, -q, -2), (0, -q, -q), (-q, 0, q-1)]
  for x in [-3, -1, 0, 1, 3] do
    for b in [-3, -1, 0, 1, 3] do
      for s in [-3, -1, 0, 1, 2] do
        cases := (x, b, s) :: cases
  return cases

def main : IO Unit := do
  for wide in [false, true] do
    for (x, b, s) in triples wide do
      for op in [Cmp.lt, .le, .gt, .ge, .eq, .ne] do
        for left in [true, false] do
          for truth in [true, false] do
            let steps := count (Ranges.kind wide) x b s (normalize left truth op)
            let answer := (steps.map toString).getD "-"
            IO.println s!"{Backend.width wide} {x} {b} {s} {tag op} {left} {truth} {answer}"
