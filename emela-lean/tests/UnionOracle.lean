import Emela.Unions

open Emela.Unions Emela.InferenceRules

def wordsOfLength : Nat → List (List Nat)
  | 0 => [[]]
  | n + 1 => (wordsOfLength n).flatMap fun xs => (List.range 9).map (· :: xs)

def view (rep : Classes) (marks : List Nat) : String :=
  String.join <| (List.range 3).map fun i =>
    toString (rep i) ++ (if restricted rep marks i then "i" else "a") ++
    (if bindable (restricted rep marks i) .Bool then "+" else "-")

def main : IO Unit := do
  for bits in List.range 8 do
    let m := (List.range 3).filter fun i => bits.testBit i
    for len in [1, 2, 3] do
      for digits in wordsOfLength len do
        let ops := digits.map fun d => (d/3, d%3)
        let before := run (fresh m) ops
        let updated := trial (fresh m) ops
        let label := String.join (digits.map toString)
        let (table, marks) := rollback id before.marks
        let (restored, fixed) := rollback id updated.marks
        let result := view before.rep before.marks
        unless result == view updated.rep updated.marks do throw <| IO.userError "commit changed"
        IO.println s!"{bits} {label} {result} {view table marks} {view restored fixed}"
