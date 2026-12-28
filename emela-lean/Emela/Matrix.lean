import Emela.Matching

/-! A row is a tuple of constructor tags or wildcards. The number of
nullary constructors may vary by column. No enumeration of tuples is
required by the checker. Recursive fields and payloads are out of scope. -/
namespace Emela.Matrix
open Matching

def Value : List Nat → Type
  | [] => Unit
  | n :: ns => Fin n × Value ns

def Row : List Nat → Type
  | [] => Unit
  | n :: ns => Option (Fin n) × Row ns

def wild : (ds : List Nat) → Row ds
  | [] => ()
  | _ :: ds => (none, wild ds)

def covers {n : Nat} (p : Option (Fin n)) (x : Fin n) : Bool :=
  p.isNone || p == some x

def accepts : (ds : List Nat) → Row ds → Value ds → Bool
  | [], _, _ => true
  | _ :: ds, (h, ps), (x, xs) => covers h x && accepts ds ps xs

theorem all_wild (ds : List Nat) (x : Value ds) : accepts ds (wild ds) x = true := by
  induction ds with
  | nil => rfl
  | cons n ns ih =>
    change Fin n × Value ns at x
    obtain ⟨head, tail⟩ := x
    exact ih tail

def domain (ds : List Nat) : Domain (Value ds) (Row ds) :=
  ⟨accepts ds, wild ds, all_wild ds⟩

variable {n : Nat} {ds : List Nat}

def specialize (x : Fin n) (matrix : List (Row (n::ds))) : List (Row ds) :=
  matrix.filterMap fun (p, ps) => if covers p x then some ps else none

def defaults (matrix : List (Row (n::ds))) : List (Row ds) :=
  matrix.filterMap fun (p, ps) => if p.isNone then some ps else none

def hasCtor (x : Fin n) (matrix : List (Row (n::ds))) : Bool :=
  matrix.any fun (p, _) => p == some x

theorem missing_default (x : Fin n) (matrix : List (Row (n::ds))) (h : hasCtor x matrix = false) :
    specialize x matrix = defaults matrix := by
  have congr (f g : Row (n::ds) → Option (Row ds)) (rows : List (Row (n::ds)))
      (agree : ∀ r ∈ rows, f r = g r) : rows.filterMap f = rows.filterMap g := by
    induction rows with
    | nil => rfl
    | cons a rest ih =>
      rw [List.filterMap_cons, List.filterMap_cons, agree a (by simp),
        ih (fun t mem => agree t (List.mem_cons_of_mem _ mem))]
  unfold specialize defaults
  apply congr
  intro row member
  have absent := List.any_eq_false.mp h row member
  change Option (Fin n) × Row ds at row
  obtain ⟨p, ps⟩ := row
  change ¬ (p == some x) = true at absent
  have ne : p ≠ some x := fun eq => absent (beq_iff_eq.mpr eq)
  simp [covers, ne]

theorem miss_iff (x : Fin n) (xs : Value ds) (matrix : List (Row (n::ds))) :
    (∀ row ∈ specialize x matrix, accepts ds row xs = false) ↔
      ∀ row ∈ matrix, accepts (n::ds) row (x, xs) = false := by
  constructor
  · intro h row member
    change Option (Fin n) × Row ds at row
    obtain ⟨p, ps⟩ := row
    cases ok : covers p x with
    | false => simp [accepts, ok]
    | true =>
      have mem : ps ∈ specialize x matrix :=
        List.mem_filterMap.mpr ⟨(p, ps), member, by simp [ok]⟩
      simp [accepts, ok, h ps mem]
  · intro h ps member
    obtain ⟨row, mem, ok⟩ := List.mem_filterMap.mp member
    change Option (Fin n) × Row ds at row
    obtain ⟨p, rest⟩ := row
    change (if covers p x then some rest else none) = some ps at ok
    split at ok
    · rename_i yes
      cases ok
      simpa [accepts, yes] using h (p, ps) mem
    · contradiction

/-- All missing constructors with a wildcard query share the same
recursive call. We project nonemptiness, ignoring witness order. -/
def choose (x : Fin n) (q : Option (Fin n)) (matrix : List (Row (n::ds))) : List (Row ds) :=
  if q.isNone && !hasCtor x matrix then defaults matrix else specialize x matrix

theorem choice (x : Fin n) (q : Option (Fin n)) (matrix : List (Row (n::ds))) :
    choose x q matrix = specialize x matrix := by
  unfold choose
  split
  · rename_i h
    simp at h
    exact (missing_default x matrix h.2).symm
  · rfl

def test : (dims : List Nat) → List (Row dims) → Row dims → Bool
  | [], matrix, _ => matrix.isEmpty
  | n :: ds, matrix, (p, ps) =>
    (List.finRange n).any fun x => covers p x && test ds (choose x p matrix) ps

theorem correct (dims : List Nat) (matrix : List (Row dims)) (q : Row dims) :
    test dims matrix q = true ↔ Useful (domain dims) matrix q := by
  induction dims with
  | nil =>
    cases matrix with
    | nil => exact ⟨fun _ => ⟨(), rfl, by simp⟩, fun _ => rfl⟩
    | cons p rest =>
      constructor
      · intro nope; contradiction
      · rintro ⟨v, _, miss⟩
        exact False.elim (Bool.noConfusion (show true = false from miss p (by simp)))
  | cons n ns ih =>
    change Option (Fin n) × Row ns at q
    obtain ⟨h, t⟩ := q
    rw [test, List.any_eq_true]
    constructor
    · rintro ⟨x, _, yes⟩
      obtain ⟨good, rest⟩ := Bool.and_eq_true _ _ |>.mp yes
      rw [choice, ih] at rest
      obtain ⟨xs, ok, misses⟩ := rest
      exact ⟨(x, xs), (Bool.and_eq_true ..).mpr ⟨good, ok⟩,
        (miss_iff x xs matrix).mp misses⟩
    · rintro ⟨v, ok, miss⟩
      change Fin n × Value ns at v
      obtain ⟨x, xs⟩ := v
      change (covers h x && accepts ns t xs) = true at ok
      obtain ⟨yes, sub⟩ := (Bool.and_eq_true ..).mp ok
      refine ⟨x, List.mem_finRange x, (Bool.and_eq_true ..).mpr ⟨yes, ?_⟩⟩
      rw [choice, ih]
      exact ⟨xs, sub, (miss_iff x xs matrix).mpr miss⟩

def solver (dims : List Nat) : Solver (domain dims) := ⟨test dims, correct dims⟩

theorem total (dims : List Nat) (arms : List (Arm (Row dims))) :
    exhaustive (solver dims) arms = true ↔
    ∀ (v : Value dims) guard, (first (domain dims) arms v guard).isSome = true :=
  first_exists _ _

end Emela.Matrix
