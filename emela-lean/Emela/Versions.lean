import Std

/-! [module.pome]. Build-list selection after successful manifest reads.
A package is its canonical path id and a rank respects the version order.
The transition relation records finite completions of the work queue. -/
namespace Emela.Versions

structure Request where
  package : Nat
  rank : Nat
  deriving DecidableEq, Repr

abbrev Dependencies := Request → List Request

inductive Reached (roots : List Request) (deps : Dependencies) : Request → Prop
  | root {r : Request} (h : r ∈ roots) : Reached roots deps r
  | child {r c : Request} (parent : Reached roots deps r) (h : c ∈ deps r) : Reached roots deps c

/-- Seen, pending queue, final visited set. Revisited pairs are skipped.
New versions are expanded even when selection already has a larger version. -/
inductive Visit (deps : Dependencies) : List Request → List Request → List Request → Prop
  | done (seen) : Visit deps seen [] seen
  | skip {seen queue out r} (known : r ∈ seen)
      (rest : Visit deps seen queue out) : Visit deps seen (r :: queue) out
  | visit {seen queue out r} (fresh : r ∉ seen)
      (rest : Visit deps (r :: seen) (queue ++ deps r) out) : Visit deps seen (r :: queue) out

variable {deps : Dependencies} {seen queue out : List Request}

theorem keeps (run : Visit deps seen queue out) :
    (∀ r ∈ seen, r ∈ out) ∧ (∀ r ∈ queue, r ∈ out) := by
  induction run with
  | done => simp
  | skip known _ ih =>
    exact ⟨ih.1, by
      intro r h
      rcases List.mem_cons.mp h with rfl | h
      · exact ih.1 _ known
      · exact ih.2 _ h⟩
  | visit _ _ ih =>
    constructor
    · exact fun r h => ih.1 r (List.mem_cons_of_mem _ h)
    · intro r h
      rcases List.mem_cons.mp h with rfl | h
      · exact ih.1 _ (List.mem_cons_self ..)
      · exact ih.2 _ (List.mem_append_left _ h)

theorem closed (run : Visit deps seen queue out) :
    ∀ r ∈ out, r ∉ seen → ∀ c ∈ deps r, c ∈ out := by
  induction run with
  | done => intro r mem absent; contradiction
  | skip _ _ ih => exact ih
  | @visit seen queue out next _ rest ih =>
    intro r member fresh c child
    by_cases h : r = next
    · subst r
      exact (keeps rest).2 c (List.mem_append_right _ child)
    · exact ih r member (by simp [h, fresh]) c child

theorem reached_only (roots : List Request) (run : Visit deps seen queue out)
    (past : ∀ r ∈ seen, Reached roots deps r)
    (pending : ∀ r ∈ queue, Reached roots deps r) : ∀ r ∈ out, Reached roots deps r := by
  induction run with
  | done => exact past
  | skip _ _ ih => exact ih past (fun r h => pending r (List.mem_cons_of_mem _ h))
  | visit _ _ ih =>
    have parent := pending _ (List.mem_cons_self ..)
    apply ih
    · intro r h
      rcases List.mem_cons.mp h with rfl | h
      · exact parent
      · exact past r h
    · intro r h
      rcases List.mem_append.mp h with h | h
      · exact pending r (List.mem_cons_of_mem _ h)
      · exact .child parent h

theorem reach_iff (roots : List Request) (run : Visit deps [] roots out) (r : Request) :
    r ∈ out ↔ Reached roots deps r := by
  constructor
  · exact reached_only roots run (by simp) (fun _ h => .root h) _
  · intro h
    induction h with
    | root mem => exact (keeps run).2 _ mem
    | child _ h ih => exact closed run _ ih (by simp) _ h

/-- 0 is absent. A selected rank v is encoded as v + 1. -/
def bump (p current : Nat) (r : Request) : Nat :=
  if r.package = p ∧ current < r.rank + 1 then r.rank + 1 else current

def select (rs : List Request) (p : Nat) : Nat := rs.foldl (bump p) 0

theorem bound (rs : List Request) (p start limit : Nat) :
    rs.foldl (bump p) start ≤ limit ↔
    start ≤ limit ∧ ∀ r ∈ rs, r.package = p → r.rank + 1 ≤ limit := by
  induction rs generalizing start with
  | nil => simp
  | cons r rs ih =>
    rw [List.foldl_cons, ih]
    simp only [List.forall_mem_cons]
    unfold bump
    split <;> grind

