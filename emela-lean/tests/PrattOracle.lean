import Emela.Pratt
open Emela.Extracted Emela.Pratt

def shape : Tree String → String
  | .atom x => x
  | .bin x op y => "(" ++ shape x ++ spelling op ++ shape y ++ ")"

def enumerateChains : Nat → Rest String → IO Unit
  | 0, _ => pure ()
  | n+1, prev => do
    for op in infixOps do
      let xs := prev ++ [(op, "x" ++ toString (prev.length + 1))]
      let chain := "x0" ++ String.join (xs.map (fun t => " " ++ spelling t.1 ++ " " ++ t.2))
      let result := parse "x0" xs
      IO.println s!"{chain}\t{shape result.tree}\t{result.error}"
      enumerateChains n xs

def main : IO Unit := enumerateChains 4 []
