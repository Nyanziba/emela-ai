import Emela.Line

/-! [task.queue]. The nonblocking operations with no pending waiters, under
the atomic cell model of Rootstock.Line. A receipt contains only successful
offers and takes. Closed queues may still discharge their contents. -/

namespace Emela.Queue
variable {α : Type}

structure State (α : Type) where
  closed : Bool
  items : Line α

def Valid (cap : Nat) (q : State α) : Prop :=
  q.items.Valid ∧ q.items.size ≤ cap

def empty : State α := ⟨false, Line.empty⟩

inductive Action (α : Type) where
  | offer (value : α)
  | take
  | close

structure Receipt (α : Type) where
  after : State α
  accepted : List α
  delivered : List α

def step (cap : Nat) (q : State α) : Action α → Receipt α
  | .offer v =>
    if q.closed = true ∨ q.items.size ≥ cap then ⟨q, [], []⟩
    else ⟨⟨false, q.items.push v⟩, [v], []⟩
  | .take =>
    match q.items.shift with
    | none => ⟨q, [], []⟩
    | some (v, rest) => ⟨⟨q.closed, rest⟩, [], [v]⟩
  | .close => ⟨{q with closed := true}, [], []⟩

def run (cap : Nat) (q : State α) : List (Action α) → Receipt α
  | [] => ⟨q, [], []⟩
  | a :: as =>
    let head := step cap q a
    let tail := run cap head.after as
    ⟨tail.after, head.accepted ++ tail.accepted, head.delivered ++ tail.delivered⟩

def Conserves (cap : Nat) (q : State α) (r : Receipt α) : Prop :=
  Valid cap r.after ∧ q.items.view ++ r.accepted = r.delivered ++ r.after.items.view

theorem offer_iff (cap : Nat) (q : State α) (x : α) :
    (step cap q (.offer x)).accepted = [x] ↔ q.closed = false ∧ q.items.size < cap := by
  rw [step]
  cases q.closed <;> by_cases b : q.items.size ≥ cap <;> simp [b] <;> omega

theorem step_conserves (cap : Nat) (q : State α) (a : Action α) (ok : Valid cap q) :
    Conserves cap q (step cap q a) := by
  cases a with
  | close => simpa [Conserves, step, Valid] using ok
  | offer x =>
    obtain ⟨inv, view, count⟩ := Line.push_spec _ x ok.1
    rw [step]
    split
    · simp [Conserves, ok]
    · rename_i fits
      have size : q.items.size + 1 ≤ cap := by omega
      simp [Conserves, Valid, inv, view, count, size]
  | take =>
    rw [step]
    cases h : q.items.shift with
    | none => simp [Conserves, ok]
    | some pair =>
      obtain ⟨x, rest⟩ := pair
      obtain ⟨inv, view, count⟩ := Line.shift_some ok.1 h
      have bound := ok.2
      have size : rest.size ≤ cap := by omega
      simp [Conserves, Valid, inv, view, size]

/-- Every finite trace is lossless and FIFO. The conclusion relates full
lists, not only their lengths or multisets. -/
theorem trace_conserves (cap : Nat) (q : State α) (actions : List (Action α))
    (ok : Valid cap q) : Conserves cap q (run cap q actions) := by
  induction actions generalizing q with
  | nil => simp [run, Conserves, ok]
  | cons a as ih =>
    obtain ⟨inv, e⟩ := step_conserves cap q a ok
    obtain ⟨last, f⟩ := ih _ inv
    unfold Conserves
    simp only [run]
    exact ⟨last, by rw [← List.append_assoc, e, List.append_assoc, f, List.append_assoc]⟩

theorem fifo (cap : Nat) (actions : List (Action α)) :
    let r := run cap empty actions
    r.accepted = r.delivered ++ r.after.items.view ∧ r.after.items.size ≤ cap := by
  have init : Valid cap (empty : State α) := ⟨Line.valid_empty, Nat.zero_le _⟩
  obtain ⟨h, eq⟩ := trace_conserves cap _ actions init
  exact ⟨eq, h.2⟩

theorem closed_step (cap : Nat) (q : State α) (a : Action α) (h : q.closed = true) :
    (step cap q a).after.closed = true ∧ (step cap q a).accepted = [] := by
  cases a with
  | close | offer => simp [step, h]
  | take =>
    rw [step]
    split <;> simp [h]

theorem close_idempotent (cap : Nat) (q : State α) :
    step cap (step cap q .close).after .close = step cap q .close := by rfl

theorem after_close (cap : Nat) (q : State α) (as : List (Action α)) (h : q.closed = true) :
    (run cap q as).after.closed = true ∧ (run cap q as).accepted = [] := by
  induction as generalizing q with
  | nil => simp [run, h]
  | cons a as ih =>
    obtain ⟨hc, emptyOffers⟩ := closed_step cap q a h
    obtain ⟨last, ha⟩ := ih _ hc
    simp [run, emptyOffers, last, ha]

theorem close_preserves_order (cap : Nat) (q : State α) (as : List (Action α))
    (ok : Valid cap q) :
    let r := run cap q (.close :: as)
    r.accepted = [] ∧ q.items.view = r.delivered ++ r.after.items.view := by
  have h := (after_close cap (step cap q .close).after as rfl).2
  have no : (run cap q (.close :: as)).accepted = [] := by simp [run, step] at h ⊢; exact h
  have eq := (trace_conserves cap q (.close :: as) ok).2
  rw [no, List.append_nil] at eq
  exact ⟨no, eq⟩

theorem bounded_counter (cap : Nat) (actions : List (Action α)) (h : cap ≤ 2147483647) :
    (run cap empty actions).after.items.size ≤ 2147483647 :=
  Nat.le_trans (fifo cap actions).2 h

end Emela.Queue
