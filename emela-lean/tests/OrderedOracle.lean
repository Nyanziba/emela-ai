import Emela.OrderedPredicates
open Emela.Checker Emela.OrderedPredicates

def sample : Tree Nat := .node (.node .empty 1 .empty) 2 (.node .empty 3 .empty)

def main : IO Unit := do
  for neutral in [anyNeutral, allNeutral, anyNeutral, allNeutral] do
    for tree in [.empty, sample] do
      for stop in List.range 5 do
        for fault in List.range 5 do
          let f := fun key => if key == fault then none
                   else some (if key == stop then !neutral else neutral)
          let (visits, answer) := walk neutral f tree
          for key in visits do IO.println s!"visit {key}"
          IO.println ("result " ++ ((answer.map toString).getD "failure"))
