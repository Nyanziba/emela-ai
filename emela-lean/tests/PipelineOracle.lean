import Emela.Pipeline

open Emela Emela.Extracted Emela.Pipeline

def ops : List Op := [.PLUS, .MINUS, .STAR, .SLASH, .PERCENT]

def sample (wide : Bool) (id : Nat) : Backend.Word wide :=
  let bits := Backend.width wide
  BitVec.ofNat bits (if id == 0 then 2^(bits-1) - 1 else 7)

def trial (wide : Bool) (a b c : Op) : IO Unit := do
  let typed : String := if wide then "Int64" else "Int"
  let terms : Pratt.Rest (Atom wide) :=
    [(a, .read 1), (b, .literal (BitVec.ofNat _ 3)), (c, .literal (BitVec.ofNat _ 2))]
  let first : Atom wide := .read 0
  let some code := compile first terms
    | throw <| IO.userError "arithmetic chain did not compile"
  let some tree := lower (Pratt.parse first terms).tree
    | throw <| IO.userError "unexpected operator"
  let h : Host wide := fun n => .ok (sample wide n)
  let (trace, .ok expected) := Folding.eval (law wide) (fun n => decode (h n)) tree
    | throw <| IO.userError "invalid source expression"
  unless trace == [0, 1] do throw <| IO.userError "unexpected read order"
  for target in [Extracted.Backend.js, .wasm, .native] do
    let (reads, .ok answer) := observeResult (run target h code)
      | throw <| IO.userError "unexpected target error"
    unless expected == answer && trace == reads do throw <| IO.userError "target disagreement"
  IO.println s!"{typed}\t{spelling a}{spelling b}{spelling c}\t{expected}"

def main : IO Unit := do
  for wide in [false, true] do
    for a in ops do
      for b in ops do
        for c in ops do
          trial wide a b c
