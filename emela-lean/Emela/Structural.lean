import Emela.Extracted

/-! Self-comparison of a finite binary value. Fields are visited in reverse
    push order. A leaf records only whether it is NaN. -/
namespace Emela.Structural
open Extracted

inductive Value where
  | atom (nan : Bool)
  | pair (left right : Value)

def hasNaN : Value → Bool
  | .atom nan => nan
  | .pair a b => hasNaN a || hasNaN b

def nodes : Value → Nat
  | .atom _ => 1
  | .pair a b => nodes a + nodes b + 1

def work : List Value → Nat
  | [] => 0
  | v :: vs => nodes v + work vs

def stack (floats : Bool) : List Value → Bool
  | [] => true
  | .atom nan :: rest => eqShortcut (!nan) floats false && stack floats rest
  | .pair a b :: rest =>
    if eqShortcut true floats true then stack floats rest
    else stack floats (b :: a :: rest)
termination_by todo => work todo
decreasing_by all_goals simp [work, nodes] <;> omega

theorem shortcut_object (floats : Bool) :
    eqShortcut true floats true = !floats := by
  cases floats <;> simp [eqShortcut]

theorem shortcut_leaf (nan floats : Bool) :
    eqShortcut (!nan) floats false = !nan := by
  cases nan <;> cases floats <;> rfl

theorem inspect_all (todo : List Value) :
    stack true todo = !(todo.any hasNaN) := by
  match todo with
  | [] => simp [stack]
  | .atom nan :: rest =>
    rw [stack, shortcut_leaf, inspect_all rest]
    simp [hasNaN]
  | .pair a b :: rest =>
    rw [stack, shortcut_object]
    simp only [Bool.not_true, Bool.false_eq_true, ↓reduceIte]
    rw [inspect_all (b :: a :: rest)]
    simp [hasNaN, Bool.or_assoc, Bool.or_left_comm]
termination_by work todo
decreasing_by all_goals simp [work, nodes] <;> omega

-- The shape is a finite unfolding, not a translation of the recursive enum analysis.
inductive Shape where
  | plain
  | float
  | unknown
  | pair (left right : Shape)

def mayFloat : Shape → Bool
  | .plain => false
  | .float | .unknown => true
  | .pair a b => mayFloat a || mayFloat b

inductive Fits : Shape → Value → Prop where
  | plain : Fits .plain (.atom false)
  | float (nan : Bool) : Fits .float (.atom nan)
  | unknown (v : Value) : Fits .unknown v
  | pair {a b : Shape} {x y : Value} : Fits a x → Fits b y → Fits (.pair a b) (.pair x y)

theorem sound_flag {t : Shape} {v : Value} (typed : Fits t v) :
    hasNaN v = true → mayFloat t = true := by
  induction typed with
  | pair _ _ left right =>
    simp only [hasNaN, mayFloat, Bool.or_eq_true]
    exact Or.imp left right
  | _ => simp [hasNaN, mayFloat]

def selfEq (floats : Bool) (v : Value) : Bool := stack floats [v]

theorem self_with_flag (v : Value) (floats : Bool)
    (safe : hasNaN v = true → floats = true) : selfEq floats v = !hasNaN v := by
  cases floats with
  | true => simp [selfEq, inspect_all]
  | false =>
    cases v with
    | atom nan => simp [selfEq, stack, shortcut_leaf, hasNaN]
    | pair a b =>
      have absent : hasNaN (.pair a b) = false := by
        cases h : hasNaN (.pair a b) <;> simp_all
      rw [absent]
      simp [selfEq, stack, shortcut_object]

theorem typed_self {t : Shape} {v : Value} (typed : Fits t v) :
    selfEq (mayFloat t) v = !hasNaN v :=
  self_with_flag v _ (sound_flag typed)

theorem omitted_flag_iff (a b : Value) :
    selfEq false (.pair a b) ≠ selfEq true (.pair a b) ↔ hasNaN (.pair a b) = true := by
  rw [self_with_flag _ true (by simp)]
  simp [selfEq, stack, shortcut_object]

theorem nested_witness :
    ∃ v, selfEq false v = true ∧ selfEq true v = false := by
  refine ⟨.pair (.atom false) (.pair (.atom true) (.atom false)), ?_, ?_⟩
  · simp [selfEq, stack, shortcut_object]
  · simp [selfEq, inspect_all, hasNaN]

end Emela.Structural
