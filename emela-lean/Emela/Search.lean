import Emela.Extracted

/-! [api.std.array]. An indexable sequence is represented by a comparison
predicate returning false on missing elements. None denotes a proof fuel
limit. Results of the form some i have actually reached the base case. -/
namespace Emela.Search
open Extracted

abbrev Mid := Int → Int → Int

def bisect (mid : Mid) (before : Int → Bool) : Nat → Int → Int → Option Int
  | 0, lo, hi => if lo < hi then none else some lo
  | k + 1, lo, hi =>
    if lo < hi then
      let m := mid lo hi
      if before m then bisect mid before k (m + 1) hi else bisect mid before k lo m
    else some lo

def Splits (mid : Mid) (limit : Int) : Prop :=
  ∀ lo hi, 0 ≤ lo → lo < hi → hi ≤ limit → mid lo hi = (lo + hi) / 2

/-- At most k comparisons for a half-open interval with fewer than 2^k
members. The cut property follows from sortedness and a lawful ordering. -/
theorem bisection (mid : Mid) (before : Int → Bool) (limit cut : Int)
    (splitOk : Splits mid limit)
    (partition : ∀ i, 0 ≤ i → i < limit → (before i = true ↔ i < cut))
    (k : Nat) (lo hi : Int) (h0 : 0 ≤ lo) (hl : lo ≤ cut) (hr : cut ≤ hi)
    (hb : hi ≤ limit) (small : hi - lo < 2 ^ k) :
    bisect mid before k lo hi = some cut := by
  induction k generalizing lo hi with
  | zero =>
    have : lo = hi := by
      change hi - lo < 1 at small
      omega
    simp [bisect, this, show hi = cut by omega]
  | succ k ih =>
    rw [bisect]
    by_cases active : lo < hi
    · simp only [active, ↓reduceIte]
      rw [splitOk lo hi h0 active hb]
      rw [Int.pow_succ] at small
      have part := partition ((lo + hi) / 2) (by omega) (by omega)
      split
      · rename_i cmp
        have right := part.mp cmp
        apply ih <;> omega
      · rename_i cmp
        have left := mt part.mpr cmp
        apply ih <;> omega
    · simp only [active, ↓reduceIte, Option.some.injEq]
      omega

theorem midpoint_small : Splits midpoint 1073741824 := by
  intro lo hi h0 h1 h2
  unfold midpoint
  rw [Int.bmod_eq_of_le_mul_two (by omega) (by omega), Int.tdiv_eq_ediv_of_nonneg (by omega)]

theorem lower_bound (n cut : Int) (before : Int → Bool) (h : n ≤ 1073741824)
    (hcut : 0 ≤ cut ∧ cut ≤ n)
    (p : ∀ i, 0 ≤ i → i < n → (before i = true ↔ i < cut)) :
    bisect midpoint before 31 0 n = some cut := by
  apply bisection midpoint before n cut _ p 31 0 n <;> try omega
  intro lo hi a b c
  exact midpoint_small lo hi a b (by omega)

/-- A sorted array of n zeros, searched for 1. No physical allocation. -/
def zerosBeforeOne (n i : Int) : Bool := decide (0 ≤ i ∧ i < n)

theorem zeros_cut (n i : Int) (lo : 0 ≤ i) (hi : i < n) :
    zerosBeforeOne n i = true ↔ i < n := by
  simp [zerosBeforeOne, lo, hi]

theorem negative_second_midpoint :
    midpoint 0 1500000000 = 750000000 ∧
    midpoint 750000001 1500000000 = -1022483647 := by decide

theorem overflow_counterexample :
    let n : Int := 1500000000
    (∀ i, 0 ≤ i → i < n → (zerosBeforeOne n i = true ↔ i < n)) ∧
    bisect midpoint (zerosBeforeOne n) 31 0 n = some 750000001 ∧
    bisect midpoint (zerosBeforeOne n) 31 0 n ≠ some n := by
  exact ⟨zeros_cut _, by decide, by decide⟩

theorem negative_midpoint (lo hi : Int) (active : lo < hi) (maxHi : hi ≤ 2147483647)
    (overflow : 2147483648 ≤ lo + hi) : midpoint lo hi < 0 := by
  have wrap : (lo + hi).bmod (2 ^ 32) = -(4294967296 - (lo + hi)) := by
    rw [Int.bmod_eq_emod, Int.emod_eq_of_lt (by omega) (by omega)]
    split <;> omega
  unfold midpoint
  rw [wrap, Int.neg_tdiv, Int.tdiv_eq_ediv_of_nonneg (by omega)]
  omega

