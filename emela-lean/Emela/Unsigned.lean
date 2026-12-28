import Emela.Arithmetic

/-! [target.number]. The unsigned folder stores all operands in u64.
The mask, narrowing cast and zero test are represented explicitly. -/
namespace Emela.Unsigned
open Extracted
variable {w : Nat}

def Supported (n : Nat) : Prop := n = 8 ∨ n = 32 ∨ n = 64

def mask (width : Nat) : BitVec 64 := BitVec.allOnes 64 >>> (64 - width)

def narrow (width : Nat) (v : BitVec 64) := (v &&& mask width).setWidth width

theorem mask_exact (h : Supported w) : (mask w).setWidth w = BitVec.allOnes w := by
  rcases h with rfl | rfl | rfl <;> decide

theorem narrow_exact (h : Supported w) (v : BitVec 64) :
    narrow w v = v.setWidth w := by
  rw [narrow, BitVec.setWidth_and, mask_exact h, BitVec.and_allOnes]

def wide (v : BitVec w) : BitVec 64 := v.setWidth 64

theorem wide_nat (h : Supported w) (v : BitVec w) : (wide v).toNat = v.toNat := by
  exact BitVec.toNat_setWidth_of_le (by unfold Supported at h; omega)

theorem wide_zero (h : Supported w) (v : BitVec w) :
    wide v = 0#64 ↔ v.toNat = 0 := by
  rw [BitVec.toNat_eq, wide_nat h]
  rfl

theorem roundtrip (h : Supported w) (v : BitVec w) : (wide v).setWidth w = v := by
  rw [wide, BitVec.setWidth_setWidth_of_le v (by unfold Supported at h; omega),
    BitVec.setWidth_eq]

def machine (r : Recipe) (x y : BitVec w) : Fold (BitVec w) :=
  let a := wide x
  let b := wide y
  if r.guardZero && b == 0#64 then .keep else
  match r.method with
  | .add => .literal (narrow w (a + b))
  | .sub => .literal (narrow w (a - b))
  | .mul => .literal (narrow w (a * b))
  | .div => if b = 0#64 then .panic else .literal ((a / b).setWidth w)
  | .rem => if b = 0#64 then .panic else .literal ((a % b).setWidth w)

def spec (width : Nat) (op : Arith) (x y : Nat) : Fold Nat :=
  let m := 2 ^ width
  match op with
  | .add => .literal ((x + y) % m)
  | .sub => .literal ((m + x - y) % m)
  | .mul => .literal ((x * y) % m)
  | .div => if y = 0 then .keep else .literal (x / y)
  | .rem => if y = 0 then .keep else .literal (x % y)

theorem add_narrow (h : Supported w) (x y : BitVec w) :
    narrow w (wide x + wide y) = x + y := by
  have hw : w ≤ 64 := by unfold Supported at h; omega
  rw [narrow_exact h, BitVec.setWidth_add _ _ hw, roundtrip h, roundtrip h]

theorem sub_narrow (h : Supported w) (x y : BitVec w) :
    narrow w (wide x - wide y) = x - y := by
  have hw : w ≤ 64 := by unfold Supported at h; omega
  rw [narrow_exact h, BitVec.sub_eq_add_neg, BitVec.setWidth_add _ _ hw,
    BitVec.setWidth_neg_of_le hw, roundtrip h, roundtrip h, BitVec.sub_eq_add_neg]

theorem mul_narrow (h : Supported w) (x y : BitVec w) :
    narrow w (wide x * wide y) = x * y := by
  have hw : w ≤ 64 := by unfold Supported at h; omega
  rw [narrow_exact h, BitVec.setWidth_mul _ _ hw, roundtrip h, roundtrip h]

theorem unsigned_correct (h : Supported w) (op : Arith) (x y : BitVec w) :
    (machine (foldUnsigned op) x y).map BitVec.toNat = spec w op x.toNat y.toNat := by
  have xd : x.toNat / y.toNat < 2 ^ w := Nat.lt_of_le_of_lt (Nat.div_le_self _ _) x.isLt
  have xr : x.toNat % y.toNat < 2 ^ w := Nat.lt_of_le_of_lt (Nat.mod_le _ _) x.isLt
  have reorder : 2 ^ w - y.toNat + x.toNat = 2 ^ w + x.toNat - y.toNat := by
    have := y.isLt
    omega
  cases op with
  | add => simp [machine, foldUnsigned, add_narrow h, Fold.map, spec, BitVec.toNat_add]
  | sub => simp [machine, foldUnsigned, sub_narrow h, Fold.map, spec, BitVec.toNat_sub, reorder]
  | mul => simp [machine, foldUnsigned, mul_narrow h, Fold.map, spec, BitVec.toNat_mul]
  | div | rem =>
    by_cases hy : y.toNat = 0 <;>
      simp [machine, foldUnsigned, wide_zero h, hy, Fold.map, spec, BitVec.toNat_setWidth,
        BitVec.toNat_udiv, BitVec.toNat_umod, wide_nat h, Nat.mod_eq_of_lt xd, Nat.mod_eq_of_lt xr]

theorem unsigned_deopt (h : Supported w) (op : Arith) (x y : BitVec w) :
    machine (foldUnsigned op) x y = .keep ↔
    (op = .div ∨ op = .rem) ∧ y.toNat = 0 := by
  cases op <;> by_cases hz : y.toNat = 0 <;>
    simp [machine, foldUnsigned, wide_zero h, hz]

theorem unsigned_never_panics (h : Supported w) (op : Arith) (x y : BitVec w) :
    machine (foldUnsigned op) x y ≠ .panic := by
  cases op <;> by_cases hz : y.toNat = 0 <;>
    simp [machine, foldUnsigned, wide_zero h, hz]

end Emela.Unsigned
