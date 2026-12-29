import Emela.Shared
open Emela.Shared

def graph (shape nan i : Nat) : Cell :=
  if i < 2 then .leaf (i == nan)
  else
    match shape with
    | 0 => .pair (i - 1) (i - 1)
    | 1 => .pair (i - 1) (i - 2)
    | 2 => .pair (i - 2) (i - 1)
    | 3 => .pair (i - 1) 0
    | _ => .pair 0 (i - 1)

def main : IO Unit := do
  for depth in [0, 1, 2, 3, 4, 6, 7, 8, 9, 15, 16, 17, 31, 48] do
    for shape in [0:5] do
      for nan in [0:3] do
        for floats in [true, false] do
          let some (value, count) :=
            visit (graph shape nan) floats (16 * depth + 1) [depth + 1] [] 0
            | throw (IO.userError "too many visits")
          IO.println s!"{depth} {shape} {nan} {floats} {value} {count}"
