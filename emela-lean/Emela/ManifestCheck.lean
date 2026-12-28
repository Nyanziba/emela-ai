import Emela.DiagnosticCodes

/-! Duplicate direct and test dependencies after valid manifest parsing.
The checks before the overlap and the subsequent lock and fetch steps
are intentionally outside this model. -/
namespace Emela.ManifestCheck
open DiagnosticRules DiagnosticCodes

def Shared (deps dev : List String) := ∃ p ∈ dev, p ∈ deps

theorem overlap_iff (deps dev : List String) :
    (overlap deps dev).isSome = true ↔ Shared deps dev := by
  simp [overlap, Shared, List.isSome_find?]

theorem no_conflict (deps dev : List String) :
    overlap deps dev = none ↔ ∀ p ∈ dev, p ∉ deps := by
  simp [overlap]

theorem least_in_order (deps dev : List String) (p : String) :
    overlap deps dev = some p ↔
      ∃ before after, dev = before ++ p :: after ∧ (∀ q ∈ before, q ∉ deps) ∧ p ∈ deps := by
  simp [overlap, List.find?_eq_some_iff_append, and_left_comm, and_comm]

inductive Answer where
  | next
  | error (code : Option Nat)
  deriving DecidableEq, Repr

def check (deps dev : List String) : Answer :=
  match overlap deps dev with
  | some _ => .error lineFailure
  | none => .next

def requireCode (deps dev : List String) : Answer :=
  if dev.any (fun p => deps.contains p) then .error (some expectedCollision) else .next

theorem spec_iff (deps dev : List String) :
    requireCode deps dev = .error (some 2308) ↔ Shared deps dev := by
  simp [requireCode, Shared, expectedCollision]

theorem detects (deps dev : List String) :
    check deps dev = .error none ↔ Shared deps dev := by
  rw [← overlap_iff]
  cases h : overlap deps dev <;> simp [check, h, lineFailure]

theorem code_missing (deps dev : List String) :
    check deps dev ≠ requireCode deps dev ↔ Shared deps dev := by
  by_cases yes : Shared deps dev
  · simp [(detects deps dev).mpr yes, (spec_iff deps dev).mpr yes, yes]
  · have disjoint : ∀ p ∈ dev, p ∉ deps := by simpa [Shared] using yes
    simp [check, requireCode, (no_conflict deps dev).mpr disjoint, yes]
    exact disjoint

theorem any_duplicate (p : String) :
    check [p] [p] = .error none ∧ requireCode [p] [p] = .error (some 2308) :=
  ⟨(detects _ _).mpr ⟨p, by simp⟩, (spec_iff _ _).mpr ⟨p, by simp⟩⟩

theorem absent_from_tables : expectedCollision ∈ official ∧ expectedCollision ∉ registry := by
  rw [difference]
  decide

end Emela.ManifestCheck
