import ExampleProof
import Lean

open ExampleProof DataProof Lean

def input (n : Int) : Line :=
  if n = -3 then "1\n\n".toList
  else if n = -2 then "null\n".toList
  else if n = -1 then "0\n!\n".toList
  else runRender (fun (k : Nat) => (toString k).toList) (List.range n.toNat)

-- This finite comparison needs decimal integers, null, and two syntax errors.
def decimal (s : Line) : Except String Int :=
  let text := String.ofList s
  if text = "null" then .error "LineDecode"
  else match text.toInt? with
    | none => .error "LineSyntax"
    | some i => .ok i

def observe : Except (Failure String) (List Int) → String
  | .ok row => (toJson row).compress
  | .error (.record (line, code)) => s!"{code} {line}"
  | .error (.grid (.shape h w)) => s!"InvalidShape {h} {w}"
  | .error (.grid (.storage n m)) => s!"WrongLength {n} {m}"
  | .error (.grid (.row r)) => s!"InvalidRow {r}"
  | .error _ => "unexpected"

def main : IO Unit := do
  let dims := (List.range 6).map fun (i : Nat) => (i : Int) - 1
  let shapes := dims.flatMap fun h => dims.map fun w => (h,w)
  for (h,w) in shapes ++ [(46341,46341),(2147483647,0)] do
    for r in dims ++ [2147483646,2147483647] do
      for tick in List.range 20 do
        let n := (tick : Int) - 3
        let result := observe (readRow decimal (input n) h w r)
        if result = "unexpected" then throw (IO.userError "unexpected readRow error")
        IO.println s!"read_row {h} {w} {r} {n}\t{result}"
