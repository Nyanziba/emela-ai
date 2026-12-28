import Std

namespace BoundsProof

def contains (length index : Int) : Bool := decide (0 ≤ index) && decide (index < length)

theorem contains_iff (n i : Int) : contains n i = true ↔ 0 ≤ i ∧ i < n := by
  simp [contains]

theorem past_end (n : Int) : contains n n = false := by
  simp [contains]

theorem no_negative (n i : Int) (h : i < 0) : contains n i = false := by
  simp [contains, Int.not_le.mpr h]

end BoundsProof
