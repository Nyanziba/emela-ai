import Emela.Structural
open Emela.Structural

def casesFor (nan : Bool) : List (String × Value) :=
  let z := Value.atom false
  let x := Value.atom nan
  let pair := Value.pair z x
  let xs := Value.pair z (.pair x z)
  let tree := Value.pair z (.pair xs (.pair xs z))
  [("float", x), ("tuple", pair), ("list", xs), ("option", tree), ("derived", pair),
   ("generic-option", tree), ("generic-derived", pair), ("int-list", .pair z (.pair z z))]

def render (eq : Bool) : String := if eq then "True False" else "False True"

def main : IO Unit := do
  for name in ["NaN", "0.0", "-0.0", "1.75", "Infinity", "-Infinity"] do
    for (shape, value) in casesFor (name == "NaN") do
      let current := selfEq (shape != "int-list") value
      IO.println s!"{name}/{shape}\t{render current}\t{render (selfEq false value)}"
