import Emela.Extracted

/-! [target.number], [fn.operator]. The specification is stated on mathematical
integers. The source side follows the extracted Rust arm and applies a machine
operation. Keep means the expression, including a possible run-time defect,
survives folding. A panic of the optimizer is a separate, forbidden outcome. -/

namespace Emela.Arithmetic
open Extracted

variable {w : Nat}

def signedSpec (width : Nat) (op : Arith) (x y : Int) : Fold Int :=
  let wrap := fun (n : Int) => n.bmod (2 ^ width)
  match op with
  | .add => .literal (wrap (x + y))
  | .sub => .literal (wrap (x - y))
  | .mul => .literal (wrap (x * y))
  | .div => if y = 0 then .keep else .literal (wrap (x.tdiv y))
  | .rem => if y = 0 then .keep else .literal (x.tmod y)

def signedMachine (r : Recipe) (x y : BitVec w) : Fold (BitVec w) :=
  if r.guardZero && y == 0#w then .keep else
  match r.method with
  | .add => .literal (x + y)
  | .sub => .literal (x - y)
  | .mul => .literal (x * y)
  | .div => if y = 0#w then .panic else .literal (x.sdiv y)
  | .rem => if y = 0#w then .panic else .literal (x.srem y)

theorem word_zero (y : BitVec w) : y.toInt = 0 ↔ y = 0#w := by
  rw [← BitVec.toInt_inj (x := y) (y := 0#w), BitVec.toInt_zero]

theorem signed_correct (op : Arith) (x y : BitVec w) :
    (signedMachine (foldInt op) x y).map BitVec.toInt =
      signedSpec w op x.toInt y.toInt := by
  cases op <;> by_cases hz : y = 0#w <;>
    simp [signedMachine, signedSpec, foldInt, Fold.map, BitVec.toInt_add,
      BitVec.toInt_sub, BitVec.toInt_mul, BitVec.toInt_sdiv, BitVec.toInt_srem,
      word_zero, hz]

theorem int_correct (op : Arith) (x y : BitVec 32) :
    (signedMachine (foldInt op) x y).map BitVec.toInt =
      signedSpec 32 op x.toInt y.toInt := signed_correct op x y

theorem int64_correct (op : Arith) (x y : BitVec 64) :
    (signedMachine (foldInt64 op) x y).map BitVec.toInt =
      signedSpec 64 op x.toInt y.toInt := by
  have same : foldInt64 op = foldInt op := by cases op <;> rfl
  rw [same, signed_correct]

theorem int_deopt_iff (op : Arith) (x y : BitVec w) :
    signedMachine (foldInt op) x y = .keep ↔
      (op = .div ∨ op = .rem) ∧ y.toInt = 0 := by
  cases op <;> by_cases hz : y = 0#w <;> simp [signedMachine, foldInt, word_zero, hz]

theorem never_panics (op : Arith) (x y : BitVec w) :
    signedMachine (foldInt op) x y ≠ .panic := by
  cases op <;> by_cases hz : y = 0#w <;> simp [signedMachine, foldInt, hz]

theorem quotient_remainder (x y : BitVec w) (h : x ≠ BitVec.intMin w ∨ y ≠ -1#w) :
    (x.sdiv y).toInt * y.toInt + (x.srem y).toInt = x.toInt := by
  rw [BitVec.toInt_sdiv_of_ne_or_ne x y h, BitVec.toInt_srem, Int.tdiv_mul_add_tmod]

theorem min_overflow :
    signedSpec 32 .div (-2147483648) (-1) = .literal (-2147483648) ∧
    signedSpec 64 .div (-9223372036854775808) (-1) = .literal (-9223372036854775808) ∧
    signedSpec 32 .rem (-2147483648) (-1) = .literal 0 ∧
    signedSpec 64 .rem (-9223372036854775808) (-1) = .literal 0 := by decide

/-- An independent formulation through the three-way ordering. -/
def comparisonSpec (op : Cmp) (x y : Int) : Bool :=
  let ord := compare x y
  match op with
  | .eq => ord == .eq
  | .ne => ord != .eq
  | .lt => ord == .lt
  | .le => ord != .gt
  | .gt => ord == .gt
  | .ge => ord != .lt

theorem comparison_correct (op : Cmp) (x y : Int) :
    compareInt x y op = comparisonSpec op x y := by
  apply Bool.eq_iff_iff.mpr
  cases op <;> simp [compareInt, comparisonSpec, Int.compare_eq_lt,
    Int.compare_eq_gt, ne_eq] <;> omega

end Emela.Arithmetic
