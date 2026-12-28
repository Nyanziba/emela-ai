import Emela.IndexExpr

open Emela Emela.IndexExpr Emela.Extracted Emela.Folding

def observe (result : Result Int) : String :=
  let value := match result.2 with
    | .ok v => toString v
    | .error .zero => "zero"
    | .error (.leaf key) => "panic" ++ toString key
    | .error .compiler => "invalid"
  String.intercalate "," (result.1.map toString ++ [value])

def trial (fault : Nat) (a b : Op) (denom : String) : IO Unit := do
  let xs : Pratt.Rest Raw := [(a, .text denom.toList), (b, .load 2),
    (.PLUS, .text "0x0_0".toList), (.PLUS, .text "0_0".toList)]
  let some code := translate false (.load 1) xs
    | throw <| IO.userError "index expression rejected"
  let arr : Result (List Int) :=
    ([0], if fault == 0 then .error (.leaf 0) else .ok [19, 23, 29, 31])
  let hit : Int → Result Int := fun x =>
    ([3], if fault == 3 then .error (.leaf 3) else .ok x)
  let miss : Result Int := ([4], if fault == 4 then .error (.leaf 4) else .ok (-1))
  let value : Nat → Int := fun n => if n == 1 then 3 else 2
  let host : Pipeline.Host false := fun n =>
    if fault == n then .error (.leaf n) else .ok (BitVec.ofInt _ (value n))
  let env := fun n => RangeRules.interval (value n) (value n)
  let some first := dec false (.load 1) | throw <| IO.userError "bad atom"
  let some atoms := decodeRest false xs | throw <| IO.userError "bad tail"
  let some term := Pipeline.lower (Pratt.parse first atoms).tree | throw <| IO.userError "bad tree"
  let before := eval (Pipeline.law false) (fun i => Pipeline.decode (host i)) term
  let result := observe (Bounds.matchGet arr before hit miss)
  for t in [Extracted.Backend.js, .wasm, .native] do
    for len in [none, some 4] do
      let out := execute t host env len code arr hit miss
      unless result == observe out do throw <| IO.userError "index model disagreement"
  IO.println s!"{fault} {spelling a}{spelling b} {denom} {result}"

def main : IO Unit := do
  let ops : List Op := [.PLUS, .MINUS, .STAR, .SLASH, .PERCENT]
  for a in ops do
    for b in ops do
      trial 9 a b "0b1_0"
  for k in [0, 1, 2, 3] do trial k .MINUS .PLUS "0b1_0"
  trial 4 .PLUS .PLUS "0b1_0"
  trial 9 .SLASH .PLUS "0b0"
  trial 9 .PERCENT .PLUS "0b0"
