import Emela.Numerals

open Emela

def renderLiteral (neg : Bool) (ds : List Char) : String :=
  let value := Numerals.read neg ds
  let types : List Width := [.int, .int64, .uint8, .uint, .uint64]
  let flags := types.map (fun ty => if Frontend.fits ty value then "1" else "0")
  (value.map toString).getD "overflow" ++ ":" ++ String.join flags

def main : IO Unit := do
  let input ← IO.getStdin
  repeat
    let raw ← input.getLine
    if raw.isEmpty then break
    let token := raw.dropEnd 1 |>.toString.toList
    let (b, ds) := DigitRules.splitBase token
    if DigitRules.token b ds then
      IO.println (renderLiteral false token ++ " " ++ renderLiteral true token)
    else
      IO.println "reject"
