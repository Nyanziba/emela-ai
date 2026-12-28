import Emela.RangeRules
import Emela.Pipeline

/-! Results of successful signed arithmetic are in the interval computed from
the leaves. A transfer to Top makes no numerical claim. Failures still need
to be evaluated even if an enclosing access is optimized. -/
namespace Emela.Ranges
open RangeRules Corners Extracted Arithmetic Folding

def Contains : Interval → Int → Prop
  | .bottom, _ => False
  | .top, _ => True
  | .range a b, x => a ≤ x ∧ x ≤ b

theorem range_iff (lo hi x : Int) : Contains (interval lo hi) x ↔ lo ≤ x ∧ x ≤ hi := by
  unfold interval
  split <;> simp [Contains] <;> omega

theorem meet_iff (l r : Interval) (x : Int) :
    Contains (meet l r) x ↔ Contains l x ∧ Contains r x := by
  cases l <;> cases r <;> simp only [meet, range_iff] <;> simp [Contains] <;> omega

theorem join_sound (l r : Interval) (x : Int) (h : Contains l x ∨ Contains r x) :
    Contains (RangeRules.join l r) x := by
  cases l <;> cases r <;> simp only [RangeRules.join, range_iff] <;> simp [Contains] at * <;> omega

theorem negate_spec (op : Cmp) (x y : Int) :
    compareInt x y (negate op) = !compareInt x y op := by
  apply Bool.eq_iff_iff.mpr
  cases op <;> simp [negate, compareInt] <;> omega

theorem swap_spec (op : Cmp) (x y : Int) :
    compareInt x y (swap op) = compareInt y x op := by
  cases op <;> simp [swap, compareInt] <;> omega

def kind (wide : Bool) : Width := if wide then .int64 else .int

theorem restricted (w : Width) (p : Int × Int) (v : Int) (ok : Inside p v) :
    Contains (restrict w p) v := by
  unfold restrict
  split
  · trivial
  · exact (range_iff ..).mpr ok

theorem wrapped (wide : Bool) (p : Int × Int) (v : Int) (ok : Inside p v) :
    Contains (restrict (kind wide) p) (v.bmod (2 ^ Backend.width wide)) := by
  unfold restrict
  split
  · trivial
  · rename_i valid
    have same : v.bmod (2 ^ Backend.width wide) = v := by
      unfold Inside at ok
      cases wide <;> simp [kind, limits] at valid <;> simp only [Backend.width, Bool.false_eq_true,
        ↓reduceIte] <;> apply Int.bmod_eq_of_le_mul_two <;> omega
    rw [same, range_iff]
    exact ok

theorem bounded_sound (wide : Bool) (op : Arith) (a b c d x y v : Int)
    (left : a ≤ x ∧ x ≤ b) (right : c ≤ y ∧ y ≤ d)
    (success : signedSpec (Backend.width wide) op x y = .literal v) :
    Contains (bounded (kind wide) a b c d op) v := by
  cases op with
  | add =>
    simp only [signedSpec, Fold.literal.injEq] at success
    subst v
    exact wrapped wide (a+c,b+d) _ (by simp only [Inside]; omega)
  | sub =>
    simp only [signedSpec, Fold.literal.injEq] at success
    subst v
    exact wrapped wide (a-d,b-c) _ (by simp only [Inside]; omega)
  | mul =>
    simp only [signedSpec, Fold.literal.injEq] at success
    subst v
    exact wrapped wide _ _ (products a b c d x y left.1 left.2 right.1 right.2)
  | div =>
    by_cases hz : c ≤ 0 ∧ 0 ≤ d
    · simp [bounded, hz, Contains]
    · simp only [signedSpec, show y ≠ 0 by omega, ↓reduceIte, Fold.literal.injEq] at success
      subst v
      simp only [bounded, hz, ↓reduceIte]
      exact wrapped wide _ _ (quotients a b c d x y left.1 left.2 right.1 right.2 (by omega))
  | rem =>
    by_cases hz : c ≤ 0 ∧ 0 ≤ d
    · simp [bounded, hz, Contains]
    · simp only [signedSpec, show y ≠ 0 by omega, ↓reduceIte, Fold.literal.injEq] at success
      subst v
      simp only [bounded, hz, ↓reduceIte]
      exact restricted _ _ _ (remainders a b c d x y left.1 left.2 right.1 right.2 (by omega))

theorem transfer_sound (wide : Bool) (op : Arith) (l r : Interval) (x y v : Int)
    (hl : Contains l x) (hr : Contains r y)
    (success : signedSpec (Backend.width wide) op x y = .literal v) :
    Contains (transfer (kind wide) op l r) v := by
  cases l <;> cases r <;> simp only [transfer, Contains] at * <;> try contradiction
  all_goals first | trivial | exact bounded_sound wide op _ _ _ _ x y v hl hr success

variable {wide : Bool}

def analyze (env : Nat → Interval) : Pipeline.Term wide → Interval
  | .lit x => interval x.toInt x.toInt
  | .read i => env i
  | .bin op l r => transfer (kind wide) op (analyze env l) (analyze env r)

def Sound (env : Nat → Interval) (host : Nat → Except Fault Int) : Prop :=
  ∀ i v, host i = .ok v → Contains (env i) v

theorem operands (spec : Table Int) (op : Arith) (l r : Result Int) (v : Int)
    (h : (combine spec op l r).2 = .ok v) :
    ∃ x y, l.2 = .ok x ∧ r.2 = .ok y ∧ spec op x y = .literal v := by
  cases hl : l.2 with
  | error => simp [combine, hl] at h
  | ok x =>
    cases hr : r.2 with
    | error => simp [combine, hl, hr] at h
    | ok y =>
      refine ⟨x, y, rfl, rfl, ?_⟩
      cases hp : spec op x y <;> simp [combine, hl, hr, observe, hp] at h ⊢
      exact h

theorem expression_sound (env : Nat → Interval) (host : Nat → Except Fault Int)
    (consistent : Sound env host) (e : Pipeline.Term wide) (v : Int)
    (returns : (eval (Pipeline.law wide) host e).2 = .ok v) :
    Contains (analyze env e) v := by
  induction e generalizing v with
  | lit x =>
    simp [eval, Pipeline.decode_value] at returns
    simp [analyze, range_iff, returns]
  | read i => exact consistent i v returns
  | bin op l r ihl ihr =>
    rw [eval] at returns
    obtain ⟨x, y, hl, hr, hop⟩ := operands _ _ _ _ v returns
    rw [Pipeline.spec_table] at hop
    exact transfer_sound wide op _ _ x y v (ihl x hl) (ihr y hr) hop

theorem optimized_sound (target : Extracted.Backend) (env : Nat → Interval)
    (host : Pipeline.Host wide) (consistent : Sound env (fun i => Pipeline.decode (host i)))
    (e : Pipeline.Term wide) (v : Int)
    (returns : (Pipeline.observeResult (Pipeline.run target host
      (optimize (Pipeline.law wide).fold e))).2 = .ok v) :
    Contains (analyze env e) v := by
  rw [Pipeline.optimized_target] at returns
  exact expression_sound env _ consistent e v returns

end Emela.Ranges
