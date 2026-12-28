import Emela.Extracted

/-! [api.std.process], [dyn.error], [dyn.defect].
Observations retain the diagnostic channel. The default host exit status is zero. -/

namespace Emela.Entry
open Extracted

theorem exit_accepted (n m : Int) :
    exitCode n = some m ↔ 0 ≤ n ∧ n ≤ 255 ∧ n = m := by
  unfold exitCode
  split <;> simp <;> omega

theorem exit_rejected (n : Int) :
    exitCode n = none ↔ n < 0 ∨ 255 < n := by
  unfold exitCode
  split <;> simp_all <;> omega

theorem host_roundtrip (n : Int) : (exitWith n).getD 0 = n := by
  by_cases h : n = 0 <;> simp [exitWith, h]

inductive Outcome where
  | normal
  | chosen (n : Int)
  | error (msg : String)
  | defect (msg : String)
  deriving DecidableEq, Repr

inductive Diagnostic where
  | error (msg : String)
  | defect (msg : String)
  deriving DecidableEq, Repr

structure Observation where
  status : Int
  diagnostic : Option Diagnostic
  deriving DecidableEq, Repr

def observe : Outcome → Observation
  | .normal => ⟨0, none⟩
  | .chosen n => match exitCode n with
    | none => ⟨101, some (.defect "exit code out of range")⟩
    | some code => ⟨(exitWith code).getD 0, none⟩
  | .error msg => ⟨1, some (.error msg)⟩
  | .defect msg => ⟨101, some (.defect msg)⟩

theorem chosen_exact (n : Int) :
    observe (.chosen n) = ⟨n, none⟩ ↔ 0 ≤ n ∧ n ≤ 255 := by
  constructor
  · intro h
    by_cases valid : 0 ≤ n ∧ n ≤ 255
    · exact valid
    · have bad := (exit_rejected n).mpr (by omega)
      simp [observe, bad] at h
  · rintro ⟨lo, hi⟩
    have ok := (exit_accepted n n).mpr ⟨lo, hi, rfl⟩
    simp [observe, ok, host_roundtrip]

theorem chosen_outside (n : Int) (h : n < 0 ∨ 255 < n) :
    (observe (.chosen n)).status = 101 ∧ (observe (.chosen n)).diagnostic ≠ none := by
  simp [observe, (exit_rejected n).mpr h]

theorem collision (msg : String) :
    (observe (.chosen 1)).status = (observe (.error msg)).status ∧
    (observe (.chosen 101)).status = (observe (.defect msg)).status ∧
    observe (.chosen 1) ≠ observe (.error msg) ∧
    observe (.chosen 101) ≠ observe (.defect msg) := by
  simp [observe, exitCode, host_roundtrip]

end Emela.Entry
