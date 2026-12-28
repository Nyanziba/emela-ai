import Emela.Extracted

/-! Scalar access rules of [api.std.array]. A finite immutable sequence
stands for its elements. These results do not assume a heap layout or
establish the safety of reference counting. -/
namespace Emela.Arrays
open Extracted

def Valid (index : Int) (size : Nat) : Prop := 0 ≤ index ∧ index < size

/-- For every 32-bit signed index, an unsigned bounds check is sufficient
if size is a nonnegative Emela Int. -/
theorem unsigned_bound (i : BitVec 32) (n : Nat) (h : n ≤ 2147483647) :
    i.toNat < n ↔ Valid i.toInt n := by
  have hi : i.toNat < 4294967296 := i.isLt
  rw [Valid, BitVec.toInt_eq_toNat_cond]
  split <;> omega

theorem get_agreement (i : BitVec 32) (n : Nat) (h : n ≤ 2147483647) :
    (jsGetValid i.toInt n ↔ Valid i.toInt n) ∧
    (¬cGetReject i.toInt n ↔ Valid i.toInt n) ∧
    (¬wasmGetReject i n ↔ Valid i.toInt n) := by
  refine ⟨Iff.rfl, ?_, ?_⟩
  · unfold cGetReject Valid
    omega
  · rw [wasmGetReject, Nat.not_le]
    exact unsigned_bound i n h

theorem set_agreement (i : BitVec 32) (n : Nat) (h : n ≤ 2147483647) :
    (jsSetValid i.toInt n ↔ Valid i.toInt n) ∧
    (¬cSetReject i.toInt n ↔ Valid i.toInt n) ∧
    (¬wasmSetReject i n ↔ Valid i.toInt n) := get_agreement i n h

variable {α : Type}

def get (xs : List α) (i : Int) : Option α :=
  if i < 0 then none else xs[i.toNat]?

def put (xs : List α) (i : Int) (x : α) : Option (List α) :=
  if i < 0 ∨ i ≥ xs.length then none else some (xs.set i.toNat x)

theorem get_none_iff (xs : List α) (i : Int) :
    get xs i = none ↔ ¬ Valid i xs.length := by
  unfold get Valid
  split <;> simp <;> omega

theorem set_defect (xs : List α) (x : α) (i : Int) :
    put xs i x = none ↔ ¬ Valid i xs.length := by
  unfold put Valid
  split <;> simp <;> omega

theorem read_after_write (xs ys : List α) (x : α) (i : Int)
    (h : put xs i x = some ys) :
    ys.length = xs.length ∧ ∀ j : Int, get ys j = if i = j then some x else get xs j := by
  unfold put at h
  split at h
  · contradiction
  · rename_i ok
    have inRange : i.toNat < xs.length := by omega
    have nonneg : ¬i < 0 := by omega
    cases h
    refine ⟨List.length_set .., ?_⟩
    intro j
    by_cases eq : i = j
    · subst j
      simp [get, nonneg, inRange]
    · by_cases neg : j < 0
      · simp [get, neg, eq]
      · have ne : i.toNat ≠ j.toNat := by omega
        simp [get, eq, neg, ne]

end Emela.Arrays
