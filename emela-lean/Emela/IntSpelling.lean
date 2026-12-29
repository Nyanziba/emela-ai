import Emela.Frontend
import Emela.Arithmetic

/-! [lex.literal], [target.number]. The operand of a unary minus has to fit
before negation. Model an Int expression after the decimal digits are decoded.
For the minimum use two representable operands and the extracted folding rule. -/
namespace Emela.IntSpelling
open Arithmetic Extracted

def direct (n : Int) : Bool := Frontend.fits .int (some n.natAbs)

theorem direct_iff (n : Int) :
    direct n = true ↔ -2147483647 ≤ n ∧ n ≤ 2147483647 := by
  simp [direct, Frontend.fits, limits]
  omega

theorem exception_iff (n : Int) (fits : Frontend.fits .int (some n) = true) :
    direct n = false ↔ n = -2147483648 := by
  rw [← Bool.not_eq_true, direct_iff]
  simp [Frontend.fits, limits] at fits
  have ok := of_decide_eq_true fits
  omega

def emit (n : Int) : Option (Fold Int) :=
  if n = -2147483648 then
    if direct (-2147483647) && direct 1 then
      some ((signedMachine (foldInt .sub) (BitVec.ofInt 32 (-2147483647)) 1).map BitVec.toInt)
    else none
  else if direct n then some (.literal n) else none

theorem minimum : emit (-2147483648) = some (.literal (-2147483648)) := by
  unfold emit
  rw [int_correct]
  decide

theorem exact_range (n : Int) :
    emit n = if -2147483648 ≤ n ∧ n ≤ 2147483647 then some (.literal n) else none := by
  by_cases h : n = -2147483648
  · subst n
    exact minimum
  · simp [emit, h, direct_iff]
    split <;> split <;> first | rfl | omega

end Emela.IntSpelling