/-- For lengths above 2^30 there is no step with an in-bounds midpoint
equal to n-1. A negative midpoint is inevitable before reaching n. -/
theorem overflow_from (n : Int) (large : 1073741824 < n) (maxN : n ≤ 2147483647)
    (k : Nat) (lo : Int) (h0 : 0 ≤ lo) (active : lo < n) (width : n - lo < 2 ^ k) :
    ∃ i, bisect midpoint (zerosBeforeOne n) k lo n = some i ∧ lo ≤ i ∧ i < n := by
  induction k generalizing lo with
  | zero =>
    change n - lo < 1 at width
    omega
  | succ k ih =>
    rw [bisect]
    simp only [active, ↓reduceIte]
    by_cases overflow : 2147483648 ≤ lo + n
    · have neg := negative_midpoint lo n active maxN overflow
      have miss : zerosBeforeOne n (midpoint lo n) = false := by
        simp [zerosBeforeOne, show ¬ 0 ≤ midpoint lo n by omega]
      refine ⟨lo, ?_, Int.le_refl _, active⟩
      have stop : ¬ lo < midpoint lo n := by omega
      cases k <;> simp [miss, bisect, stop]
    · have step : midpoint lo n = (lo + n) / 2 := by
        unfold midpoint
        rw [Int.bmod_eq_of_le_mul_two (by omega) (by omega),
            Int.tdiv_eq_ediv_of_nonneg (by omega)]
      rw [step]
      have hit := (zeros_cut n ((lo+n)/2) (by omega) (by omega)).mpr (by omega)
      simp only [hit, ↓reduceIte]
      rw [Int.pow_succ] at width
      obtain ⟨i, found, left, right⟩ := ih ((lo+n)/2 + 1) (by omega) (by omega) (by omega)
      exact ⟨i, found, by omega, right⟩

theorem overflow_family (n : Int) (large : 1073741824 < n) (maxN : n ≤ 2147483647) :
    ∃ i, bisect midpoint (zerosBeforeOne n) 31 0 n = some i ∧ 0 ≤ i ∧ i < n :=
  overflow_from n large maxN 31 0 (by omega) (by omega) (by omega)

/-- Sharp range of the universal claim for every lawful partition at length n. -/
theorem safe_iff (n : Int) (hn : 0 ≤ n) (maxN : n ≤ 2147483647) :
    (∀ (cut : Int) (before : Int → Bool), 0 ≤ cut ∧ cut ≤ n →
     (∀ i, 0 ≤ i → i < n → (before i = true ↔ i < cut)) →
     bisect midpoint before 31 0 n = some cut) ↔ n ≤ 1073741824 := by
  constructor
  · intro all
    by_cases h : n ≤ 1073741824
    · exact h
    obtain ⟨i, result, _, hi⟩ := overflow_family n (by omega) maxN
    rw [all n (zerosBeforeOne n) ⟨hn, Int.le_refl _⟩ (zeros_cut n)] at result
    have := Option.some.inj result
    omega
  · intro h cut before
    exact lower_bound n cut before h

/-- A candidate for review, outside the pinned compiler. Model wrapping
at every operation, including subtraction and the final addition. -/
def candidate (lo hi : Int) : Int :=
  (lo + ((hi - lo).bmod (2 ^ 32)).tdiv 2).bmod (2 ^ 32)

theorem candidate_splits : Splits candidate 2147483647 := by
  intro lo hi h0 h1 h2
  unfold candidate
  rw [Int.bmod_eq_of_le_mul_two (x := hi - lo) (by omega) (by omega),
      Int.tdiv_eq_ediv_of_nonneg (by omega),
      Int.bmod_eq_of_le_mul_two (by omega) (by omega)]
  omega

theorem candidate_correct (n cut : Int) (before : Int → Bool) (h : n ≤ 2147483647)
    (hcut : 0 ≤ cut ∧ cut ≤ n)
    (p : ∀ i, 0 ≤ i → i < n → (before i = true ↔ i < cut)) :
    bisect candidate before 31 0 n = some cut := by
  apply bisection candidate before n cut _ p 31 0 n <;> try omega
  intro lo hi a b c
  exact candidate_splits lo hi a b (by omega)

end Emela.Search
