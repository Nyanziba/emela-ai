import Emela.Checked
import Emela.Search

/-! A checked reconstruction of both midpoint expressions. -/
namespace Emela.CheckedIndex
open Checked

theorem in_range (n : Int) : Valid .int n ↔ -2147483648 ≤ n ∧ n ≤ 2147483647 := by
  simp [Valid, ← Frontend.exact_limits, Extracted.limits]

theorem sum_limit (t : Extracted.Backend) (n : Int) (h : 0 ≤ n) (bound : n ≤ 2147483647) :
    (∀ lo hi, 0 ≤ lo → lo < hi → hi ≤ n →
      checked t .int .add lo hi = some (lo + hi)) ↔ n ≤ 1073741824 := by
  constructor
  · intro all
    by_cases positive : 0 < n
    · have last := all (n-1) n (by omega) (by omega) (by omega)
      rw [some_iff _ _ _ _ _ _ ((in_range _).mpr (by omega)) ((in_range _).mpr (by omega)),
        in_range] at last
      omega
    · omega
  · intro small lo hi nonneg active top
    exact (some_iff _ _ _ _ _ _ ((in_range _).mpr (by omega)) ((in_range _).mpr (by omega))).mpr
      ⟨rfl, (in_range _).mpr (by omega)⟩

def safeMid (t : Extracted.Backend) (lo hi : Int) : Option Int := do
  let diff ← checked t .int .sub hi lo
  checked t .int .add lo (diff.tdiv 2)

theorem safe_value (t : Extracted.Backend) (lo hi : Int) (h : 0 ≤ lo)
    (next : lo < hi) (bound : hi ≤ 2147483647) :
    safeMid t lo hi = some (Search.candidate lo hi) := by
  have hl := (in_range lo).mpr (by omega)
  have hh := (in_range hi).mpr (by omega)
  have sub : checked t .int .sub hi lo = some (hi - lo) :=
    (some_iff _ _ _ _ _ _ hh hl).mpr ⟨rfl, (in_range _).mpr (by omega)⟩
  rw [Search.candidate_splits lo hi h next bound]
  simp only [safeMid, sub]
  change checked t .int .add lo ((hi-lo).tdiv 2) = some ((lo + hi) / 2)
  rw [Int.tdiv_eq_ediv_of_nonneg (by omega)]
  apply (some_iff _ _ _ _ _ _ hl ((in_range _).mpr (by omega))).mpr
  exact ⟨by simp only [result]; omega, (in_range _).mpr (by omega)⟩

end Emela.CheckedIndex
