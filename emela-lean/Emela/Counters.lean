import Emela.Bounds

/-! [fn.loop], [fn.operator], [target.number]. One recurrence site, a
constant signed stride and an exact initial value and independent bound.
The branch must reach that site whenever its guard holds. The loop test
also executes once at the last value, at which no recurrence is taken. -/

namespace Emela.Counters
open RangeRules Ranges Extracted

def continues (left truth : Bool) (op : Cmp) (x b : Int) : Prop :=
  (if left then compareInt x b op else compareInt b x op) = truth

theorem normalized (left truth : Bool) (op : Cmp) (x b : Int) :
    continues left truth op x b ↔ compareInt x b (normalize left truth op) = true := by
  cases left <;> cases truth <;> simp [continues, normalize, swap_spec, negate_spec]

theorem ceil_steps (dist stride : Int) (pos : 0 < dist) (step : 0 < stride) (k : Nat) :
    k < ((dist + (stride - 1)) / stride).toNat ↔ (k : Int) * stride < dist := by
  have h := Int.ediv_lt_iff_lt_mul (a := dist + (stride - 1)) (b := (k : Int) + 1) step
  rw [Int.add_mul, Int.one_mul] at h
  have nonneg := Int.ediv_nonneg (show 0 ≤ dist + (stride-1) by omega) (Int.le_of_lt step)
  omega

theorem inclusive_steps (dist stride : Int) (pos : 0 ≤ dist) (step : 0 < stride) (k : Nat) :
    k < (dist / stride + 1).toNat ↔ (k : Int) * stride ≤ dist := by
  have h := Int.le_ediv_iff_mul_le (a := (k : Int)) (b := dist) step
  have nonneg := Int.ediv_nonneg pos (Int.le_of_lt step)
  omega

def Exact (x b s : Int) (op : Cmp) (n : Nat) : Prop :=
  ∀ k : Nat, k ≤ n → (compareInt (x + (k : Int) * s) b op = true ↔ k < n)

theorem increasing (x b s : Int) (op : Cmp) (n : Nat) (pos : 0 < s)
    (found : ascending x b s op = some n) : Exact x b s op n := by
  intro k hk
  cases op with
  | eq | ne => contradiction
  | lt =>
    by_cases active : x < b
    · simp [ascending, active] at found
      have rel := ceil_steps (b-x) s (by omega) pos k
      simp [compareInt]
      omega
    · simp [ascending, active] at found
      have : k = 0 := by omega
      simp [compareInt, this, active, ← found]
  | le =>
    by_cases active : x ≤ b
    · simp [ascending, active] at found
      have rel := inclusive_steps (b-x) s (by omega) pos k
      simp [compareInt]
      omega
    · simp [ascending, active] at found
      have : k = 0 := by omega
      simp [compareInt, this, active, ← found]
  | gt =>
    by_cases h : x > b
    · simp [ascending, h] at found
    · simp [ascending, h] at found
      have : k = 0 := by omega
      simp [compareInt, this, h, ← found]
  | ge =>
    by_cases h : x ≥ b
    · simp [ascending, h] at found
    · simp [ascending, h] at found
      have : k = 0 := by omega
      simp [compareInt, this, h, ← found]

theorem reverse_cmp (x b : Int) (op : Cmp) :
    compareInt (-x) (-b) (swap op) = compareInt x b op := by
  apply Bool.eq_iff_iff.mpr
  cases op <;> simp [compareInt, swap] <;> omega

theorem decreasing (x b s : Int) (op : Cmp) (n : Nat) (neg : s < 0)
    (found : ascending (-x) (-b) (-s) (swap op) = some n) : Exact x b s op n := by
  intro k hk
  have h := increasing _ _ _ _ _ (by omega) found k hk
  rw [Int.mul_neg, ← Int.neg_add, reverse_cmp] at h
  exact h

def Fits (w : Width) (v : Int) : Prop := (limits w).1 ≤ v ∧ v ≤ (limits w).2

