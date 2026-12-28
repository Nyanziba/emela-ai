import Emela.IntegerVars

/-! A functional table for variable-only unification followed by a
primitive mismatch. Union by rank with ties to the right models ena
0.14.4, without parent pointers or path compression. -/
namespace Emela.Unions
open IntegerVars InferenceRules

structure Table where
  rep : Classes
  rank : Nat → Nat
  marks : List Nat

def fresh (m : List Nat) : Table := ⟨id, fun _ => 0, m⟩

def winner (s : Table) (x y : Nat) :=
  representative (s.rank (s.rep x)) (s.rank (s.rep y)) (s.rep x) (s.rep y)

def rename (a b r v : Nat) := if v = a ∨ v = b then r else v

def merge (s : Table) (x y : Nat) : Table :=
  let a := s.rep x
  let b := s.rep y
  let r := winner s x y
  let promote := a ≠ b ∧ s.rank a = s.rank b
  ⟨rename a b r ∘ s.rep,
   fun v => if v = r ∧ promote then s.rank v + 1 else s.rank v,
   after s.rep s.marks x y r⟩

def Canonical (s : Table) := ∀ n, s.rep (s.rep n) = s.rep n

theorem chooses_root (s : Table) (x y : Nat) :
    winner s x y = s.rep x ∨ winner s x y = s.rep y := by
  unfold winner representative
  split <;> simp

theorem merge_classes (s : Table) (x y v : Nat) :
    (merge s x y).rep v = if s.rep v = s.rep x ∨ s.rep v = s.rep y then winner s x y else s.rep v :=
  rfl

theorem preserves_classes (s : Table) (x y : Nat) : Coarser s.rep (merge s x y).rep := by
  intro i j eq
  rw [merge_classes, merge_classes, eq]

theorem root_wins (s : Table) (h : Canonical s) (x y : Nat) :
    (merge s x y).rep (winner s x y) = winner s x y := by
  rw [merge_classes]
  have eq : s.rep (winner s x y) = winner s x y := by
    rcases chooses_root s x y with left | right
    · rw [left, h]
    · rw [right, h]
  rw [eq]
  split <;> rfl

theorem canonical (s : Table) (h : Canonical s) (x y : Nat) :
    Canonical (merge s x y) := by
  intro v
  have e := merge_classes s x y v
  split at e
  · rw [e, root_wins s h]
  · rename_i ne
    rw [e, merge_classes, h, ite_eq_right ne]

abbrev Ops := List (Nat × Nat)

def run : Table → Ops → Table
  | s, [] => s
  | s, (x,y) :: rest => run (merge s x y) rest

theorem trace (p : Classes) (m : List Nat) (s : Table) (ops : Ops)
    (h : Canonical s) (past : Prefix p m s.rep s.marks) :
    Prefix p m (run s ops).rep (run s ops).marks := by
  induction ops generalizing s with
  | nil => exact past
  | cons pair ops ih =>
    rcases pair with ⟨x,y⟩
    refine ih (merge s x y) (canonical s h x y)
      (.step past x y (winner s x y) (preserves_classes s x y) ?_ ?_)
    · rw [root_wins s h, merge_classes, ite_eq_left (Or.inl rfl)]
    · rw [root_wins s h, merge_classes, ite_eq_left (Or.inr rfl)]

theorem initial_trace (m : List Nat) (ops : Ops) :
    Prefix id m (run (fresh m) ops).rep (run (fresh m) ops).marks :=
  trace id m (fresh m) ops (fun _ => rfl) .start

theorem primitive_after_commit (m : List Nat) (ops : Ops) (v : Nat) (ty : Prim) :
    let s := run (fresh m) ops
    bindable (restricted s.rep s.marks v) ty = bindable (restricted s.rep m v) ty :=
  (candidate _ _ _ _ (initial_trace m ops) v ty).1

def trial : Table → Ops → Table
  | s, [] => s
  | s, (x, y) :: rest => trial {merge s x y with marks := s.marks} rest

theorem lockstep (s : Table) (m : List Nat) (ops : Ops) :
    trial {s with marks := m} ops = {run s ops with marks := m} := by
  induction ops generalizing s with
  | nil => rfl
  | cons pair rest ih =>
    rcases pair with ⟨x,y⟩
    exact ih (merge s x y)

theorem decision (m : List Nat) (ops : Ops) (v : Nat) (ty : Prim) :
    let old := run (fresh m) ops
    let updated := trial (fresh m) ops
    let reset := rollback id updated.marks
    (old.rep = updated.rep ∧ old.rank = updated.rank) ∧
    bindable (restricted updated.rep updated.marks v) ty =
      bindable (restricted old.rep old.marks v) ty ∧
    bindable (restricted reset.1 reset.2 v) ty = bindable (restricted id m v) ty := by
  have h : trial (fresh m) ops = {run (fresh m) ops with marks := m} := lockstep (fresh m) m ops
  dsimp only
  rw [h]
  exact ⟨⟨rfl, rfl⟩, (primitive_after_commit m ops v ty).symm, rfl⟩

end Emela.Unions
