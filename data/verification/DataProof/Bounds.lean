import DataProof.Extracted

namespace DataProof

abbrev maxInt : Int := 2147483647

/-- Only the model has a fuel error. The range proof rules it out. -/
inductive Problem where
  | invalidSize (n : Int)
  | invalidLength (n : Int)
  | invalidRange (lo hi n : Int)
  | emptyRange (index pos : Int)
  | rangeGap (index lo hi : Int)
  | rangeOverlap (index expected lo : Int)
  | mismatch (index : Int)
  | exhausted
  deriving Repr, DecidableEq

theorem wrap_exact (x : Int) (lo : -2147483648 ≤ x) (hi : x ≤ maxInt) :
    wrap x = x := by
  unfold wrap
  unfold maxInt at hi
  apply Int.bmod_eq_of_le_mul_two <;> omega

theorem lead_exact (size : Int) (pos : 0 < size) (cap : size ≤ maxInt) :
    lead size = size - 1 := by
  unfold lead
  apply wrap_exact <;> omega

theorem endpoint_exact (start n size : Int) (lo : 0 ≤ start) (hi : start ≤ n)
    (cap : n ≤ maxInt) (pos : 0 < size) :
    endpoint start n size = min (start + size) n := by
  unfold endpoint
  rw [wrap_exact (n - start) (by omega) (by omega)]
  split
  · rw [wrap_exact (start + size) (by omega) (by omega)]
    omega
  · omega

theorem endpoint_progress (start n size : Int) (lo : 0 ≤ start) (hi : start < n)
    (cap : n ≤ maxInt) (pos : 0 < size) :
    start < endpoint start n size ∧ endpoint start n size ≤ n ∧
    endpoint start n size - start = min size (n - start) := by
  rw [endpoint_exact start n size lo (by omega) cap pos]
  omega

/-- Clamping after machine addition would already be too late. -/
theorem unsafe_addition :
    min (wrap (1500000000 + 1500000000)) maxInt = -1294967296 ∧
    endpoint 1500000000 maxInt 1500000000 = maxInt := by decide

abbrev Span := Int × Int

def rangesRev (n size start : Int) (acc : List Span) (fuel : Nat) : Except Problem (List Span) :=
  if active start n then
    match fuel with
    | 0 => .error .exhausted
    | k + 1 =>
      let stop := endpoint start n size
      rangesRev n size stop ((start, stop) :: acc) k
  else .ok acc.reverse

def chunkRanges (n size : Int) : Except Problem (List Span) :=
  if badSize size then .error (.invalidSize size)
  else if badLength n then .error (.invalidLength n)
  else rangesRev n size 0 [] n.toNat

/-- A contiguous partition starting at start, ending at n, and using maximal widths. -/
def Tiling (n size : Int) : Int → List Span → Prop
  | start, [] => start = n
  | start, (a, b) :: rest =>
    a = start ∧ a < b ∧ b = min (a + size) n ∧ Tiling n size b rest

theorem rangesRev_spec (n size : Int) (cap : n ≤ maxInt) (pos : 0 < size)
    (fuel : Nat) (start : Int) (lo : 0 ≤ start) (hi : start ≤ n) (enough : n - start ≤ fuel)
    (acc : List Span) :
    ∃ spans, rangesRev n size start acc fuel = .ok (acc.reverse ++ spans) ∧
      Tiling n size start spans := by
  induction fuel generalizing start acc with
  | zero =>
    have h : start = n := by omega
    exact ⟨[], by simp [rangesRev, active, h], by simpa [Tiling] using h⟩
  | succ k ih =>
    by_cases more : start < n
    · obtain ⟨left, right, _⟩ := endpoint_progress start n size lo more cap pos
      obtain ⟨tail, run, tiles⟩ := ih (endpoint start n size) (by omega) right
        (by omega) ((start, endpoint start n size) :: acc)
      refine ⟨(start, endpoint start n size) :: tail, ?_, ?_⟩
      · rw [rangesRev, ite_eq_left (by simpa [active] using more)]
        simpa using run
      · exact ⟨rfl, left, endpoint_exact start n size lo hi cap pos, tiles⟩
    · exact ⟨[], by simp [rangesRev, active, more], by simp [Tiling]; omega⟩

theorem ranges_correct (n size : Int) (lo : 0 ≤ n) (cap : n ≤ maxInt) (pos : 0 < size) :
    ∃ spans, chunkRanges n size = .ok spans ∧ Tiling n size 0 spans := by
  have h := rangesRev_spec n size cap pos n.toNat 0 (by omega) lo (by omega) []
  simpa [chunkRanges, badSize, badLength, Int.not_le.mpr pos, Int.not_lt.mpr lo] using h

theorem ranges_bad_size (n size : Int) (h : size ≤ 0) :
    chunkRanges n size = .error (.invalidSize size) := by
  simp [chunkRanges, badSize, h]

theorem ranges_bad_length (n size : Int) (h : n < 0) (pos : 0 < size) :
    chunkRanges n size = .error (.invalidLength n) := by
  simp [chunkRanges, badSize, badLength, h, Int.not_le.mpr pos]

def hits (i : Int) (xs : List Span) : Nat :=
  (xs.filter fun ab => decide (ab.1 ≤ i ∧ i < ab.2)).length

theorem tiling_hits (n size start i : Int) (xs : List Span) (tiles : Tiling n size start xs) :
    hits i xs = if start ≤ i ∧ i < n then 1 else 0 := by
  induction xs generalizing start with
  | nil =>
    have h : start = n := tiles
    simp [hits, h]
  | cons ab rest ih =>
    obtain ⟨a, b⟩ := ab
    obtain ⟨rfl, left, right, tail⟩ := tiles
    specialize ih b tail
    unfold hits at *
    rw [List.filter_cons]
    simp only [decide_eq_true_eq]
    split at ih <;> split <;> (try simp only [List.length_cons]) <;> split <;> omega

theorem ranges_cover_once (n size i : Int) (lo : 0 ≤ n) (cap : n ≤ maxInt) (pos : 0 < size) :
    ∃ spans, chunkRanges n size = .ok spans ∧
      hits i spans = if 0 ≤ i ∧ i < n then 1 else 0 := by
  obtain ⟨xs, run, tiles⟩ := ranges_correct n size lo cap pos
  exact ⟨xs, run, tiling_hits n size 0 i xs tiles⟩

end DataProof
