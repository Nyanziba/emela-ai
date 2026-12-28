import Emela.SearchLimit
import Emela.Arrays
import Emela.Backend

/-! Compare the target word operations at every probe, including overflow.
Scalar array access uses each target's extracted bounds test. Comparisons
of present values are total and have the same answers across targets. -/
namespace Emela.SearchRun
open Search BinarySearch SearchLimit Backend

def Fits (x : Int) := -2147483648 ≤ x ∧ x ≤ 2147483647

def operand (x : Int) : Word false := BitVec.ofInt 32 x

theorem decode {x : Int} (ok : Fits x) : (operand x).toInt = x := by
  unfold Fits at ok
  exact BitVec.toInt_ofInt_eq_self (w := 32) (by decide) (by omega) (by omega)

def add (t : Extracted.Backend) (x y : Int) :=
  (applyOp (wide := false) t .add none (operand x) (operand y)).map BitVec.toInt

def half (t : Extracted.Backend) (x : Int) :=
  (applyOp (wide := false) t .div (some 2) (operand x) (operand 2)).map BitVec.toInt

theorem plus (t : Extracted.Backend) {x y : Int} (a : Fits x) (b : Fits y) :
    add t x y = .literal ((x+y).bmod (2^32)) := by
  unfold add
  rw [machine_correct _ _ _ _ _ (by intro v h; cases h), decode a, decode b]
  rfl

theorem half_range {x : Int} (a : Fits x) :
    -1073741824 ≤ x.tdiv 2 ∧ x.tdiv 2 ≤ 1073741823 :=
  ⟨Int.tdiv_le_tdiv (by decide) a.1, Int.tdiv_le_tdiv (by decide) a.2⟩

theorem divide (t : Extracted.Backend) {x : Int} (a : Fits x) :
    half t x = .literal (x.tdiv 2) := by
  have two : (operand 2).toInt = 2 := by decide
  have valid : Known (wide := false) (some 2) (operand 2) := by
    intro v h
    rw [two]
    exact (Option.some.inj h).symm
  unfold half
  rw [machine_correct _ _ _ _ _ valid, decode a, two]
  have range := half_range a
  change Fold.literal ((x.tdiv 2).bmod (2^32)) = _
  rw [Int.bmod_eq_of_le_mul_two (by omega) (by omega)]

def probe (t : Extracted.Backend) (l h : Int) :=
  match add t l h with
  | .literal x => half t x
  | .keep => .keep
  | .panic => .panic

theorem wrap (x : Int) : Fits (x.bmod (2^32)) :=
  ⟨Int.le_bmod (by decide), Int.bmod_le (by decide)⟩

theorem probe_eq (t : Extracted.Backend) {l h : Int} (a : Fits l) (b : Fits h) :
    probe t l h = .literal (Extracted.midpoint l h) := by
  rw [probe, plus t a b]
  exact divide t (wrap _)

theorem increment (t : Extracted.Backend) (l h : Int) :
    add t (Extracted.midpoint l h) 1 = .literal (Extracted.midpoint l h + 1) := by
  have range := half_range (wrap (l+h))
  unfold Extracted.midpoint
  rw [plus t (by unfold Fits; omega) (by unfold Fits; omega),
    Int.bmod_eq_of_le_mul_two (by omega) (by omega)]

/-- Fuel bounds the number of iterations. A missing result also records
any arithmetic operation that does not return a value. -/
def run (t : Extracted.Backend) (p : Int → Bool) : Nat → Int → Int → Option Int
  | 0, l, h => if l < h then none else some l
  | k + 1, l, h =>
    if l < h then
      match probe t l h with
      | .literal m =>
        if p m then
          match add t m 1 with
          | .literal next => run t p k next h
          | _ => none
        else run t p k l m
      | _ => none
    else some l

