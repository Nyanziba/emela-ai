import Std

/-! [dyn.with], [dyn.error], [dyn.defect]. Inputs are already in the
initialization order determined by the dependency checker. Each instance
represents a single successful allocation or a failing init. Releases
finish, except that they can report a defect. Exhaustion, host termination
and resource exhaustion are outside these assumptions. -/
namespace Emela.Unwind

inductive Exit where
  | value (v : Nat)
  | failed (tag : Nat)
  | interrupted
  | defect (primary : Nat) (notes : List Nat)
  deriving DecidableEq, Repr

structure Handler where
  id : Nat
  initFailure : Option Nat
  releaseDefect : Option Nat
  deriving DecidableEq, Repr

structure Run where
  released : List Nat
  bodyRan : Bool
  outcome : Exit
  deriving Repr, DecidableEq

def note : Exit → Nat → Exit
  | .defect first notes, d => .defect first (notes ++ [d])
  | _, d => .defect d []

def finish (e : Exit) (ds : List Nat) : Exit :=
  match e, ds with
  | .defect first notes, more => .defect first (notes ++ more)
  | e, [] => e
  | _, d :: tail => .defect d tail

def unwind : List Handler → Exit → Exit
  | [], e => e
  | h :: rest, e =>
    let next := match h.releaseDefect with
      | none => e
      | some d => note e d
    unwind rest next

theorem first_defect (e : Exit) (d : Nat) (rest : List Nat) :
    finish (note e d) rest = finish e (d :: rest) := by
  cases e <;> simp [note, finish, List.append_assoc]

theorem unwind_summary (stack : List Handler) (e : Exit) :
    unwind stack e = finish e (stack.filterMap Handler.releaseDefect) := by
  induction stack generalizing e with
  | nil => cases e <;> simp [unwind, finish]
  | cons h hs ih =>
    cases hd : h.releaseDefect <;> simp [unwind, hd, ih, first_defect]

theorem body_defect_wins (stack : List Handler) (first : Nat) (notes : List Nat) :
    unwind stack (.defect first notes) =
      .defect first (notes ++ stack.filterMap Handler.releaseDefect) := by
  rw [unwind_summary]
  rfl

theorem release_overrides (stack : List Handler) (d : Nat) (ds : List Nat)
    (h : stack.filterMap Handler.releaseDefect = d :: ds) (tag : Nat) :
    unwind stack (.failed tag) = .defect d ds ∧
    unwind stack .interrupted = .defect d ds ∧
    unwind stack (.value tag) = .defect d ds := by
  simp [unwind_summary, finish, h]

/-- Accumulate initialized handlers on a stack. Only a successful init pushes. -/
def enter (body : Exit) : List Handler → List Handler → Run
  | [], stack => ⟨stack.map Handler.id, true, unwind stack body⟩
  | h :: more, stack =>
    match h.initFailure with
    | some tag => ⟨stack.map Handler.id, false, unwind stack (.failed tag)⟩
    | none => enter body more (h :: stack)

def execute (arguments : Option Nat) (body : Exit) (hs : List Handler) : Run :=
  match arguments with
  | some tag => ⟨[], false, .failed tag⟩
  | none => enter body hs []

theorem arguments_failed (hs : List Handler) (body : Exit) (tag : Nat) :
    execute (some tag) body hs = ⟨[], false, .failed tag⟩ := rfl

theorem enter_prefix (body : Exit) (good rest stack : List Handler)
    (ok : ∀ h ∈ good, h.initFailure = none) :
    enter body (good ++ rest) stack = enter body rest (good.reverse ++ stack) := by
  induction good generalizing stack with
  | nil => rfl
  | cons h hs ih =>
    have hd := ok h (by simp)
    have tl : ∀ j ∈ hs, j.initFailure = none := fun j mem => ok j (by simp [mem])
    simp [enter, hd, ih _ tl, List.reverse_cons, List.append_assoc]

theorem init_failed (body : Exit) (good rest : List Handler) (bad : Handler) (tag : Nat)
    (ok : ∀ h ∈ good, h.initFailure = none) (err : bad.initFailure = some tag) :
    execute none body (good ++ bad :: rest) =
      ⟨good.reverse.map Handler.id, false,
       finish (.failed tag) (good.reverse.filterMap Handler.releaseDefect)⟩ := by
  rw [execute, enter_prefix body good _ _ ok]
  simp [enter, err, unwind_summary]

theorem all_initialized (body : Exit) (hs : List Handler)
    (ok : ∀ h ∈ hs, h.initFailure = none) :
    execute none body hs =
      ⟨hs.reverse.map Handler.id, true, finish body (hs.reverse.filterMap Handler.releaseDefect)⟩ := by
  have h := enter_prefix body hs [] [] ok
  simp only [List.append_nil] at h
  rw [execute, h]
  simp [enter, unwind_summary]

end Emela.Unwind
