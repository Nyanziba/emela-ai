import ExampleProof
import Lean.Data.Json

open DataProof ExampleProof Lean

private def intervals (out : Except Problem (List Span)) : Option Json :=
  out.toOption.map fun ranges => toJson (ranges.map fun (lo, hi) => [lo, hi])

private def count (out : Except Problem (List α)) : Option Json :=
  out.toOption.map fun xs => toJson xs.length

-- Test every distinct successful result, plus one expectation no expression can meet.
private def emit (n : Int) (xs : List Int) (miss : Json)
    (results : List (String × Option Json)) : IO Unit := do
  for expected in (miss :: results.filterMap Prod.snd).eraseDups do
    let passes := fun row : String × Option Json => row.2 == some expected
    let chosen := (chooseUnique results passes).map Prod.fst
    let kept := (results.filter passes).map Prod.fst
    IO.println <| Json.compress <| Json.mkObj [
      ("example", Json.mkObj [("n", toJson n), ("xs", toJson xs), ("expect", expected)]),
      ("choices", toJson kept), ("candidate", toJson chosen), ("tested", toJson results.length)]

def main : IO Unit := do
  let inputs : List (Int × List Int) := [
    (0, []), (0, [1, 1]), (1, []), (1, [0]), (2, [1, 1]),
    (3, [2]), (3, [1, 2, 3, 4]), (4, [-1, 0, 2, 4, 8]),
    (6, [5, 2, 2, 0, 6]), (9, [6, 3, 6])]
  for (n, xs) in inputs do
    let cuts := splitAtCuts n xs
    emit n xs (toJson ([[-1, 0]] : List (List Int))) [
      ("Data.split_at_cuts(n, xs)", intervals cuts),
      ("Data.chunk_ranges(n, List.length(xs))", intervals (chunkRanges n xs.length)),
      ("Data.chunk_ranges(List.length(xs), n)", intervals (chunkRanges xs.length n))]
    emit n xs (toJson (-1 : Int)) [
      ("List.length(Data.split_at_cuts(n, xs))", count cuts),
      ("List.length(Data.chunks(xs, n))", count (chunks xs n)),
      ("List.length(Data.windows(xs, n))", count (windows xs n))]
