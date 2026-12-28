import Emela.Folding
import Emela.Entry

/-! Expected arithmetic results come from the mathematical side, not from
the extracted choices. A row is type, first operand, second operand, results. -/
open Emela

def operations : List Arith := [.add, .sub, .mul, .div, .rem]

def render {α : Type} [ToString α] : Fold α → String
  | .literal v => toString v
  | .keep => "zero"
  | .panic => "panic"

def boolText (v : Bool) := if v then "True" else "False"

def rows (ty : String) (values : List Int) (spec : Arith → Int → Int → String) : IO Unit := do
  for x in values do
    for y in values do
      let arith := operations.map (fun op => spec op x y)
      let comparisons := [Cmp.eq, .ne, .lt, .le, .gt, .ge].map
        (fun op => boolText (Arithmetic.comparisonSpec op x y))
      let expected := String.intercalate "," (arith ++ comparisons)
      IO.println s!"{ty}\t{x}\t{y}\t{expected}"

def main (args : List String) : IO Unit := do
  if args == ["uint8"] then
    rows "UInt8" ((List.range 256).map Int.ofNat)
      (fun op x y => render (Unsigned.spec 8 op x.toNat y.toNat))
    return
  if !args.isEmpty then throw <| IO.userError "unexpected arguments"
  for (ty, w) in [("Int", 32), ("Int64", 64)] do
    let top : Int := 2 ^ (w - 1)
    rows ty [-top, -top+1, -7, -1, 0, 1, 2, 3, top-1]
      (fun op x y => render (Arithmetic.signedSpec w op x y))
  for (ty, w) in [("UInt8", 8), ("UInt", 32), ("UInt64", 64)] do
    let top : Int := 2 ^ w
    rows ty [0, 1, 2, 3, top/2, top-2, top-1]
      (fun op x y => render (Unsigned.spec w op x.toNat y.toNat))
