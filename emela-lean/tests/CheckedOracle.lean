import Emela.CheckedIndex

open Emela

def display : Option Int → String
  | some x => s!"Some({x})"
  | none => "None"

def report (ty : String) (w : Width) (x y : Int) : IO Unit := do
  let plus := Checked.contract w .add x y
  let minus := Checked.contract w .sub x y
  for target in [Extracted.Backend.js, .native, .wasm] do
    unless Checked.checked target w .add x y == plus && Checked.checked target w .sub x y == minus do
      throw <| IO.userError "checked model disagrees with contract"
  IO.println s!"{ty}\t{x}\t{y}\t{display plus},{display minus}"

def midpoints : IO Unit := do
  for hi in [1, 2, 1073741823, 1073741824, 1073741825, 1500000000, (2147483647 : Int)] do
    for lo in [0, hi / 2, hi - 1].eraseDups do
      let value := some ((lo + hi) / 2)
      for target in [Extracted.Backend.js, .native, .wasm] do
        unless CheckedIndex.safeMid target lo hi == value do
          throw <| IO.userError "incorrect midpoint"
      let sum := Checked.contract .int .add lo hi
      IO.println s!"{lo}\t{hi}\t{display sum},{display value}"

def main (args : List String) : IO Unit := do
  if args == ["midpoints"] then return ← midpoints
  for (ty, w) in [("Int", Width.int), ("Int64", .int64), ("UInt", .uint), ("UInt64", .uint64)] do
    let (lo, hi) := Frontend.bounds w
    let values := if lo < 0 then [lo, lo+1, lo/2, -2, -1, 0, 1, 2, hi/2, hi-1, hi]
                  else [0, 1, 2, hi/2, hi/2+1, hi-1, hi]
    for x in values do
      for y in values do
        report ty w x y
  for i in List.range 256 do
    for j in List.range 256 do
      report "UInt8" .uint8 i j
