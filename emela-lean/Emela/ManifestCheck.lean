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
  | some _ => .error (some emittedCollision)
  | none => .next

def requireCode (deps dev : List String) : Answer :=
  if dev.any (fun p => deps.contains p) then .error (some expectedCollision) else .next

theorem spec_iff (deps dev : List String) :
    requireCode deps dev = .error (some 2308) ↔ Shared deps dev := by
  simp [requireCode, Shared, expectedCollision]

theorem detects (deps dev : List String) :
    check deps dev = .error (some 2308) ↔ Shared deps dev := by
  rw [← overlap_iff]
  cases h : overlap deps dev <;> simp [check, h, emittedCollision]

theorem code_matches (deps dev : List String) :
    check deps dev = requireCode deps dev := by
  by_cases yes : Shared deps dev
  · exact ((detects _ _).mpr yes).trans ((spec_iff _ _).mpr yes).symm
  · have disjoint : ∀ p ∈ dev, p ∉ deps := by simpa [Shared] using yes
    simp [check, requireCode, (no_conflict deps dev).mpr disjoint]
    exact disjoint

def beforeFix (deps dev : List String) : Answer :=
  match overlap deps dev with
  | some _ => .error none
  | none => .next

theorem changed_exactly_on_duplicates (deps dev : List String) :
    beforeFix deps dev ≠ check deps dev ↔ Shared deps dev := by
  rw [← overlap_iff]
  cases h : overlap deps dev <;> simp [check, beforeFix, h]

theorem any_duplicate (p : String) :
    beforeFix [p] [p] = .error none ∧ check [p] [p] = .error (some 2308) := by
  simp [beforeFix, overlap, check, emittedCollision]

theorem collision_registered :
    emittedCollision = expectedCollision ∧ (emittedCollision, none) ∈ bindings := by decide

end Emela.ManifestCheck
