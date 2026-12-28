import Emela.Folding

/-! [target.number], [fn.operator]. A common word semantics for signed
code selection, C and Wasm's guarded -1 cases, and the Heap IR zero test.
The JS projection assumes exact integer truncation (see Rounding for an
error bound). Native casts preserve the low bits. A keep represents the
run-time zero defect, whereas panic denotes a forbidden machine operation. -/
namespace Emela.Backend
open Extracted Arithmetic

def width (wide : Bool) := if wide then 64 else 32
abbrev Word (wide : Bool) := BitVec (width wide)
variable {wide : Bool}

def Known (value : Option Int) (y : Word wide) := ∀ v, value = some v → v = y.toInt

def checks (target : Extracted.Backend) (op : Arith) (known : Option Int) : Bool :=
  match target with
  | .js => op == .div || op == .rem
  | .native | .wasm => heapChecks op && known.getD 0 == 0

theorem zero_guard (target : Extracted.Backend) (op : Arith) (known : Option Int)
    (y : Word wide) (valid : Known known y) :
    (checks target op known && y == 0#(width wide)) = ((op == .div || op == .rem) && y == 0#(width wide)) := by
  by_cases z : y = 0#(width wide)
  · have fact : known.getD 0 = 0 := by
      cases known with
      | none => rfl
      | some v => exact (valid v rfl).trans ((word_zero y).mpr z)
    cases target <;> cases op <;> simp [checks, heapChecks, fact]
  · have f : (y == 0#(width wide)) = false := by
      cases h : (y == 0#(width wide)) with
      | false => rfl
      | true => exact False.elim (z (eq_of_beq h))
    rw [f, Bool.and_false, Bool.and_false]

theorem word_minus_one (wide : Bool) : (-1#(width wide)).toInt = -1 := by
  cases wide <;> decide

theorem minus_div (x : Word wide) : x.sdiv (-1#(width wide)) = -x := by
  apply BitVec.toInt_inj.mp
  rw [BitVec.toInt_sdiv, word_minus_one wide, Int.tdiv_neg, Int.tdiv_one, BitVec.toInt_neg]

theorem minus_rem (x : Word wide) : x.srem (-1#(width wide)) = 0#(width wide) := by
  apply BitVec.toInt_inj.mp
  rw [BitVec.toInt_srem, word_minus_one wide, Int.tmod_neg, Int.tmod_one, BitVec.toInt_zero]

def applyOp (t : Extracted.Backend) (op : Arith) (known : Option Int)
    (x y : Word wide) : Fold (Word wide) :=
  if checks t op known && y == 0#(width wide) then .keep else
  match emitted t wide op with
  | .add => .literal (x + y)
  | .sub => .literal (x - y)
  | .mul => .literal (x * y)
  | .div =>
    if y = 0#(width wide) then .panic else
    if t != .js && y == -1#(width wide) then .literal (-x)
    else if t ≠ .js ∧ x = BitVec.intMin _ ∧ y = -1#(width wide) then .panic
    else .literal (x.sdiv y)
  | .rem =>
    if y = 0#(width wide) then .panic else
    if t != .js && y == -1#(width wide) then .literal 0 else .literal (x.srem y)

theorem opcode (t : Extracted.Backend) (wide : Bool) (op : Arith) : emitted t wide op = op := by
  cases t <;> cases wide <;> cases op <;> rfl

theorem identical (t : Extracted.Backend) (op : Arith) (known : Option Int)
    (x y : Word wide) (valid : Known known y) :
    applyOp t op known x y = signedMachine (foldInt op) x y := by
  unfold applyOp
  rw [zero_guard t op known y valid, opcode]
  have ne : (-1#(width wide)) ≠ 0#(width wide) := by cases wide <;> decide
  by_cases minus : y = -1#(width wide)
  · subst y
    cases t <;> cases op <;> simp [signedMachine, foldInt, minus_div, minus_rem, ne]
  · cases op <;> simp [signedMachine, foldInt, minus]

theorem no_trap (t : Extracted.Backend) (op : Arith) (known : Option Int)
    (x y : Word wide) (valid : Known known y) :
    applyOp t op known x y ≠ .panic := by
  rw [identical t op known x y valid]
  exact never_panics op x y

theorem machine_correct (t : Extracted.Backend) (op : Arith) (known : Option Int)
    (x y : Word wide) (valid : Known known y) :
    (applyOp t op known x y).map BitVec.toInt = signedSpec (width wide) op x.toInt y.toInt := by
  rw [identical t op known x y valid, signed_correct]

theorem all_targets (op : Arith) (known : Option Int) (x y : Word wide) (valid : Known known y) :
    applyOp .js op known x y = applyOp .wasm op known x y ∧
    applyOp .wasm op known x y = applyOp .native op known x y := by
  simp only [identical _ _ known _ y valid, and_self]

end Emela.Backend
