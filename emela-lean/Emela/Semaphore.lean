import Std

/-! [task.semaphore]. One grant pass, with positive representable requests
and enough room for every legitimate release. A request's id distinguishes
equal-sized requests. The premise on a release says it was previously held. -/

namespace Emela.Semaphore

structure Request where
  id : Nat
  amount : Nat
  deriving Repr, DecidableEq

def total (qs : List Request) := (qs.map Request.amount).sum

structure Grant where
  served : List Request
  blocked : List Request
  remaining : Nat
  deriving Repr, DecidableEq

def grant (free : Nat) : List Request → Grant
  | [] => ⟨[], [], free⟩
  | r :: rs =>
    if r.amount ≤ free then
      let g := grant (free - r.amount) rs
      {g with served := r :: g.served}
    else ⟨[], r :: rs, free⟩

def Stalled (qs : List Request) (n : Nat) : Prop :=
  match qs with
  | [] => True
  | r :: _ => n < r.amount

theorem grant_spec (free : Nat) (qs : List Request) :
    let g := grant free qs
    g.served ++ g.blocked = qs ∧ total g.served + g.remaining = free ∧
    Stalled g.blocked g.remaining := by
  induction qs generalizing free with
  | nil => simp [grant, total, Stalled]
  | cons r rs ih =>
    simp only [grant]
    split
    · rename_i enough
      obtain ⟨order, spent, stop⟩ := ih (free - r.amount)
      have sum : ∀ t, total (r :: t) = r.amount + total t := by intro t; simp [total]
      simp only [List.cons_append, order, sum, stop, and_true, true_and]
      omega
    · rename_i short
      simp [total, Stalled, Nat.lt_of_not_ge short]

theorem cannot_skip (free : Nat) (r : Request) (rs : List Request) (h : free < r.amount) :
    grant free (r :: rs) = ⟨[], r :: rs, free⟩ := by
  simp [grant, Nat.not_le.mpr h]

theorem release_conserves (capacity held free returned : Nat) (qs : List Request)
    (inv : held + free = capacity) (heldBefore : returned ≤ held) :
    let g := grant (free + returned) qs
    (held - returned + total g.served) + g.remaining = capacity ∧ free + returned ≤ capacity := by
  have spent := (grant_spec (free + returned) qs).2.1
  dsimp only
  omega

inductive Attempt where
  | defect
  | denied
  | acquired (left : Nat)
  deriving DecidableEq, Repr

def attempt (capacity free n : Nat) (qs : List Request) : Attempt :=
  if n < 1 ∨ n > capacity then .defect
  else if qs.length > 0 ∨ free < n then .denied
  else .acquired (free - n)

theorem try_exact (cap free n : Nat) (qs : List Request) :
    attempt cap free n qs = .acquired (free - n) ↔
    0 < n ∧ n ≤ cap ∧ qs = [] ∧ n ≤ free := by
  cases qs <;> unfold attempt <;> split <;> simp_all <;> try omega
  all_goals split <;> simp_all <;> omega

theorem no_barging (cap free n : Nat) (r : Request) (rs : List Request)
    (v : 0 < n ∧ n ≤ cap) : attempt cap free n (r :: rs) = .denied := by
  simp [attempt]
  omega

end Emela.Semaphore