theorem least (roots : List Request) (run : Visit deps [] roots out) (p n : Nat) :
    select out p ≤ n ↔ ∀ r, Reached roots deps r → r.package = p → r.rank + 1 ≤ n := by
  simp only [select, bound, Nat.zero_le, true_and, reach_iff roots run]

theorem order_independent (a b : List Request) (p : Nat)
    (same : ∀ r, r ∈ a ↔ r ∈ b) : select a p = select b p := by
  have h : ∀ n, select a p ≤ n ↔ select b p ≤ n := by
    intro n
    simp only [select, bound, same]
  exact Nat.le_antisymm ((h _).mpr (Nat.le_refl _)) ((h _).mp (Nat.le_refl _))

theorem selected_witness (rs : List Request) (p : Nat) (nonempty : select rs p ≠ 0) :
    ∃ r ∈ rs, r.package = p ∧ select rs p = r.rank + 1 := by
  have upper := ((bound rs p 0 (select rs p)).mp (Nat.le_refl _)).2
  apply Classical.byContradiction
  intro absent
  have smaller : select rs p ≤ select rs p - 1 := by
    apply (bound rs p 0 _).mpr
    refine ⟨Nat.zero_le _, ?_⟩
    intro r h e
    have le := upper r h e
    have ne : select rs p ≠ r.rank + 1 := fun eq => absent ⟨r, h, e, eq⟩
    omega
  omega

/-- A finite list covering reachable requests is sufficient. No topological
ordering is assumed. Revisits consume queue entries, and each fresh visit
strictly decreases the number of still available requests. -/
theorem completes (roots : List Request) (budget seen queue : List Request)
    (covers : ∀ r, Reached roots deps r → r ∈ seen ∨ r ∈ budget)
    (pending : ∀ r ∈ queue, Reached roots deps r) :
    ∃ out, Visit deps seen queue out := by
  cases queue with
  | nil => exact ⟨seen, .done seen⟩
  | cons r qs =>
    have tailOK := fun q (h : q ∈ qs) => pending q (List.mem_cons_of_mem r h)
    by_cases seenR : r ∈ seen
    · obtain ⟨result, run⟩ := completes roots budget seen qs covers tailOK
      exact ⟨result, .skip seenR run⟩
    · have member := pending r (List.mem_cons_self ..)
      have fresh : r ∈ budget := (covers r member).resolve_left seenR
      have left : ∀ q, Reached roots deps q → q ∈ r :: seen ∨ q ∈ budget.erase r := by
        intro q h
        by_cases same : q = r
        · exact .inl (List.mem_cons.mpr (.inl same))
        · rcases covers q h with a | b
          · exact .inl (List.mem_cons_of_mem _ a)
          · exact .inr ((List.mem_erase_of_ne same).mpr b)
      have next : ∀ q ∈ qs ++ deps r, Reached roots deps q := by
        intro q h
        rcases List.mem_append.mp h with h | h
        · exact tailOK q h
        · exact .child member h
      obtain ⟨result, run⟩ := completes roots (budget.erase r) (r :: seen) (qs ++ deps r) left next
      exact ⟨result, .visit seenR run⟩
termination_by (budget.length, queue.length)
decreasing_by
  · apply Prod.Lex.right
    simp_all
  · have pos := List.length_pos_of_mem fresh
    rw [List.length_erase_of_mem fresh]
    exact Prod.Lex.left _ _ (by omega)

theorem finite_iff (roots : List Request) :
    (∃ out, Visit deps [] roots out) ↔
    ∃ all : List Request, ∀ r, Reached roots deps r → r ∈ all := by
  constructor
  · rintro ⟨out, run⟩
    exact ⟨out, fun r => (reach_iff roots run r).mpr⟩
  · rintro ⟨all, cover⟩
    exact completes roots all [] roots (fun r h => .inr (cover r h)) (fun _ h => .root h)

theorem unique_selection (roots a b : List Request)
    (ha : Visit deps [] roots a) (hb : Visit deps [] roots b) : select a = select b := by
  funext p
  exact order_independent a b p (fun r => (reach_iff roots ha r).trans (reach_iff roots hb r).symm)

theorem finite_least (roots all : List Request)
    (cover : ∀ r, Reached roots deps r → r ∈ all) :
    ∃ out, Visit deps [] roots out ∧
      ∀ p n, select out p ≤ n ↔ ∀ r, Reached roots deps r → r.package = p → r.rank + 1 ≤ n := by
  obtain ⟨out, run⟩ := (finite_iff (deps := deps) roots).mpr ⟨all, cover⟩
  exact ⟨out, run, least roots run⟩

end Emela.Versions
