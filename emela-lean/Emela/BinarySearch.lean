import Emela.Search

/-! [api.std.array]. Classify each element relative to the needle. The order
on classifications must agree with equality and be nondecreasing. The outer
Option distinguishes failure to finish from a completed negative lookup. -/
namespace Emela.BinarySearch
open Search Extracted

abbrev View := Int → Ordering

def rank : Ordering → Nat
  | .lt => 0
  | .eq => 1
  | .gt => 2

def Sorted (n : Int) (v : View) : Prop :=
  ∀ i j, 0 ≤ i → i ≤ j → j < n → rank (v i) ≤ rank (v j)

def before (n : Int) (v : View) (i : Int) : Bool :=
  decide (0 ≤ i ∧ i < n ∧ v i = .lt)

def Cut (n : Int) (v : View) (c : Int) : Prop :=
  0 ≤ c ∧ c ≤ n ∧ ∀ i, 0 ≤ i → i < n → (v i = .lt ↔ i < c)

def lookup (n : Int) (v : View) (i : Int) : Option Int :=
  if 0 ≤ i ∧ i < n ∧ v i = .eq then some i else none

def binary (mid : Mid) (n : Int) (v : View) : Option (Option Int) :=
  (bisect mid (before n v) 31 0 n).map (lookup n v)

def Correct (n : Int) (v : View) : Option Int → Prop
  | none => ∀ i, 0 ≤ i → i < n → v i ≠ .eq
  | some i => 0 ≤ i ∧ i < n ∧ v i = .eq ∧ ∀ j, 0 ≤ j → j < i → v j = .lt

theorem formula_agrees : midpoint = specifiedMid := rfl

theorem partition_exists (v : View) (n : Nat) (sorted : Sorted n v) : ∃ c, Cut n v c := by
  induction n with
  | zero => exact ⟨0, by decide, by decide, fun _ _ _ => by omega⟩
  | succ n ih =>
    by_cases final : v n = .lt
    · refine ⟨n+1, by omega, by omega, ?_⟩
      intro i hi hn
      have ord := sorted i n hi (by omega) (by omega)
      rw [final] at ord
      cases e : v i <;> simp [e, rank] at ord ⊢ <;> omega
    · obtain ⟨c, lo, hi, cut⟩ := ih (fun i j a b d => sorted i j a b (by omega))
      refine ⟨c, lo, by omega, ?_⟩
      intro i a b
      by_cases last : i = n
      · subst i
        exact iff_of_false final (by omega)
      · exact cut i a (by omega)

theorem correct_at_cut {n : Int} {v : View} {c : Int} (sorted : Sorted n v) (cut : Cut n v c) :
    Correct n v (lookup n v c) := by
  obtain ⟨lo, hi, part⟩ := cut
  unfold lookup
  split
  · rename_i h
    exact ⟨lo, h.2.1, h.2.2, fun j hj smaller => (part j hj (by omega)).mpr smaller⟩
  · rename_i miss
    intro i a b eq
    have notLt : c ≤ i := by
      have p := part i a b
      rw [eq] at p
      simp at p
      omega
    have bound := sorted c i lo notLt b
    have first := part c lo (by omega)
    have notEq : v c ≠ .eq := fun e => miss ⟨lo, by omega, e⟩
    rw [eq] at bound
    cases e : v c <;> simp [e, rank] at bound first notEq

theorem lookup_correct {limit : Int} {mid : Mid} (splitOk : Splits mid limit)
    (n : Nat) (h : (n : Int) ≤ limit) (valid : n ≤ 2147483647) (v : View) (sorted : Sorted n v) :
    ∃ c, Cut n v c ∧ bisect mid (before n v) 31 0 n = some c ∧
      binary mid n v = some (lookup n v c) ∧ Correct n v (lookup n v c) := by
  obtain ⟨c, cut⟩ := partition_exists v n sorted
  have found : bisect mid (before n v) 31 0 n = some c := by
    refine bisection mid (before n v) n c ?_ ?_ 31 0 n (by omega) cut.1 cut.2.1
      (by omega) (by omega)
    · exact fun lo hi a b d => splitOk lo hi a b (by omega)
    · intro i a b
      simpa [before, a, b] using cut.2.2 i a b
  exact ⟨c, cut, found, by simp [binary, found], correct_at_cut sorted cut⟩

theorem current_correct (n : Nat) (hn : n ≤ 1073741824) (v : View) (sorted : Sorted n v) :
    ∃ answer, binary midpoint n v = some answer ∧ Correct n v answer := by
  obtain ⟨c, _, _, eq, correct⟩ := lookup_correct midpoint_small n (by omega) (by omega) v sorted
  exact ⟨_, eq, correct⟩

theorem candidate_correct (n : Nat) (hn : n ≤ 2147483647) (v : View) (sorted : Sorted n v) :
    ∃ answer, binary candidate n v = some answer ∧ Correct n v answer := by
  obtain ⟨c, _, _, eq, correct⟩ := lookup_correct candidate_splits n (by omega) hn v sorted
  exact ⟨_, eq, correct⟩

def finalMatch (i : Int) : Ordering := if i < 1499999999 then .lt else .eq

theorem missed_last :
    Sorted 1500000000 finalMatch ∧
    Correct 1500000000 finalMatch (some 1499999999) ∧
    ¬ Correct 1500000000 finalMatch none ∧
    binary midpoint 1500000000 finalMatch = some none ∧
    binary candidate 1500000000 finalMatch = some (some 1499999999) := by
  refine ⟨?_, ?_, ?_, by decide, by decide⟩
  · intro i j a b c
    unfold finalMatch
    split <;> split <;> simp [rank] <;> omega
  · simp [Correct, finalMatch]
  · exact fun h => h 1499999999 (by decide) (by decide) (by decide)

end Emela.BinarySearch
