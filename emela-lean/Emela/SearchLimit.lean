import Emela.BinarySearch

/-! [api.std.array], [target.number]. When a probe goes below zero the
pinned implementation gets None and immediately stops. Its last reachable
insertion position can be computed using an all-less virtual array. -/
namespace Emela.SearchLimit
open Extracted Search BinarySearch

def Limit (n b : Int) : Prop :=
  bisect midpoint (zerosBeforeOne n) 31 0 n = some b

def Partition (n c : Int) (p : Int → Bool) : Prop :=
  (∀ i, i < 0 → p i = false) ∧
  (∀ i, 0 ≤ i → i < n → (p i = true ↔ i < c))

theorem done (p : Int → Bool) (k : Nat) (l h : Int) (stop : h ≤ l) :
    bisect midpoint p k l h = some l := by
  cases k <;> simp [bisect, show ¬ l < h by omega]

/-- Every successful right step keeps the new low at most 2^30. Every
successful left step drops high below 2^30, where the ordinary proof applies. -/
theorem clamp_from (n : Int) (maxN : n ≤ 2147483647)
    (k : Nat) (l : Int) (nonneg : 0 ≤ l) (le : l ≤ n) (bound : l ≤ 1073741824)
    (width : n - l < 2 ^ k) :
    ∃ b, l ≤ b ∧ b ≤ n ∧ b ≤ 1073741824 ∧
      bisect midpoint (zerosBeforeOne n) k l n = some b ∧
      ∀ (c : Int) (p : Int → Bool), l ≤ c → c ≤ n → Partition n c p →
        bisect midpoint p k l n = some (min c b) := by
  induction k generalizing l with
  | zero =>
    change n - l < 1 at width
    refine ⟨l, Int.le_refl _, le, bound, done _ _ _ _ (by omega), ?_⟩
    intro c p lc _ _
    rw [Int.min_eq_right lc, done _ _ _ _ (by omega)]
  | succ k ih =>
    by_cases active : l < n
    case neg =>
      refine ⟨l, Int.le_refl _, le, bound, done _ _ _ _ (by omega), ?_⟩
      intro c p lc _ _
      rw [Int.min_eq_right lc, done _ _ _ _ (by omega)]
    by_cases over : 2147483648 ≤ l + n
    · have neg := negative_midpoint l n active maxN over
      have stop (p : Int → Bool) (miss : p (midpoint l n) = false) :
          bisect midpoint p (k + 1) l n = some l := by
        rw [bisect]
        simp only [active, ↓reduceIte, miss, Bool.false_eq_true]
        exact done _ _ _ _ (by omega)
      refine ⟨l, Int.le_refl _, le, bound, stop _ ?_, ?_⟩
      · simp [zerosBeforeOne, show ¬ 0 ≤ midpoint l n by omega]
      · intro c p lc _ hp
        rw [Int.min_eq_right lc]
        exact stop _ (hp.1 _ neg)
    let m := (l + n) / 2
    have step : midpoint l n = m := by
      unfold m
      unfold midpoint
      rw [Int.bmod_eq_of_le_mul_two (by omega) (by omega),
        Int.tdiv_eq_ediv_of_nonneg (by omega)]
    have range : l ≤ m ∧ m < n ∧ m < 1073741824 := by unfold m; omega
    rw [Int.pow_succ] at width
    obtain ⟨b, left, right, upper, zeros, recur⟩ :=
      ih (m + 1) (by omega) (by omega) (by omega) (by omega)
    refine ⟨b, by omega, right, upper, ?_, ?_⟩
    · have hit := (zeros_cut n m (by omega) range.2.1).mpr range.2.1
      rw [bisect]
      simp only [active, ↓reduceIte, step, hit]
      exact zeros
    · intro c p lc cn hp
      rw [bisect]
      simp only [active, ↓reduceIte, step]
      have part := hp.2 m (by omega) range.2.1
      split
      · rename_i hit
        have mc := part.mp hit
        exact recur c p (by omega) cn hp
      · rename_i miss
        have cm : c ≤ m := by exact Int.le_of_not_gt (mt part.mpr miss)
        rw [Int.min_eq_left (show c ≤ b by omega)]
        refine bisection midpoint p m c ?_ ?_ k l m nonneg lc cm (Int.le_refl _) (by omega)
        · exact fun x y h s t => midpoint_small x y h s (by omega)
        · exact fun i a d => hp.2 i a (by omega)

theorem limit_exists (n : Int) (hn : 0 ≤ n) (maxN : n ≤ 2147483647) :
    ∃ b, Limit n b ∧ 0 ≤ b ∧ b ≤ n ∧ b ≤ 1073741824 := by
  obtain ⟨b, lo, hi, bound, result, _⟩ :=
    clamp_from n maxN 31 0 (by decide) hn (by decide) (by omega)
  exact ⟨b, result, lo, hi, bound⟩

variable {n c b : Int} {v : View}

theorem clamp (maxN : n ≤ 2147483647) (limit : Limit n b) (cut : Cut n v c) :
    bisect midpoint (before n v) 31 0 n = some (min c b) := by
  obtain ⟨lc, cn, rule⟩ := cut
  obtain ⟨_, _, _, _, result, all⟩ :=
    clamp_from n maxN 31 0 (by decide) (by omega) (by decide) (by omega)
  cases Option.some.inj (result.symm.trans limit)
  refine all c _ lc cn ?_
  constructor
  · intro i h
    simp [before, show ¬ 0 ≤ i by omega]
  · intro i a d
    simpa [before, a, d] using rule i a d