theorem simulation (t : Extracted.Backend) (p : Int → Bool)
    (missing : ∀ i, i < 0 → p i = false) (k : Nat) (l h : Int)
    (lo : 0 ≤ l) (hi : h ≤ 2147483647) :
    run t p k l h = bisect Extracted.midpoint p k l h := by
  induction k generalizing l h with
  | zero => rfl
  | succ k ih =>
    rw [run, bisect]
    by_cases active : l < h
    · have range := half_range (wrap (l+h))
      change -1073741824 ≤ Extracted.midpoint l h ∧ Extracted.midpoint l h ≤ 1073741823 at range
      simp only [active, ↓reduceIte, probe_eq t (l := l) (h := h) (by unfold Fits; omega)
        (by unfold Fits; omega), increment]
      split
      · rename_i hit
        have ok : 0 ≤ Extracted.midpoint l h := by
          apply Int.le_of_not_gt
          intro below
          simp [missing _ below] at hit
        exact ih _ _ (by omega) hi
      · exact ih _ _ lo (by omega)
    · simp [active]

/-- Sortedness is irrelevant to termination. More fuel gives the same
result even when the first out-of-range probe ends the search. -/
theorem settles (p : Int → Bool) (missing : ∀ i, i < 0 → p i = false)
    (k : Nat) (l h : Int) (lo : 0 ≤ l) (active : l ≤ h) (hi : h ≤ 2147483647)
    (small : h - l < 2^k) :
    ∃ i, l ≤ i ∧ i ≤ h ∧ ∀ extra : Nat,
      bisect Extracted.midpoint p (k + extra) l h = some i := by
  induction k generalizing l h with
  | zero =>
    change h-l < 1 at small
    exact ⟨l, Int.le_refl _, active, fun _ => done _ _ _ _ (by omega)⟩
  | succ k ih =>
    by_cases more : l < h
    case neg => exact ⟨l, Int.le_refl _, active, fun _ => done _ _ _ _ (by omega)⟩
    by_cases over : 2147483648 ≤ l + h
    · have neg := negative_midpoint l h more hi over
      refine ⟨l, Int.le_refl _, active, fun extra => ?_⟩
      rw [Nat.succ_add, bisect]
      simp only [more, ↓reduceIte, missing _ neg, Bool.false_eq_true]
      exact done _ _ _ _ (by omega)
    let m := (l+h)/2
    have step : Extracted.midpoint l h = m := by
      unfold Extracted.midpoint m
      rw [Int.bmod_eq_of_le_mul_two (by omega) (by omega),
        Int.tdiv_eq_ediv_of_nonneg (by omega)]
    have range : l ≤ m ∧ m < h := by unfold m; omega
    rw [Int.pow_succ] at small
    cases hit : p m with
    | true =>
      obtain ⟨i, a, b, ready⟩ := ih (m+1) h (by omega) (by omega) hi (by unfold m; omega)
      refine ⟨i, by omega, b, fun extra => ?_⟩
      rw [Nat.succ_add, bisect]
      simp only [more, ↓reduceIte, step, hit, ready]
    | false =>
      obtain ⟨i, a, b, ready⟩ := ih l m lo range.1 (by omega) (by unfold m; omega)
      refine ⟨i, a, by omega, fun extra => ?_⟩
      rw [Nat.succ_add, bisect]
      simp only [more, ↓reduceIte, step, hit, Bool.false_eq_true, ready]

def permits (t : Extracted.Backend) (size : Nat) (x : Word false) : Prop :=
  match t with
  | .js => Extracted.jsGetValid x.toInt size
  | .native => ¬ Extracted.cGetReject x.toInt size
  | .wasm => ¬ Extracted.wasmGetReject x size

instance (t : Extracted.Backend) (size : Nat) (x : Word false) : Decidable (permits t size x) := by
  cases t with
  | js => unfold permits Extracted.jsGetValid; infer_instance
  | native => unfold permits Extracted.cGetReject; infer_instance
  | wasm => unfold permits Extracted.wasmGetReject; infer_instance

theorem permits_iff (t : Extracted.Backend) (size : Nat) (maxN : size ≤ 2147483647)
    (x : Word false) : permits t size x ↔ Arrays.Valid x.toInt size := by
  obtain ⟨js, c, wasm⟩ := Arrays.get_agreement x size maxN
  cases t <;> assumption

/-- Outside Int we return none to make the predicate total on mathematical
integers. All midpoints in the algorithm are representable by half_range. -/
def access (t : Extracted.Backend) (size : Nat) (v : View) (i : Int) : Option Ordering :=
  if -2147483648 ≤ i ∧ i ≤ 2147483647 then
    if permits t size (operand i) then some (v i) else none
  else none

