import Emela.TextExpr
open Emela Source

def token (piece : Piece) : String :=
  let kind := match classify piece.first with
    | .space => "WHITESPACE"
    | .word => if piece.first.isDigit then "INT" else "LOWER_NAME"
    | .comment => if piece.more.head? == some '#' then "DOC_COMMENT" else "COMMENT"
    | .cr | .lf => "NEWLINE_CONT"
    | .op .PLUS => "PLUS"
    | .op .MINUS => "MINUS"
    | .op .STAR => "STAR"
    | .op .SLASH => "SLASH"
    | .op .PERCENT => "PERCENT"
    | _ => "unexpected"
  kind ++ ":" ++ toString (String.ofList piece.chars).utf8ByteSize

def expect (code : Pipeline.Term false) (x y : Int) : IO String := do
  let value := fun i => if i == (1 : Nat) then x else y
  let host : Pipeline.Host false := fun i => .ok (BitVec.ofInt _ (value i))
  let env := fun i => RangeRules.interval (value i) (value i)
  let arr : Folding.Result (List Int) := ([], .ok [19, 23, 29, 31])
  let mut answer := none
  for backend in [Extracted.Backend.js, .wasm, .native] do
    for n in [none, some 4] do
      let (_, result) := IndexExpr.execute backend host env n code arr (fun z => ([], .ok z)) ([], .ok (-1))
      let .ok a := result | throw <| IO.userError "unexpected execution fault"
      if answer.isSome && answer != some a then throw <| IO.userError "backend disagreement"
      answer := some a
  return toString (answer.getD (-5))

def main : IO Unit := do
  let input ← IO.getStdin
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    let raw := line.dropEnd 1 |>.toString
    let s := raw.drop 1 |>.toString
    let cs := (((s.replace "\\t" "\t").replace "\\n" "\n").replace "\\r" "\r").toList
    let some ts := scan cs | IO.println "error"; continue
    unless source ts == cs do throw <| IO.userError "source mismatch"
    let tokens := String.intercalate "," (ts.map token)
    if raw.startsWith "1" then
      let some code := TextExpr.compile false cs | throw <| IO.userError s!"rejected {s}"
      let a ← expect code 3 2
      let b ← expect code (-1) 1
      let c ← expect code 2147483647 3
      IO.println s!"{tokens}\t{a},{b},{c}"
    else
      IO.println tokens
