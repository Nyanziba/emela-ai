import Emela.Matching

/-! For a single column of equalities and wildcards, the checker partitions
opaque values into the literals seen and one extra class, Other. It is
conservative when the original domain has no unmentioned values. -/
namespace Emela.Scalars
open Matching Checker

variable {α : Type} [DecidableEq α]

def ordinary (α : Type) [DecidableEq α] : Domain α (Option α) where
  accepts p x := match p with
    | none => true
    | some y => decide (x = y)
  any := none
  universal _ := rfl

def opaqueDomain (α : Type) [DecidableEq α] : Domain (Option α) (Option α) where
  accepts p x := match p with
    | none => true
    | some y => decide (x = some y)
  any := none
  universal _ := rfl

def split (ps : List (Option α)) : List (Option α) :=
  ((ps.filterMap id).eraseDups.map some) ++ (if other then [none] else [])

theorem literal_partition : Complete (opaqueDomain α) split := by
  intro ps x
  have unchanged : x ∈ split ps →
      ∃ y ∈ split ps, ∀ p ∈ ps, (opaqueDomain α).accepts p x = (opaqueDomain α).accepts p y :=
    fun h => ⟨x, h, fun _ _ => rfl⟩
  cases x with
  | none => exact unchanged (by simp [split, other])
  | some x =>
    by_cases seen : some x ∈ ps
    · apply unchanged
      simp [split, List.mem_filterMap, seen]
    · refine ⟨none, by simp [split, other], ?_⟩
      intro p mem
      cases p with
      | none => rfl
      | some v =>
        have different : x ≠ v := fun eq => seen (eq ▸ mem)
        simp [opaqueDomain, different]

def opaqueSolver (α : Type) [DecidableEq α] := enumerate split (literal_partition (α := α))

theorem opaque_iff (arms : List (Arm (Option α))) :
    exhaustive (opaqueSolver α) arms = true ↔ ∃ a ∈ arms, a.guarded = false ∧ a.pat = none := by
  rw [exhaustive_iff]
  constructor
  · intro all
    obtain ⟨a, mem, unguarded, ok⟩ := all none
    refine ⟨a, mem, unguarded, ?_⟩
    cases h : a.pat <;> simp [opaqueDomain, h] at ok ⊢
  · rintro ⟨a, mem, unguarded, h⟩ v
    exact ⟨a, mem, unguarded, by simp [opaqueDomain, h]⟩

theorem concrete_value (p : Option α) (v : α) :
    (opaqueDomain α).accepts p (some v) = (ordinary α).accepts p v := by
  cases p <;> simp [opaqueDomain, ordinary]

theorem opaque_sound (arms : List (Arm (Option α))) (all : exhaustive (opaqueSolver α) arms = true) :
    ∀ v guard, (first (ordinary α) arms v guard).isSome = true := by
  intro v guard
  have h := (first_exists _ arms).mp all (some v) guard
  simp only [first, concrete_value] at h
  exact h

theorem concrete_complete (arms : List (Arm (Option α))) (fresh : α)
    (notMentioned : ∀ a ∈ arms, a.pat ≠ some fresh)
    (covers : ∀ v guard, (first (ordinary α) arms v guard).isSome = true) :
    exhaustive (opaqueSolver α) arms = true := by
  have hit := covers fresh (fun _ => false)
  simp only [first, List.find?_isSome, Bool.and_eq_true, Bool.or_eq_true, Bool.not_eq_true'] at hit
  obtain ⟨a, mem, good, guard⟩ := hit
  apply (opaque_iff arms).mpr
  refine ⟨a, mem, by simpa using guard, ?_⟩
  cases h : a.pat with
  | none => rfl
  | some y =>
    have eq : fresh = y := by simpa [ordinary, h] using good
    exact False.elim (notMentioned a mem (by rw [eq, h]))

def finiteSolver (n : Nat) : Solver (ordinary (Fin n)) :=
  enumerate (fun _ => List.finRange n) (fun _ x => ⟨x, List.mem_finRange x, fun _ _ => rfl⟩)

def literals (n : Nat) : List (Arm (Option (Fin n))) :=
  (List.finRange n).map fun x => ⟨some x, false⟩

theorem enumerated (n : Nat) : exhaustive (finiteSolver n) (literals n) = true := by
  rw [exhaustive_iff]
  intro v
  refine ⟨⟨some v, false⟩, List.mem_map.mpr ⟨v, List.mem_finRange v, rfl⟩, rfl, ?_⟩
  simp [ordinary]

theorem phantom (n : Nat) : exhaustive (opaqueSolver (Fin n)) (literals n) = false := by
  rw [← Bool.not_eq_true, opaque_iff]
  simp [literals]

def wildcard (α : Type) : Arm (Option α) := ⟨none, false⟩

theorem unreachable_wildcard (n : Nat) :
    (warnings (finiteSolver n) [] (literals n ++ [wildcard (Fin n)]))[(literals n).length]? =
      some true ∧
    (warnings (opaqueSolver (Fin n)) [] (literals n ++ [wildcard (Fin n)]))[(literals n).length]? =
      some false := by
  have h₁ := enumerated n
  have h₂ := phantom n
  unfold exhaustive at h₁ h₂
  rw [scan, scan, List.nil_append]
  exact ⟨congrArg some h₁, congrArg some h₂⟩

theorem byte_gap :
    (∀ v guard, (first (ordinary (Fin 256)) (literals 256) v guard).isSome = true) ∧
    exhaustive (opaqueSolver (Fin 256)) (literals 256) = false ∧
    exhaustive (finiteSolver 256) (literals 256) = true := by
  exact ⟨(first_exists _ _).mp (enumerated 256), phantom 256, enumerated 256⟩

end Emela.Scalars
