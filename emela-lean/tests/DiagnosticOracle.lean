import Emela.ManifestCheck
open Emela DiagnosticRules

def deps (mask : Nat) : List String :=
  [("a", 0), ("b", 1), ("c", 2), ("d", 3)].filterMap fun (name, bit) =>
    if mask.testBit bit then some ("github.com/acme/" ++ name) else none

def main : IO Unit := do
  for (code, warn) in bindings do
    let severity := match warn with
      | some true => "warning"
      | some false => "error"
      | none => "constant"
    let tag := if DiagnosticCodes.warning code then "W" else "E"
    IO.println s!"{tag}{code % 10000} {severity}"
  for a in List.range 16 do
    for b in List.range 16 do
      let d := deps a
      let e := deps b
      let key := (overlap d e).getD "-"
      let result := ManifestCheck.check d e
      let expected := if a &&& b == 0 then ManifestCheck.Answer.next else .error (some expectedCollision)
      unless result == expected do throw <| IO.userError "collision result"
      let label := match result with
        | .error (some code) => s!"E{code}"
        | _ => "-"
      IO.println s!"{a} {b} {key} {label}"
