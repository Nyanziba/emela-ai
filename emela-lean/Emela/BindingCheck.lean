import Emela.Checker
import Emela.DiagnosticRules

/-! [data.const], [fn.block] and [diag.list]. For one binding after type
resolution, none marks the entire pattern and some marks one const occurrence.
The coverage result and ordered list of resolved const spans are inputs. -/
namespace Emela.BindingCheck
open Checker

theorem whole_iff (failed total : Bool) (spans : List Nat) :
    none ∈ bindingSites failed total spans ↔ failed = false ∧ total = false := by
  cases failed <;> cases total <;> simp [bindingSites]

theorem location_iff (failed total : Bool) (spans : List Nat) (i : Nat) :
    some i ∈ bindingSites failed total spans ↔
      failed = false ∧ total = true ∧ i ∈ spans := by
  cases failed <;> cases total <;> simp [bindingSites]

theorem no_secondary_errors (total : Bool) (spans : List Nat) :
    bindingSites true total spans = [] := rfl

theorem accepted_iff (total : Bool) (spans : List Nat) :
    bindingSites false total spans = [] ↔ total = true ∧ spans = [] := by
  cases total <;> simp [bindingSites]

theorem all_occurrences (spans : List Nat) :
    (bindingSites false true spans).filterMap id = spans := by
  induction spans with
  | nil => rfl
  | cons i xs ih =>
    change (some i :: xs.map some).filterMap id = i :: xs
    rw [List.filterMap_cons, show (xs.map some).filterMap id = xs from ih]
    rfl

def previous (failed total : Bool) : List (Option Nat) :=
  if failed || total then [] else [none]

theorem changed_iff (failed total : Bool) (spans : List Nat) :
    bindingSites failed total spans ≠ previous failed total ↔
      failed = false ∧ total = true ∧ spans ≠ [] := by
  cases failed <;> cases total <;> simp [bindingSites, previous]

theorem registered :
    bindingCode = 3108 ∧ (bindingCode, none) ∈ DiagnosticRules.bindings := by decide

end Emela.BindingCheck
