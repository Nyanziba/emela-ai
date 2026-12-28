import Emela.Matrix
import Emela.ListPatterns
import Emela.FinitePatterns

open Emela Emela.Matching

def bit (b : Bool) : String := if b then "1" else "0"

def answers {V P : Type} {d : Domain V P} (solver : Solver d) (name : String)
    (showPat : P → String) (arms : List (Arm P)) : IO Unit := do
  let patterns := arms.map fun a => (if a.guarded then "?" else "") ++ showPat a.pat
  let flags := (warnings solver [] arms).map bit
  IO.println <| String.intercalate " " (name :: patterns) ++ "\t" ++
    bit (exhaustive solver arms) ++ String.join flags

def casesFor {V P : Type} {d : Domain V P} (solver : Solver d) (name : String)
    (showPat : P → String) (pats : List P) : IO Unit := do
  let choices : List (Arm P) := pats.flatMap fun p => [⟨p, false⟩, ⟨p, true⟩]
  let mut level := [[]]
  for _ in List.range 4 do
    for seq in level do answers solver name showPat seq
    level := level.flatMap fun seq => choices.map (· :: seq)

def tag {n : Nat} : Option (Fin n) → String
  | none => "*"
  | some x => toString x.val

def tupleTag (p : Matrix.Row [2,2]) : String :=
  let (a,b,_) : Option (Fin 2) × Option (Fin 2) × Unit := p
  tag a ++ tag b

def lengthTag : ListPatterns.Pat → String
  | .wild => "*"
  | .list n rest => (if rest then "R" else "E") ++ toString n

def main : IO Unit := do
  let ts : List (Option (Fin 2)) := [none, some 0, some 1]
  let ps : List (Matrix.Row [2,2]) := ts.flatMap fun a => ts.map fun b => (a,b,())
  casesFor (Matrix.solver [2,2]) "tuple" tupleTag ps
  casesFor ListPatterns.solver "list" lengthTag [.wild, .list 0 false, .list 1 false,
    .list 2 false, .list 3 false, .list 1 true, .list 2 true]
  casesFor (Scalars.opaqueSolver (Fin 256)) "byte" tag [none, some 0, some 1, some 255]
  answers (Scalars.opaqueSolver (Fin 256)) "byte" tag (Scalars.literals 256)
  answers (Scalars.opaqueSolver (Fin 256)) "byte" tag
    (Scalars.literals 256 ++ [Scalars.wildcard _])
  let all := Scalars.literals 256
  let before := all.take 255
  let wild := Scalars.wildcard (Fin 256)
  let last : Arm (Option (Fin 256)) := ⟨some 255, false⟩
  let guarded := { last with guarded := true }
  for arms in [before, before ++ [wild], before ++ [guarded], before ++ [guarded, wild],
      before ++ [⟨some 254, false⟩], all, all ++ [wild], all ++ [last]] do
    answers (FinitePatterns.solver 256) "finite" tag arms
