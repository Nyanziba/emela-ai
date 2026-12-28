import Emela.Bounds

open Emela Emela.RangeRules

def showRange : Interval → String
  | .top => "T"
  | .bottom => "B"
  | .range lo hi => s!"{lo}:{hi}"

def samples (wide : Bool) : List Interval := Id.run do
  let q : Int := 2 ^ (Backend.width wide - 1)
  let mut result : List Interval := [.top, .bottom, interval (-q) (-q), interval (-q) 0,
    interval (q-1) (q-1), interval (q-2) (q-1), interval (-q) (q-1), interval 0 (q-1)]
  for x in List.range 7 do
    for y in List.range 7 do
      if x ≤ y then result := result ++ [interval ((x : Int)-3) ((y : Int)-3)]
  return result

def main : IO Unit := do
  for wide in [false, true] do
    let w := Ranges.kind wide
    for l in samples wide do
      for r in samples wide do
        let results := [Arith.add, .sub, .mul, .div, .rem].map (fun op => transfer w op l r)
        let values := (RangeRules.join l r :: meet l r :: results).map showRange
        let checks := [0, 3, 2147483647].map (fun n => toString (inBounds n l))
        IO.println <| String.intercalate " " ([toString (Backend.width wide), showRange l,
          showRange r] ++ values ++ checks)
