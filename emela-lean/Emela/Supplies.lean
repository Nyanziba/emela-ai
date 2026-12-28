import Emela.Extracted

/-! [effect.with], [diag.list]. Syntax after name resolution. The version
comparison is conditional on the package and language minor being the same. -/
namespace Emela.Supplies
open Extracted

structure Handler where
  builtin : Bool
  init : Bool
  fields : Bool
  release : Bool

def needs (h : Handler) : Bool := needsParens h.builtin h.init h.fields h.release

theorem handler_rule (h : Handler) :
    needs h = true ↔ h.builtin = true ∨ h.init = true ∨ h.fields = true ∨ h.release = true := by
  simp [needs, needsParens, or_assoc]

theorem no_parens_iff (h : Handler) :
    needs h = false ↔ h.builtin = false ∧ h.init = false ∧ h.fields = false ∧ h.release = false := by
  simp [needs, needsParens, and_assoc]

inductive Form where
  | absent | empty | nonempty
  deriving DecidableEq

inductive Response where
  | accept
  | wrongArgs
  | missing (error : Bool) (code : String)
  deriving DecidableEq

/-- A handler or layer with no parameters. Invalid numbers of actual arguments
and missing parentheses have distinct diagnostics. -/
def checkZero (missing : Bool × String) (needsArgs : Bool) : Form → Response
  | .absent => if needsArgs then .missing missing.1 missing.2 else .accept
  | .empty => if needsArgs then .accept else .wrongArgs
  | .nonempty => .wrongArgs

theorem insert_empty (diagnostic : Bool × String) :
    checkZero diagnostic true .empty = .accept ∧
    checkZero diagnostic false .empty = .wrongArgs := ⟨rfl, rfl⟩

theorem disagreement_iff (minor : Nat) (required : Bool) (form : Form) :
    checkZero driverParens required form ≠ checkZero (specParens minor) required form ↔
      required = true ∧ form = .absent ∧ minor < 30 := by
  cases required <;> cases form <;> by_cases early : minor < 30 <;>
    simp [checkZero, specParens, driverParens, early]

theorem process_at_package_version :
    packageMinor = 29 ∧
    checkZero (specParens packageMinor) true .absent = .missing false "W4101" ∧
    checkZero driverParens true .absent = .missing true "E4108" := by decide

theorem process_at_next_version (minor : Nat) (h : 30 ≤ minor) :
    checkZero (specParens minor) true .absent = checkZero driverParens true .absent := by
  simp [checkZero, specParens, driverParens, show ¬ minor < 30 by omega]

end Emela.Supplies
