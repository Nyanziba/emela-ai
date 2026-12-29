import DataProof
import Lean.Data.Json

open DataProof Lean

def problemText : Problem → String
  | .invalidSize s => s!"InvalidSize {s}"
  | .invalidLength n => s!"InvalidLength {n}"
  | .mismatch i => s!"LengthMismatch {i}"
  | .invalidRange a b n => s!"InvalidRange {a} {b} {n}"
  | .emptyRange i pos => s!"EmptyRange {i} {pos}"
  | .rangeGap i lo hi => s!"RangeGap {i} {lo} {hi}"
  | .rangeOverlap i exp lo => s!"RangeOverlap {i} {exp} {lo}"
  | .exhausted => "UNREACHABLE"

def emit {α : Type} [ToJson α] (request : String) (result : Except Problem α) : IO Unit := do
  let text := match result with
    | .ok v => (toJson v).compress
    | .error e => problemText e
  if text == "UNREACHABLE" then throw (IO.userError s!"exhausted at {request}")
  IO.println s!"{request}\t{text}"

def emitUnit (request : String) (result : Except Problem Unit) : IO Unit := do
  let text := match result with
    | .ok () => "ok"
    | .error e => problemText e
  if text == "UNREACHABLE" then throw (IO.userError s!"exhausted at {request}")
  IO.println s!"{request}\t{text}"

def tested (n : Nat) : List Int :=
  [-2147483648, -2, -1] ++ (List.range (n+1)).map Int.ofNat ++ [maxInt]


def sequences {α : Type} (symbols : List α) : Nat → List (List α)
  | 0 => [[]]
  | n + 1 => symbols.flatMap fun s => (sequences symbols n).map (s :: ·)

def buckets (xs : List Nat) (f : Nat → Nat) : List (List Nat) :=
  (List.range 4).filterMap fun k =>
    match countBy f xs k with
    | none => none
    | some n => some [k, n.toNat]

def groups (xs : List Nat) : List (List Nat) :=
  (List.range 2).filterMap fun k =>
    match groupBy (fun x => x % 2) xs k with
    | [] => none
    | g => some (k :: g)

def printCase {α : Type} [ToJson α] (key : String) (value : α) : IO Unit :=
  IO.println s!"{key}\t{(toJson value).compress}"

def checkedKey (x : Nat) : Except Nat Nat := if x < 2 then .ok x else .error x

def selection {α : Type} (key : String) (value : Except Nat α) : IO Unit := do
  match value with
  | .ok _ => IO.println s!"{key}\tok"
  | .error x => IO.println s!"{key}\tbad {x}"

def aggregationCases : IO Unit := do
  for n in List.range 6 do
    for xs in sequences [0, 1, 2, 3] n do
      let key := (toJson xs).compress
      selection s!"count_by checked {key}" (runCountBy checkedKey xs 0)
      selection s!"group_by checked {key}" (runGroupBy checkedKey xs 0)
      selection s!"unique_by checked {key}" (runUniqueBy checkedKey xs)
      printCase s!"counts {key}" (buckets xs id)
      printCase s!"count_by {key}" (buckets xs (· % 2))
      printCase s!"group_by {key}" (groups xs)
      printCase s!"unique {key}" (uniqueBy id xs)
      printCase s!"unique_by {key}" (uniqueBy (· % 2) xs)
      let text := String.ofList (runRender (fun (x : Nat) => (toString x).toList) xs)
      printCase s!"JsonLines.encode {key}" text
      printCase s!"JsonLines.to_string {key}" text

inductive ParseIssue where
  | syntaxAt (offset : Nat)
  | wrongType

-- A finite oracle for the selected physical rows. This is not a second JSON parser.
def sampleParse (s : Line) : Except ParseIssue String :=
  match String.ofList s with
  | "0" => .ok "0"
  | "1" => .ok "1"
  | "-2" => .ok "-2"
  | "3\r" => .ok "3"
  | " 4 " => .ok "4"
  | "null" => .ok "null"
  | "true" => .ok "true"
  | "\"猫\"" => .ok "\"猫\""
  | "\"猫\" x" => .error (.syntaxAt 4)
  | "1 2" => .error (.syntaxAt 2)
  | _ => .error (.syntaxAt 0)

def sampleDecode (s : Line) : Except ParseIssue Int := do
  let word ← sampleParse s
  match word.toInt? with
  | some n => return n
  | none => throw .wrongType

def lineAnswer {α : Type} [ToJson α] (key : String) (value : Except (Int × ParseIssue) α) :
    IO Unit := do
  match value with
  | .ok xs => printCase key xs
  | .error (n, .syntaxAt pos) => IO.println s!"{key}\tLineSyntax {n} {pos}"
  | .error (n, .wrongType) => IO.println s!"{key}\tLineDecode {n}"

def readCases : IO Unit := do
  let tokens := ["", "0", "1", "-2", "null", "true", "\"猫\"", "!", "3\r", " 4 ", "\"猫\" x", "1 2"]
  for n in [1, 2, 3] do
    for parts in sequences tokens n do
      let key := (toJson parts).compress
      let text := (String.intercalate "\n" parts).toList
      lineAnswer s!"JsonLines.parse {key}" (runParse sampleParse text)
      lineAnswer s!"JsonLines.decode {key}" (runDecode sampleDecode text)