theorem certificate (w : Width) (x b s : Int) (op : Cmp) (n : Nat)
    (found : count w x b s op = some n) :
    Exact x b s op n ∧ n < 2^64 ∧ Fits w (x + (n : Int) * s) := by
  unfold count at found
  split at found
  · contradiction
  rename_i nz
  simp only [Option.bind_eq_some_iff] at found
  obtain ⟨m, raw, last⟩ := found
  split at last
  · contradiction
  rename_i accepted
  cases last
  refine ⟨?_, by omega, by unfold Fits; omega⟩
  split at raw
  · exact increasing _ _ _ _ _ (by omega) raw
  · exact decreasing _ _ _ _ _ (by omega) raw

theorem intermediate (x s : Int) (k n : Nat) (le : k ≤ n) :
    Contains (entry x s n) (x + (k : Int) * s) := by
  have h := Corners.mul_between 0 n k s (by omega) (by omega)
  simp only [Corners.Between, Int.zero_mul] at h
  rw [entry, range_iff]
  omega

theorem fits_inside (w : Width) (x s y : Int) (n : Nat)
    (first : Fits w x) (last : Fits w (x + (n : Int) * s))
    (h : Contains (entry x s n) y) : Fits w y := by
  rw [entry, range_iff] at h
  unfold Fits at *
  omega

theorem arithmetic_fits (x b s : Int) (n : Nat)
    (hx : -(2^63) ≤ x ∧ x < 2^63) (hb : -(2^63) ≤ b ∧ b < 2^63)
    (hs : -(2^63) ≤ s ∧ s ≤ 2^63) (hn : n < 2^64) :
    -(2^127) ≤ x + (n : Int) * s ∧ x + (n : Int) * s < 2^127 ∧
    -(2^127) ≤ (n : Int) * s ∧ (n : Int) * s < 2^127 ∧
    b - x + (s - 1) < 2^127 ∧ x - b + (-s - 1) < 2^127 := by
  have h := Corners.products 0 (2^64-1) (-(2^63)) (2^63) n s (by omega) (by omega) hs.1 hs.2
  change -170141183460469231722463931679029329920 ≤ (n : Int) * s ∧
    (n : Int) * s ≤ 170141183460469231722463931679029329920 at h
  omega

def advance (wide : Bool) (x s : Int) : Int :=
  (x+s).bmod (2 ^ Backend.width wide)

theorem advances (wide : Bool) (x s : Int) (k n : Nat) (hk : k < n)
    (first : Fits (kind wide) x) (last : Fits (kind wide) (x + (n : Int) * s)) :
    advance wide (x + (k : Int) * s) s = x + ((k+1 : Nat) : Int) * s := by
  have h := fits_inside _ _ _ _ _ first last (intermediate x s (k+1) n hk)
  have inc : x + (k : Int) * s + s = x + ((k+1 : Nat) : Int) * s := by
    simp only [Int.natCast_add, Int.natCast_one, Int.add_mul, Int.one_mul, Int.add_assoc]
  rw [advance, inc]
  generalize x + ((k+1 : Nat) : Int) * s = z at h ⊢
  cases wide <;> simp [Fits, kind, limits] at h <;> simp only [Backend.width,
    Bool.false_eq_true, ↓reduceIte] <;> apply Int.bmod_eq_of_le_mul_two <;> omega

/-- Number of actual recurrences and final counter for the wrapping semantics. -/
inductive Run (wide left truth : Bool) (op : Cmp) (b s : Int) : Int → Nat → Int → Prop where
  | done (x : Int) (stop : ¬ continues left truth op x b) :
      Run wide left truth op b s x 0 x
  | step (x v : Int) (k : Nat) (active : continues left truth op x b)
      (tail : Run wide left truth op b s (advance wide x s) k v) :
      Run wide left truth op b s x (k+1) v

theorem deterministic (wide left truth : Bool) (op : Cmp) (b s x v u : Int) (k n : Nat)
    (one : Run wide left truth op b s x k v)
    (two : Run wide left truth op b s x n u) : k = n ∧ v = u := by
  induction one generalizing n with
  | done x stop =>
    cases two with
    | done => exact ⟨rfl, rfl⟩
    | step _ _ _ active => contradiction
  | step x v k active _ ih =>
    cases two with
    | done => contradiction
    | step _ _ _ _ rest =>
      obtain ⟨len, value⟩ := ih _ rest
      exact ⟨congrArg Nat.succ len, value⟩

