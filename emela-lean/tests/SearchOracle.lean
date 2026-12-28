import Emela.SearchRun

open Emela Emela.Search Emela.BinarySearch

/-- Below, equal, above. Swapping the boundaries gives a deliberately
unsorted example with a high prefix followed by smaller elements. -/
def view (c e i : Int) : Ordering :=
  if c ≤ e then
    if i < c then .lt else if i < e then .eq else .gt
  else
    if i < e then .gt else if i < c then .lt else .eq

def render : Option Int → String
  | some i => s!"Some({i})"
  | none => "None"

def examine (n c e : Int) : IO Unit := do
  let v := view c e
  let p := before n v
  let some old := bisect Extracted.midpoint p 31 0 n
    | throw (IO.userError "no insertion result")
  let some fixed := bisect candidate p 31 0 n
    | throw (IO.userError "candidate did not terminate")
  let some a := binary Extracted.midpoint n v
    | throw (IO.userError "no membership result")
  let some b := binary candidate n v
    | throw (IO.userError "no candidate membership result")
  for target in [Extracted.Backend.js, .wasm, .native] do
    if SearchRun.run target (SearchRun.less target n.toNat v) (SearchRun.budget n.toNat) 0 n != some old ||
       SearchRun.find target n.toNat v != some a then
      throw (IO.userError "target projection disagrees")
  IO.println s!"{n},{c},{e},{old},{fixed},{render a},{render b}"

def main : IO Unit := do
  for n in ([0, 1, 2, 3, 1073741823, 1073741824, 1073741825, 1073741826, 1073741827,
             1431655765, 1431655766, 1500000000, 2147483646, 2147483647] : List Int) do
    let some cap := bisect Extracted.midpoint (zerosBeforeOne n) 31 0 n
      | throw (IO.userError "missing upper limit")
    let cuts := [0, n / 2, max 0 (cap-1), cap, min n (cap+1), max 0 (n-1), n]
    for c in cuts.eraseDups do
      for e in [c, min n (c+1), n].eraseDups do
        examine n c e
    if n ≥ 2 then
      examine n n (n/2)
    if n ≥ 3 then
      examine n (n-1) 1