theorem insertion_iff (maxN : n ≤ 2147483647) (limit : Limit n b) (cut : Cut n v c) :
    bisect midpoint (before n v) 31 0 n = some c ↔ c ≤ b := by
  rw [clamp maxN limit cut, Option.some.injEq]
  omega

theorem answer (maxN : n ≤ 2147483647) (limit : Limit n b) (cut : Cut n v c) :
    binary midpoint n v = some (if c ≤ b then lookup n v c else none) := by
  unfold binary
  rw [clamp maxN limit cut, Option.map_some]
  split
  · rename_i h
    rw [Int.min_eq_left h]
  · rename_i h
    rw [Int.min_eq_right (show b ≤ c by omega)]
    by_cases lo : 0 ≤ b
    · have lt := (cut.2.2 b lo (by have := cut.2.1; omega)).mpr (by omega)
      simp [lookup, lt]
    · simp [lookup, lo]

theorem correct_iff (maxN : n ≤ 2147483647) (limit : Limit n b)
    (sorted : Sorted n v) (cut : Cut n v c) :
    (∃ a, binary midpoint n v = some a ∧ Correct n v a) ↔ c ≤ b ∨ Correct n v none := by
  rw [answer maxN limit cut]
  split
  · rename_i h
    exact iff_of_true ⟨_, rfl, correct_at_cut sorted cut⟩ (.inl h)
  · rename_i h
    simp [h]

def lastOnly (n : Int) (i : Int) : Ordering := if i < n - 1 then .lt else .eq

theorem last_view (hn : 0 < n) :
    Sorted n (lastOnly n) ∧ Cut n (lastOnly n) (n-1) ∧
    Correct n (lastOnly n) (some (n-1)) ∧ ¬ Correct n (lastOnly n) none := by
  refine ⟨?_, ⟨by omega, by omega, ?_⟩, ?_, ?_⟩
  · intro i j a d e
    unfold lastOnly
    split <;> split <;> simp [BinarySearch.rank] <;> omega
  · intro i _ _
    simp [lastOnly]
  · exact ⟨by omega, by omega, by simp [lastOnly], fun j _ h => by simp [lastOnly, h]⟩
  · exact fun h => h (n-1) (by omega) (by omega) (by simp [lastOnly])

theorem limit_edges :
    Limit 1073741824 1073741824 ∧ Limit 1073741825 1073741824 ∧
    Limit 1073741826 1073741823 ∧ Limit 1500000000 750000001 ∧
    Limit 2147483647 1073741824 := by
  unfold Limit
  decide

theorem missed_family (large : 1073741825 < n) (maxN : n ≤ 2147483647) :
    Sorted n (lastOnly n) ∧ Correct n (lastOnly n) (some (n-1)) ∧
    ¬ Correct n (lastOnly n) none ∧
    binary midpoint n (lastOnly n) = some none ∧
    binary candidate n (lastOnly n) = some (some (n-1)) := by
  obtain ⟨sorted, cut, yes, no⟩ := last_view (n := n) (by omega)
  obtain ⟨b, lim, _, _, bound⟩ := limit_exists n (by omega) maxN
  refine ⟨sorted, yes, no, ?_, ?_⟩
  · rw [answer maxN lim cut, ite_eq_right (show ¬ n-1 ≤ b by omega)]
  · have exactCut : bisect candidate (before n (lastOnly n)) 31 0 n = some (n-1) := by
      refine Search.candidate_correct n (n-1) _ maxN ⟨cut.1, cut.2.1⟩ ?_
      intro i h d
      simpa [before, h, d] using cut.2.2 i h d
    have low : 1 ≤ n := by omega
    have high : n-1 < n := by omega
    simp [binary, exactCut, lookup, lastOnly, low, high]

/-- The last probe can still return the first equal key at length 2^30+1,
even though the insertion point of a key above the maximum is wrong there. -/
theorem safe_iff (size : Nat) (maxN : size ≤ 2147483647) :
    (∀ w : View, Sorted size w →
      ∃ a, binary midpoint size w = some a ∧ Correct size w a) ↔ size ≤ 1073741825 := by
  constructor
  · intro all
    by_cases small : size ≤ 1073741825
    · exact small
    exfalso
    obtain ⟨ord, _, absent, miss, _⟩ :=
      missed_family (n := (size : Int)) (by omega) (by omega)
    obtain ⟨a, value, ok⟩ := all _ ord
    cases Option.some.inj (value.symm.trans miss)
    exact absent ok
  · intro bound w sorted
    by_cases small : size ≤ 1073741824
    · exact current_correct size small w sorted
    obtain ⟨c, cut⟩ := partition_exists w size sorted
    have lim : Limit size 1073741824 := by
      rw [show (size : Int) = 1073741825 by omega]
      exact limit_edges.2.1
    rw [correct_iff (by omega) lim sorted cut]
    by_cases inRange : c ≤ 1073741824
    · exact .inl inRange
    right
    intro i lo hi
    have lt := (cut.2.2 i lo hi).mpr (by omega)
    rw [lt]
    decide

end Emela.SearchLimit