theorem access_eq (t : Extracted.Backend) (size : Nat) (maxN : size ≤ 2147483647)
    (v : View) (i : Int) :
    access t size v i = if 0 ≤ i ∧ i < size then some (v i) else none := by
  unfold access
  split
  · rename_i h
    simp only [permits_iff t size maxN, Arrays.Valid, decode (x := i) h]
  · rw [ite_eq_right (by omega)]

def less (t : Extracted.Backend) (size : Nat) (v : View) (i : Int) : Bool :=
  decide (access t size v i = some .lt)

theorem less_eq (t : Extracted.Backend) (size : Nat) (maxN : size ≤ 2147483647)
    (v : View) : less t size v = before size v := by
  funext i
  rw [less, access_eq t size maxN]
  split
  · rename_i h
    simp [before, h.1, h.2]
  · rename_i h
    simp [before, ← and_assoc, h]

def readMatch (t : Extracted.Backend) (size : Nat) (v : View) (i : Int) : Option Int :=
  if access t size v i = some .eq then some i else none

theorem read_eq (t : Extracted.Backend) (size : Nat) (maxN : size ≤ 2147483647)
    (v : View) : readMatch t size v = lookup size v := by
  funext i
  rw [readMatch, access_eq t size maxN]
  split
  · rename_i h
    simp [lookup, h.1, h.2]
  · rename_i h
    simp [lookup, ← and_assoc, h]

theorem arbitrary (size : Nat) (maxN : size ≤ 2147483647) (v : View)
    (steps : Nat) (width : size < 2^steps) :
    ∃ i, 0 ≤ i ∧ i ≤ (size : Int) ∧ ∀ (t : Extracted.Backend) (extra : Nat),
      run t (less t size v) (steps + extra) 0 size = some i := by
  have miss : ∀ j, j < 0 → before size v j = false := by
    intro j out
    simp [before, show ¬ 0 ≤ j by omega]
  have small : (size : Int) - 0 < 2^steps := by
    rw [Int.sub_zero]
    exact_mod_cast width
  obtain ⟨i, l, h, eq⟩ :=
    settles (before size v) miss steps 0 size (by decide) (by omega) (by omega) small
  refine ⟨i, l, h, fun t extra => ?_⟩
  rw [less_eq t size maxN, simulation t _ miss _ _ _ (by decide) (by omega)]
  exact eq extra

def budget (size : Nat) := if size = 0 then 0 else size.log2 + 1

theorem logarithmic (size : Nat) (maxN : size ≤ 2147483647) (v : View) :
    budget size ≤ 31 ∧ ∃ i, 0 ≤ i ∧ i ≤ (size : Int) ∧
      ∀ (t : Extracted.Backend) (extra : Nat),
        run t (less t size v) (budget size + extra) 0 size = some i := by
  have bound : budget size ≤ 31 ∧ size < 2 ^ budget size := by
    by_cases zero : size = 0
    · subst size
      decide
    simp only [budget, zero, ↓reduceIte]
    exact ⟨(Nat.log2_lt zero).mpr (by omega), (Nat.log2_lt zero).mp (by omega)⟩
  exact ⟨bound.1, arbitrary size maxN v _ bound.2⟩

def find (t : Extracted.Backend) (n : Nat) (v : View) :=
  (run t (less t n v) 31 0 n).map (readMatch t n v)

theorem find_eq (t : Extracted.Backend) (n : Nat) (hi : n ≤ 2147483647) (v : View) :
    find t n v = binary Extracted.midpoint n v := by
  unfold find binary
  rw [less_eq t n hi, read_eq t n hi, simulation t _ ?_ _ _ _ (by decide) (by omega)]
  intro i out
  simp [before, show ¬ 0 ≤ i by omega]

theorem all_targets (t : Extracted.Backend) (size : Nat) (maxN : size ≤ 2147483647) :
    (∀ v : View, Sorted size v → ∃ a, find t size v = some a ∧ Correct size v a)
      ↔ size ≤ 1073741825 := by
  simp only [find_eq t size (by omega)]
  exact SearchLimit.safe_iff size maxN

end Emela.SearchRun