theorem iterations (wide left truth : Bool) (op : Cmp) (x b s : Int) (n : Nat)
    (first : Fits (kind wide) x)
    (found : count (kind wide) x b s (normalize left truth op) = some n) :
    Run wide left truth op b s x n (x + (n : Int)*s) := by
  obtain ⟨exactSteps, _, last⟩ := certificate _ _ _ _ _ _ found
  have suffix (remaining offset : Nat) (sum : offset + remaining = n) :
      Run wide left truth op b s (x + (offset : Int) * s) remaining (x + (n : Int) * s) := by
    induction remaining generalizing offset with
    | zero =>
      have stop := exactSteps n (Nat.le_refl _)
      have eq : offset = n := by omega
      rw [eq]
      exact Run.done _ (by rw [normalized, stop]; omega)
    | succ r ih =>
      have lt : offset < n := by omega
      refine Run.step _ _ _ ((normalized ..).mpr ((exactSteps _ (by omega)).mpr lt)) ?_
      rw [advances wide x s offset n lt first last]
      exact ih (offset+1) (by omega)
  simpa using suffix n 0 (by omega)

/-- The interval for a test in a loop body must include the final evaluation,
even though that evaluation takes no back edge. -/
theorem covers_body (wide left truth : Bool) (op : Cmp) (x b s : Int) (n : Nat)
    (first : Fits (kind wide) x)
    (found : count (kind wide) x b s (normalize left truth op) = some n)
    (k : Nat) (visits : k ≤ n) :
    let i := x + (k : Int) * s
    Fits (kind wide) i ∧ Contains (entry x s n) i ∧
      (continues left truth op i b ↔ k < n) := by
  obtain ⟨exactSteps, _, last⟩ := certificate _ _ _ _ _ _ found
  have inside := intermediate x s k n visits
  exact ⟨fits_inside _ _ _ _ _ first last inside, inside,
    (normalized ..).trans (exactSteps k visits)⟩

def narrow (w : Width) (r : Interval) (b : Int) : Cmp → Interval
  | .lt => meet r (interval (limits w).1 (min (b-1) (limits w).2))
  | .le => meet r (interval (limits w).1 (min b (limits w).2))
  | .gt => meet r (interval (max (b+1) (limits w).1) (limits w).2)
  | .ge => meet r (interval (max b (limits w).1) (limits w).2)
  | .eq => meet (meet r (interval b b)) (interval (limits w).1 (limits w).2)
  | .ne => r

theorem narrow_sound (w : Width) (r : Interval) (b i : Int) (op : Cmp) (ok : Fits w i)
    (inside : Contains r i) (test : compareInt i b op = true) :
    Contains (narrow w r b op) i := by
  unfold Fits at ok
  cases op <;> simp only [narrow, meet_iff, range_iff, compareInt, decide_eq_true_eq] at * <;>
    simp only [inside, true_and] <;> first | trivial | omega

/-- A certified bound in the continuing branch is enough for every hit. -/
theorem guarded_load (left truth : Bool) (op : Cmp) (x b s : Int) (n len : Nat)
    (first : Fits .int x)
    (found : count .int x b s (normalize left truth op) = some n)
    (remove : inBounds len (narrow .int (entry x s n) b (normalize left truth op)) = true)
    (k : Nat) (recur : k < n) : Arrays.Valid (x + (k : Int)*s) len := by
  obtain ⟨fits, inside, guard⟩ :=
    covers_body false left truth op x b s n first found k (Nat.le_of_lt recur)
  exact Bounds.provable _ _ remove _
    (narrow_sound _ _ _ _ _ fits inside ((normalized ..).mp (guard.mpr recur)))

theorem exit_is_retained :
    count .int 0 3 1 .lt = some 3 ∧
    inBounds 3 (entry 0 1 3) = false ∧
    inBounds 3 (narrow .int (entry 0 1 3) 3 .lt) = true ∧
    inBounds 3 (narrow .int (entry 0 1 3) 3 .ge) = false := by decide

theorem reject_wrap :
    count .int 2147483647 2147483647 1 .le = none ∧
    count .int64 (-9223372036854775808) (-9223372036854775808) (-1) .ge = none ∧
    count .int64 (-9223372036854775808) 9223372036854775807 1 .lt = some (2^64-1) := by decide

end Emela.Counters