def main : IO Unit := do
  aggregationCases
  readCases
  for n in List.range 17 do
    let xs := (List.range n).map Int.ofNat
    for w in tested 20 do
      emit s!"chunks {n} {w}" (chunks xs w)
      emit s!"windows {n} {w}" (windows xs w)
    for m in List.range 17 do
      let ys := (List.range m).map fun i => Int.ofNat i + 42
      emit s!"zip_exact {n} {m}" (zipExact xs ys)
    for i in tested (n+2) do
      for j in tested (n+2) do
        emit s!"slice_exact {n} {i} {j}" (sliceExact xs.toArray i j)
  for n in [-2147483648, -1] ++ (List.range 17).map Int.ofNat do
    for w in tested 20 do
      emit s!"chunk_ranges {n} {w}" (chunkRanges n w)
  -- Only a handful of intervals is needed to cross the signed 32-bit boundary.
  for n in [1073741823, 1073741824, 1073741825, 1500000000, maxInt - 1, maxInt] do
    for w in [0, 536870912, 1073741823, 1073741824, 1073741825, 1500000000, maxInt - 1, maxInt] do
      emit s!"chunk_ranges {n} {w}" (chunkRanges n w)
  for n in [-2147483648, -1, 0, 1, 2, 3, 5, maxInt] do
    for k in List.range 4 do
      for cuts in sequences [-2147483648, -1, 0, 1, 2, 4, maxInt - 1, maxInt] k do
        emit s!"split_at_cuts {n} {(toJson cuts).compress}" (splitAtCuts n cuts)
  for n in (List.range 11).map Int.ofNat do
    for w in ((List.range 6).map (· + 1)).map Int.ofNat do
      match chunkRanges n w with
      | .ok spans => emitUnit s!"check_ranges valid {n} {w}" (checkRanges spans n)
      | .error e => throw (IO.userError s!"unexpected chunkRanges error at {n} {w}: {problemText e}")
  let edgeCases : List (String × List Span × Int) := [
    ("neg_len_empty", [], -1),
    ("neg_len_min", [], -2147483648),
    ("neg_len_bad_range", [(-5, -1)], -1),
    ("zero_empty", [], 0),
    ("zero_empty_pair", [(0, 0)], 0),
    ("zero_overshoot", [(0, 1)], 0),
    ("zero_neg_start", [(-1, 0)], 0),
    ("one_empty", [], 1),
    ("one_ok", [(0, 1)], 1),
    ("one_neg_start", [(-1, 1)], 1),
    ("one_overshoot", [(0, 2)], 1),
    ("one_empty_head", [(0, 0), (0, 1)], 1),
    ("one_empty_tail", [(0, 1), (1, 1)], 1),
    ("one_trailing_overlap", [(0, 1), (0, 1)], 1),
    ("one_trailing_overshoot", [(0, 1), (1, 2)], 1),
    ("five_ok_3", [(0, 1), (1, 3), (3, 5)], 5),
    ("five_empty_list", [], 5),
    ("five_leading_gap", [(1, 5)], 5),
    ("five_mid_gap", [(0, 2), (3, 5)], 5),
    ("five_tail_gap", [(0, 2), (2, 4)], 5),
    ("five_overlap_partial", [(0, 3), (2, 5)], 5),
    ("five_overlap_duplicate", [(0, 3), (0, 3)], 5),
    ("five_overlap_contained", [(0, 4), (1, 2), (4, 5)], 5),
    ("five_unsorted", [(2, 5), (0, 2)], 5),
    ("five_empty_mid", [(0, 2), (2, 2), (2, 5)], 5),
    ("five_reversed_first", [(3, 1), (1, 5)], 5),
    ("five_reversed_mid", [(0, 3), (2, 1)], 5),
    ("five_oob_and_gap", [(0, 1), (3, 6)], 5),
    ("five_empty_and_gap", [(0, 1), (3, 3), (3, 5)], 5),
    ("five_neg_mid", [(0, 2), (-1, 5)], 5),
    ("five_overshoot_mid", [(0, 2), (2, 6)], 5),
    ("five_trailing_after_done", [(0, 2), (2, 5), (0, 1)], 5),
    ("five_empty_oob_hi", [(6, 6)], 5),
    ("five_empty_oob_lo", [(-1, -1)], 5),
    ("five_empty_over_overlap", [(0, 3), (2, 2)], 5),
    ("five_idx4_tail_gap", [(0, 1), (1, 2), (2, 3), (3, 4)], 5),
    ("five_idx3_overlap", [(0, 1), (1, 2), (2, 3), (2, 5)], 5),
    ("max_single", [(0, 2147483647)], 2147483647),
    ("max_two", [(0, 1500000000), (1500000000, 2147483647)], 2147483647),
    ("max_gap", [(0, 1500000000), (1500000001, 2147483647)], 2147483647),
    ("max_tail_gap", [(0, 1500000000), (1500000000, 2147483646)], 2147483647),
    ("max_overlap", [(0, 1500000000), (1499999999, 2147483647)], 2147483647),
    ("max_empty_tail", [(0, 2147483647), (2147483647, 2147483647)], 2147483647),
    ("max_overshoot", [(0, 2147483647)], 2147483646),
    ("min_start", [(-2147483648, 0)], 1)
  ]
  for (name, ranges, n) in edgeCases do
    emitUnit s!"check_ranges edge_{name}" (checkRanges ranges n)
