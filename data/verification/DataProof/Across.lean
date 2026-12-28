import DataProof.Chunks
import DataProof.Exact

namespace DataProof

variable {α : Type}

def readSpans (xs : Array α) : List Span → Except Problem (List (List α))
  | [] => .ok []
  | (lo, hi) :: rest => do
    let row ← sliceExact xs lo hi
    let rows ← readSpans xs rest
    return row.toList :: rows

theorem tiling_portions (xs : Array α) (size start : Int) (spans : List Span)
    (pos : 0 < size) (first : 0 ≤ start) (tiles : Tiling xs.size size start spans) :
    ∃ rows, readSpans xs spans = .ok rows ∧
      Portions size.toNat (xs.toList.drop start.toNat) rows := by
  induction spans generalizing start with
  | nil =>
    have endAt : start = xs.size := tiles
    refine ⟨[], rfl, ?_⟩
    simp [Portions, endAt]
  | cons ab tail ih =>
    obtain ⟨lo, hi⟩ := ab
    obtain ⟨rfl, step, stop, more⟩ := tiles
    obtain ⟨rows, run, rest⟩ := ih hi (by omega) more
    have valid : validRange lo hi xs.size = true := by
      simp only [validRange, decide_eq_true_eq]
      omega
    refine ⟨(xs.extract lo.toNat hi.toNat).toList :: rows, ?_, ?_⟩
    · rw [readSpans, run, sliceExact, ite_eq_left valid]
      rfl
    refine ⟨?_, ?_, ?_⟩
    · apply List.ne_nil_of_length_pos
      rw [List.length_drop, Array.length_toList]
      omega
    · rw [Array.toList_extract, List.extract_eq_take_drop]
      by_cases small : lo + size ≤ xs.size
      · rw [show hi.toNat - lo.toNat = size.toNat by omega]
      · rw [List.take_of_length_le, List.take_of_length_le]
        all_goals rw [List.length_drop, Array.length_toList]; omega
    · rw [List.drop_drop]
      by_cases small : lo + size ≤ xs.size
      · rwa [show lo.toNat + size.toNat = hi.toNat by omega]
      · rw [List.drop_of_length_le (by rw [Array.length_toList]; omega)] at rest
        rw [List.drop_of_length_le (by rw [Array.length_toList]; omega)]
        exact rest

/-- Feeding every computed interval into the checked slicer succeeds and yields the list chunks. -/
theorem chunk_ranges_agree (xs : Array α) (size : Int) (pos : 0 < size)
    (cap : (xs.size : Int) ≤ maxInt) :
    ∃ spans rows, chunkRanges xs.size size = .ok spans ∧
      readSpans xs spans = .ok rows ∧ chunks xs.toList size = .ok rows := by
  obtain ⟨spans, rangeRun, tiles⟩ := ranges_correct xs.size size (by omega) cap pos
  obtain ⟨rs, sliceRun, spec⟩ := tiling_portions xs size 0 spans pos (by omega) tiles
  simp only [Int.toNat_zero, List.drop_zero] at spec
  obtain ⟨rows, chunkRun, ok⟩ := chunks_correct xs.toList size pos
  have agree : rs = rows := by
    apply List.ext_getElem?
    intro i
    rw [portions_at _ _ _ spec i, portions_at _ _ _ ok i]
  exact ⟨spans, rs, rangeRun, sliceRun, agree ▸ chunkRun⟩

end DataProof
