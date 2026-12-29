import Emela.Matching

/-! Display of missing nullary constructors after the search has selected witnesses.
    A missing tag is distinct from a list without any witnesses. -/
namespace Emela.HiddenExamples
open Checker

def examples (tags : List (Bool × Nat)) : List (Option Nat) :=
  ((tags.take witnessLimit).map (fun p => visibleTag p.1 p.2)).foldl addExample []

theorem membership (item : Option Nat) (xs seen : List (Option Nat)) :
    item ∈ xs.foldl addExample seen ↔ item ∈ seen ∨ item ∈ xs := by
  induction xs generalizing seen with
  | nil => simp
  | cons x xs ih =>
    rw [List.foldl_cons, ih]
    simp only [addExample, List.contains_iff_mem, List.mem_cons]
    split
    · grind
    · simp only [List.mem_append, List.mem_singleton, or_assoc]

theorem dedup (xs seen : List (Option Nat)) (h : seen.Nodup) :
    (xs.foldl addExample seen).Nodup := by
  induction xs generalizing seen with
  | nil => exact h
  | cons x xs ih =>
    rw [List.foldl_cons]
    apply ih
    simp only [addExample, List.contains_iff_mem]
    split
    · exact h
    · simp [List.nodup_append, h]
      grind

theorem no_repeats (tags : List (Bool × Nat)) : (examples tags).Nodup :=
  dedup _ [] (by simp)

theorem visible_iff (tags : List (Bool × Nat)) (n : Nat) :
    some n ∈ examples tags ↔ (false, n) ∈ tags.take witnessLimit := by
  simp only [examples, membership, List.not_mem_nil, false_or, List.mem_map]
  constructor
  · rintro ⟨⟨hidden, k⟩, mem, eq⟩
    cases hidden <;> simp [visibleTag] at eq
    exact eq ▸ mem
  · intro mem
    exact ⟨(false, n), mem, rfl⟩

theorem wildcard_iff (tags : List (Bool × Nat)) :
    none ∈ examples tags ↔ ∃ n, (true, n) ∈ tags.take witnessLimit := by
  simp only [examples, membership, List.not_mem_nil, false_or, List.mem_map]
  constructor
  · rintro ⟨⟨hidden, k⟩, mem, eq⟩
    cases hidden
    · simp [visibleTag] at eq
    · exact ⟨k, mem⟩
  · rintro ⟨k, mem⟩
    exact ⟨(true, k), mem, rfl⟩

theorem preserves_empty (tags : List (Bool × Nat)) : examples tags = [] ↔ tags = [] := by
  cases tags with
  | nil => simp [examples]
  | cons p rest =>
    have mem : visibleTag p.1 p.2 ∈ examples (p :: rest) := by
      rw [examples, membership]
      simp [witnessLimit]
    exact iff_of_false (by intro h; simp [h] at mem) (by simp)

theorem bounded (tags : List (Bool × Nat)) : (examples tags).length ≤ exampleLimit := by
  have bound (xs seen : List (Option Nat)) :
      (xs.foldl addExample seen).length ≤ seen.length + xs.length := by
    induction xs generalizing seen with
    | nil => simp
    | cons x xs ih =>
      rw [List.foldl_cons, List.length_cons]
      refine Nat.le_trans (ih _) ?_
      unfold addExample
      split <;> simp <;> omega
  unfold examples
  refine Nat.le_trans (bound _ _) ?_
  simp [witnessLimit, exampleLimit]
  omega

end Emela.HiddenExamples
