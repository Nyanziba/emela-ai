import GridProof
import Lean.Data.Json

open GridProof Lean

def errorText : GridProof.Error → String
  | .shape h w => s!"InvalidShape {h} {w}"
  | .cell r c => s!"InvalidCell {r} {c}"
  | .row r => s!"InvalidRow {r}"
  | .index i => s!"InvalidIndex {i}"
  | .storage a b => s!"WrongLength {a} {b}"

def emit {α : Type} [ToJson α] (key : String) (result : Except GridProof.Error α) : IO Unit :=
  let value := match result with
    | .ok x => (toJson x).compress
    | .error e => errorText e
  IO.println s!"{key}\t{value}"

def testShape (h w : Int) : IO Unit := do
  emit s!"size {h} {w}" (machineSize h w)
  for i in [-2147483648, -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16,
            17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 2147395599, 2147395600, limit - 1, limit] do
    emit s!"position {h} {w} {i}" (machinePosition h w i)
    emit s!"transpose_index {h} {w} {i}" (machineTranspose h w i)
  let positions := [-2147483648, -1, 0, 1, 2, 3, 4, 5, 46339, 46340, limit - 1, limit]
  for r in positions do
    emit s!"row_range {h} {w} {r}" (machineRow h w r)
    for c in positions do
      emit s!"offset {h} {w} {r} {c}" (machineOffset h w r c)

def main : IO Unit := do
  for h in [-1, 0, 1, 2, 3, 4, 5] do
    for w in [-1, 0, 1, 2, 3, 4, 5] do
      testShape h w
      for n in [0, 1, 2, 4, 6, 9, 12, 20, 25] do
        let xs := ((List.range n).map (fun i => i + 50)).toArray
        for r in [-1, 0, 1, 2, 3, 4, 5] do
          for c in [-1, 0, 1, 2, 3, 4, 5] do
            emit s!"get {n} {h} {w} {r} {c}" (machineGet xs h w r c)
  for (h, w) in [(-2147483648, 0), (limit, 0), (0, limit), (1, limit), (limit, 1),
                 (limit, 2), (2, limit), (46340, 46340), (46341, 46341), (limit, limit)] do
    testShape h w
