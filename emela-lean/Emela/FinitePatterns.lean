import Emela.Scalars

/-! Candidate for finite integer literals. Its work depends on the number
of patterns. In particular no list of size 2^32 or 2^64 is constructed.
The proofs use List.finRange, while the decision procedure only counts
the distinct literal values that are actually present. -/
namespace Emela.FinitePatterns
open Matching Scalars

variable {n : Nat}

def distinct : List (Option (Fin n)) → List (Fin n)
  | [] => []
  | none :: ps => distinct ps
  | some x :: ps =>
    let rest := distinct ps
    if x ∈ rest then rest else x :: rest

theorem nodup (ps : List (Option (Fin n))) : (distinct ps).Nodup := by
  induction ps with
  | nil => simp [distinct]
  | cons p ps ih =>
    cases p with
    | none => exact ih
    | some x =>
      rw [distinct]
      dsimp only
      split
      · exact ih
      · exact List.nodup_cons.mpr ⟨by assumption, ih⟩

theorem present (ps : List (Option (Fin n))) (v : Fin n) :
    v ∈ distinct ps ↔ some v ∈ ps := by
  induction ps generalizing v with
  | nil => simp [distinct]
  | cons p ps ih =>
    cases p with
    | none => simp [distinct, ih]
    | some x =>
      by_cases h : x ∈ distinct ps
      · have hx := ih x
        simp only [distinct, h, ↓reduceIte, ih, List.mem_cons, Option.some.injEq]
        exact ⟨Or.inr, fun a => a.elim (fun eq => eq.symm ▸ (hx.mp h)) id⟩
      · simp [distinct, h, ih]

theorem fresh_iff (ps : List (Option (Fin n))) :
    (distinct ps).length < n ↔ ∃ v : Fin n, some v ∉ ps := by
  constructor
  · intro short
    apply Classical.byContradiction
    intro h
    have sub : List.finRange n ⊆ distinct ps := by
      intro v _
      exact (present ps v).mpr (Classical.byContradiction (fun miss => h ⟨v, miss⟩))
    have len := (List.nodup_finRange n).length_le_of_subset sub
    rw [List.length_finRange] at len
    omega
  · rintro ⟨v, missing⟩
    have more : (v :: distinct ps).Nodup :=
      List.nodup_cons.mpr ⟨mt (present ps v).mp missing, nodup _⟩
    have sub : v :: distinct ps ⊆ List.finRange n := fun {_} _ => List.mem_finRange _
    have len := more.length_le_of_subset sub
    rw [List.length_cons, List.length_finRange] at len
    exact len

def test (ps : List (Option (Fin n))) (q : Option (Fin n)) : Bool :=
  if none ∈ ps then false else
    match q with
    | none => decide ((distinct ps).length < n)
    | some x => decide (some x ∉ ps)

theorem remaining (ps : List (Option (Fin n))) (x : Fin n) :
    (∀ p ∈ ps, (ordinary (Fin n)).accepts p x = false) ↔ none ∉ ps ∧ some x ∉ ps := by
  constructor
  · intro free
    exact ⟨fun h => by simpa [ordinary] using free none h,
      fun h => by simpa [ordinary] using free (some x) h⟩
  · rintro ⟨no, unused⟩ p mem
    cases p with
    | none => exact False.elim (no mem)
    | some v =>
      have h : x ≠ v := fun eq => unused (eq ▸ mem)
      simp [ordinary, h]

theorem correct (ps : List (Option (Fin n))) (q : Option (Fin n)) :
    test ps q = true ↔ Useful (ordinary (Fin n)) ps q := by
  simp only [Useful, remaining]
  by_cases h : none ∈ ps
  · simp [test, h]
  · cases q <;> simp [test, h, fresh_iff, ordinary]

def solver (n : Nat) : Solver (ordinary (Fin n)) := ⟨test, correct⟩

theorem same_as_enumeration (ps : List (Option (Fin n))) (q : Option (Fin n)) :
    test ps q = (finiteSolver n).test ps q := by
  apply Bool.eq_iff_iff.mpr
  rw [correct, (finiteSolver n).correct]

theorem exact (arms : List (Arm (Option (Fin n)))) :
    exhaustive (solver n) arms = true ↔
      ∀ v guard, (first (ordinary (Fin n)) arms v guard).isSome = true :=
  first_exists _ _

theorem all_literals (n : Nat) :
    exhaustive (solver n) (literals n) = true ∧
    (warnings (solver n) [] (literals n ++ [wildcard (Fin n)]))[(literals n).length]? =
      some true := by
  constructor
  · exact (exact _).mpr ((first_exists _ _).mp (enumerated n))
  · exact (redundant_iff _ _ _ _).mpr ((redundant_iff _ _ _ _).mp (unreachable_wildcard n).1)

end Emela.FinitePatterns
