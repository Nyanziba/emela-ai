import Emela.DiagnosticRules

/-! At this commit, the changes to the guard keyword and the spelling
of a zero-argument Process layer correspond to different stages of 0.30. -/
namespace Emela.Transitions
open DiagnosticRules Extracted Supplies

theorem guard_iff (minor : Nat) : actualGuard = expectedGuard minor ↔ minor < 30 := by
  by_cases early : minor < 30 <;> simp [actualGuard, expectedGuard, early]

theorem no_single_minor (minor : Nat) :
    (actualGuard, checkZero driverParens true .absent) ≠
    (expectedGuard minor, checkZero (specParens minor) true .absent) := by
  intro both
  have early := (guard_iff minor).mp (congrArg Prod.fst both)
  have wrong := (disagreement_iff minor true .absent).mpr ⟨rfl, rfl, early⟩
  exact wrong (congrArg Prod.snd both)

theorem pair_at_main :
    actualGuard = (false, "W1401") ∧
    checkZero driverParens true .absent = .missing true "E4108" := by decide

end Emela.Transitions
