import Std

/-!
Functional transcription of Rootstock.Line.push and .shift. Cell writes are
one atomic transition here. The size counter is mathematical, so refinement
to the native counter additionally requires that no increment overflows.
-/
set_option autoImplicit false

namespace Emela

structure Line (α : Type) where
  front : List α
  back : List α
  size : Nat
  deriving Repr, DecidableEq

namespace Line

variable {α : Type}

def empty : Line α := ⟨[], [], 0⟩

def view (q : Line α) : List α := q.front ++ q.back.reverse

def Valid (q : Line α) : Prop :=
  q.size = q.view.length ∧ (q.front = [] → q.back = [])

def push (q : Line α) (x : α) : Line α :=
  if q.size = 0 then ⟨[x], q.back, q.size + 1⟩
  else ⟨q.front, x :: q.back, q.size + 1⟩

def shift (q : Line α) : Option (α × Line α) :=
  match q.front with
  | [] => none
  | x :: [] => some (x, ⟨q.back.reverse, [], q.size - 1⟩)
  | x :: y :: ys => some (x, ⟨y :: ys, q.back, q.size - 1⟩)

theorem valid_empty : Valid (empty : Line α) := by simp [Valid, empty, view]

theorem zero_iff_empty (q : Line α) (h : Valid q) :
    q.size = 0 ↔ q.front = [] ∧ q.back = [] := by
  rw [h.1]
  simp [view]

theorem push_spec (q : Line α) (x : α) (h : Valid q) :
    (q.push x).Valid ∧ (q.push x).view = q.view ++ [x] ∧
      (q.push x).size = q.size + 1 := by
  obtain ⟨f, b, n⟩ := q
  by_cases hz : n = 0
  · obtain ⟨hf, hb⟩ := (zero_iff_empty _ h).mp hz
    simp only at hf hb
    simp [push, hz, hf, hb, Valid, view]
  · have hn := h.1
    have hf : f ≠ [] := by
      intro e
      have hb : b = [] := h.2 e
      exact hz ((zero_iff_empty _ h).mpr ⟨e, hb⟩)
    simp [view] at hn
    simp [push, hz, hf, Valid, view, List.append_assoc]
    omega

theorem shift_spec (q : Line α) (h : Valid q) :
    match q.shift with
    | none => q.view = [] ∧ q.size = 0
    | some (x, rest) =>
      rest.Valid ∧ q.view = x :: rest.view ∧ q.size = rest.size + 1 := by
  obtain ⟨f, b, n⟩ := q
  obtain ⟨hn, hf⟩ := h
  cases f with
  | nil =>
    have hb : b = [] := hf rfl
    simp [hb, view] at hn
    simp [shift, view, hb, hn]
  | cons x xs =>
    cases xs with
    | nil =>
      simp [view] at hn
      simp [shift, view, Valid]
      omega
    | cons y ys =>
      simp [view] at hn
      simp [shift, view, Valid]
      omega

theorem shift_some {q rest : Line α} {x : α} (h : Valid q)
    (eq : q.shift = some (x, rest)) :
    rest.Valid ∧ q.view = x :: rest.view ∧ q.size = rest.size + 1 := by
  have hp := shift_spec q h
  rw [eq] at hp
  exact hp

theorem shift_none {q : Line α} (h : Valid q) (eq : q.shift = none) :
    q.view = [] ∧ q.size = 0 := by
  have hp := shift_spec q h
  rw [eq] at hp
  exact hp

/-- Omitting the front invariant would make the implementation lose data. -/
theorem size_equation_is_insufficient :
    let q : Line Nat := ⟨[], [7], 1⟩
    q.size = q.view.length ∧ q.shift = none ∧ q.view ≠ [] := by decide

end Line
end Emela
