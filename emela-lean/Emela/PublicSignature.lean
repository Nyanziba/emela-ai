import Emela.Checker
import Emela.DiagnosticCodes

/-! W3003 on a function with a resolved type and a source location.
    Visibility of the inferred effect and error sets is an input. -/
namespace Emela.PublicSignature
open Checker DiagnosticRules

structure Facts where
  localModule : Bool
  exported : Bool
  body : Bool
  typed : Bool
  annotated : Bool
  fails : Bool
  uses : Bool

def clauses (f : Facts) :=
  omittedClauses f.localModule f.exported f.body f.typed f.annotated f.fails f.uses

def warn (f : Facts) := !(clauses f).isEmpty

theorem registered : (lintCode, none) ∈ bindings ∧ lintCode = 13003 := by decide

theorem trigger (f : Facts) :
    warn f = true ↔ f.localModule ∧ f.exported ∧ f.body ∧
      (f.typed = false ∨ f.annotated = false ∧ f.uses) := by
  rcases f with ⟨l, p, b, t, a, e, r⟩
  cases l <;> cases p <;> cases b <;> cases t <;> cases a <;> cases e <;> cases r <;> decide

theorem fails_iff (f : Facts) :
    "fails" ∈ clauses f ↔ f.localModule ∧ f.exported ∧ f.body ∧ f.typed = false ∧ f.fails := by
  rcases f with ⟨l, p, b, t, a, e, r⟩
  cases l <;> cases p <;> cases b <;> cases t <;> cases a <;> cases e <;> cases r <;> decide

theorem uses_iff (f : Facts) :
    "uses" ∈ clauses f ↔ f.localModule ∧ f.exported ∧ f.body ∧ f.annotated = false ∧ f.uses := by
  rcases f with ⟨l, p, b, t, a, e, r⟩
  cases l <;> cases p <;> cases b <;> cases t <;> cases a <;> cases e <;> cases r <;> decide

def insert (f : Facts) : Facts :=
  { f with typed := f.typed || (clauses f).contains "return",
           annotated := f.annotated || (clauses f).contains "uses" }

theorem fixed (f : Facts) : warn (insert f) = false := by
  rcases f with ⟨l, p, b, t, a, e, r⟩
  cases l <;> cases p <;> cases b <;> cases t <;> cases a <;> cases e <;> cases r <;> decide

theorem idempotent (f : Facts) : insert (insert f) = insert f := by
  have empty : clauses (insert f) = [] := by
    simpa [warn] using fixed f
  have stable (g : Facts) (h : clauses g = []) : insert g = g := by
    simp [insert, h]
  exact stable _ empty

end Emela.PublicSignature
