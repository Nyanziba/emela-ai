import Emela.Matching

/-! [fn.match]. Exact and prefix lengths when element subpatterns are
wildcards or bindings. The last constructor stands for an infinite tail. -/
namespace Emela.ListPatterns
open Matching Checker

inductive Pat where
  | wild
  | list (k : Nat) (rest : Bool)
  deriving DecidableEq, Repr

def lengths : Domain Nat Pat where
  accepts p n := match p with
    | .wild => true
    | .list k rest => if rest then decide (k ≤ n) else decide (k = n)
  any := .wild
  universal _ := rfl

def threshold : Pat → Nat
  | .wild => 0
  | .list k rest => listThreshold k rest

def cutoff : List Pat → Nat
  | [] => 0
  | p :: ps => max (threshold p) (cutoff ps)

theorem covered (p : Pat) (ps : List Pat) (mem : p ∈ ps) : threshold p ≤ cutoff ps := by
  induction ps with
  | nil => contradiction
  | cons a ps ih =>
    rw [cutoff]
    rcases List.mem_cons.mp mem with eq | later
    · subst a; omega
    · have h := ih later; omega

def covers (cap n : Nat) : Pat → Bool
  | .wild => true
  | .list k rest => listCovers k n rest (decide (n = cap))

theorem collapse (p : Pat) (cap n : Nat) (ok : threshold p ≤ cap) :
    covers cap (min n cap) p = lengths.accepts p n := by
  cases p with
  | wild => rfl
  | list k rest =>
    apply Bool.eq_iff_iff.mpr
    cases rest <;> simp [threshold, listThreshold, covers, lengths, listCovers] at * <;> omega

theorem boundary (p : Pat) (cap n : Nat) (ok : threshold p ≤ cap) (small : n ≤ cap) :
    covers cap n p = lengths.accepts p n := by
  simpa only [Nat.min_eq_left small] using collapse p cap n ok

def search (ps : List Pat) (q : Pat) : Bool :=
  let cap := cutoff (q :: ps)
  (List.range (cap + 1)).any fun n => covers cap n q && ps.all fun p => !covers cap n p

theorem exact (ps : List Pat) (q : Pat) : search ps q = true ↔ Useful lengths ps q := by
  simp only [search, List.any_eq_true, List.mem_range, Bool.and_eq_true, List.all_eq_true,
    Bool.not_eq_true']
  have hq := covered q (q :: ps) (by simp)
  have hp (p : Pat) (mem : p ∈ ps) := covered p (q :: ps) (by simp [mem])
  constructor
  · rintro ⟨n, inRange, a, b⟩
    refine ⟨n, (boundary _ _ n hq (by omega)).symm.trans a, ?_⟩
    intro p mem
    exact (boundary _ _ n (hp p mem) (by omega)).symm.trans (b p mem)
  · rintro ⟨n, a, b⟩
    refine ⟨min n (cutoff (q::ps)), by omega, (collapse q _ n hq).trans a, ?_⟩
    intro p mem
    exact (collapse _ _ n (hp p mem)).trans (b p mem)

def solver : Solver lengths := ⟨search, exact⟩

theorem all_lists {α : Type} (item : α) (arms : List (Arm Pat)) :
    exhaustive solver arms = true ↔
      ∀ (xs : List α) guard, (first lengths arms xs.length guard).isSome = true := by
  rw [first_exists]
  exact ⟨fun h xs => h xs.length, fun h n guard => by
    simpa only [List.length_replicate] using h (List.replicate n item) guard⟩

end Emela.ListPatterns
