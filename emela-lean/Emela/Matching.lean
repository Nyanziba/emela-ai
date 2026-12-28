import Emela.Checker

/-! [fn.match], [diag.list]. Usefulness characterizes an input which
would reach an arm if all guards above it declined. No assumption that
guard evaluation is total or that a particular guard can be made true. -/
namespace Emela.Matching
open Checker

variable {V P : Type}

structure Domain (V P : Type) where
  accepts : P → V → Bool
  any : P
  universal : ∀ v, accepts any v = true

structure Arm (P : Type) where
  pat : P
  guarded : Bool
  deriving Repr

def keep (a : Arm P) : Option P :=
  if includeArm a.guarded then some a.pat else none

def rows (arms : List (Arm P)) : List P := arms.filterMap keep

def Useful (d : Domain V P) (matrix : List P) (q : P) : Prop :=
  ∃ v, d.accepts q v = true ∧ ∀ p ∈ matrix, d.accepts p v = false

structure Solver (d : Domain V P) where
  test : List P → P → Bool
  correct : ∀ ps q, test ps q = true ↔ Useful d ps q

theorem eligible (arms : List (Arm P)) (p : P) :
    p ∈ rows arms ↔ ∃ a ∈ arms, a.guarded = false ∧ a.pat = p := by
  simp [rows, List.mem_filterMap, keep, includeArm]

theorem useful_iff (d : Domain V P) (arms : List (Arm P)) (q : P) :
    Useful d (rows arms) q ↔ ∃ v, d.accepts q v = true ∧
      ∀ a ∈ arms, a.guarded = false → d.accepts a.pat v = false := by
  apply exists_congr
  intro v
  apply and_congr_right
  intro _
  constructor
  · intro h a mem guard
    exact h a.pat ((eligible arms _).mpr ⟨a, mem, guard, rfl⟩)
  · intro h p mem
    obtain ⟨a, memArm, guard, rfl⟩ := (eligible arms p).mp mem
    exact h a memArm guard

variable {d : Domain V P}

def exhaustive (solver : Solver d) (arms : List (Arm P)) : Bool :=
  !solver.test (rows arms) d.any

def first (d : Domain V P) (arms : List (Arm P)) (v : V) (guard : Arm P → Bool) : Option (Arm P) :=
  arms.find? (fun a => d.accepts a.pat v && (!a.guarded || guard a))

theorem exhaustive_iff (solver : Solver d) (arms : List (Arm P)) :
    exhaustive solver arms = true ↔
      ∀ v, ∃ a ∈ arms, a.guarded = false ∧ d.accepts a.pat v = true := by
  rw [exhaustive, Bool.not_eq_true', ← Bool.not_eq_true, solver.correct, useful_iff]
  simp [d.universal]

/-- Every value reaches a matching arm for every setting of the guards.
Conversely take all guarded arms to decline. -/
theorem first_exists (solver : Solver d) (arms : List (Arm P)) :
    exhaustive solver arms = true ↔
      ∀ v guard, (first d arms v guard).isSome = true := by
  rw [exhaustive_iff]
  simp only [first, List.find?_isSome, Bool.and_eq_true, Bool.or_eq_true, Bool.not_eq_true']
  constructor
  · intro h v guard
    obtain ⟨a, ha, noguard, matchesPat⟩ := h v
    exact ⟨a, ha, matchesPat, .inl noguard⟩
  · intro h v
    obtain ⟨a, ha, matchesPat, no⟩ := h v (fun _ => false)
    exact ⟨a, ha, by simpa using no, matchesPat⟩

/-- One Boolean per source arm, in program order. -/
def warnings (solver : Solver d) (seen : List P) : List (Arm P) → List Bool
  | [] => []
  | a :: rest =>
    (!solver.test seen a.pat) :: warnings solver (seen ++ (keep a).toList) rest

theorem scan (solver : Solver d) (seen : List P) (pre post : List (Arm P)) (a : Arm P) :
    (warnings solver seen (pre ++ a :: post))[pre.length]? =
    some (!solver.test (seen ++ rows pre) a.pat) := by
  induction pre generalizing seen with
  | nil => simp [warnings, rows]
  | cons h t ih =>
    simp only [List.cons_append, List.length_cons, warnings, List.getElem?_cons_succ, ih]
    cases e : keep h <;> simp [rows, e]

theorem redundant_iff (solver : Solver d) (pre post : List (Arm P)) (a : Arm P) :
    (warnings solver [] (pre ++ a :: post))[pre.length]? = some true ↔
      ∀ v, d.accepts a.pat v = true →
        ∃ earlier ∈ pre, earlier.guarded = false ∧ d.accepts earlier.pat v = true := by
  rw [scan, List.nil_append, Option.some.injEq, Bool.not_eq_true', ← Bool.not_eq_true,
    solver.correct, useful_iff]
  simp

theorem no_guard_shadow (solver : Solver d) (pre post : List (Arm P)) (a : Arm P)
    (guards : ∀ e ∈ pre, e.guarded = true) (v : V) (matchesPat : d.accepts a.pat v = true) :
    (warnings solver [] (pre ++ a :: post))[pre.length]? = some false := by
  have no : (warnings solver [] (pre ++ a :: post))[pre.length]? ≠ some true := by
    intro flagged
    obtain ⟨e, mem, h, _⟩ := (redundant_iff solver pre post a).mp flagged v matchesPat
    rw [guards e mem] at h
    contradiction
  rw [scan] at no ⊢
  generalize solver.test ([] ++ rows pre) a.pat = test at no ⊢
  cases test <;> simp_all

/-- A list of representatives need only preserve the results of the
patterns present in the current column, including the query. -/
def Complete (d : Domain V P) (reps : List P → List V) : Prop :=
  ∀ ps x, ∃ y ∈ reps ps, ∀ p ∈ ps, d.accepts p x = d.accepts p y

def hits (d : Domain V P) (reps : List P → List V) (ps : List P) (q : P) : List V :=
  (reps (q :: ps)).filter fun x => d.accepts q x && ps.all fun p => !d.accepts p x

theorem witnesses (reps : List P → List V) (full : Complete d reps) (ps : List P) (q : P) :
    hits d reps ps q ≠ [] ↔ Useful d ps q := by
  have mem (xs : List V) : xs ≠ [] ↔ ∃ v, v ∈ xs := by
    cases xs <;> simp
  rw [mem]
  simp only [hits, List.mem_filter, Bool.and_eq_true, List.all_eq_true, Bool.not_eq_true']
  constructor
  · rintro ⟨x, _, ok⟩
    exact ⟨x, ok⟩
  · rintro ⟨x, ok, miss⟩
    obtain ⟨y, member, agrees⟩ := full (q :: ps) x
    refine ⟨y, member, (agrees q (by simp)).symm.trans ok, ?_⟩
    intro p hp
    exact (agrees p (by simp [hp])).symm.trans (miss p hp)

theorem cap_ok : witnessLimit = exampleLimit ∧ 0 < witnessLimit := by decide

theorem truncation (xs : List V) :
    (xs.take witnessLimit).length ≤ exampleLimit ∧
    ((xs.take witnessLimit).isEmpty = true ↔ xs = []) := by
  obtain ⟨equal, pos⟩ := cap_ok
  rw [List.length_take, List.isEmpty_iff, List.take_eq_nil_iff]
  exact ⟨by omega, by simp [Nat.ne_of_gt pos]⟩

def enumerate (reps : List P → List V) (full : Complete d reps) : Solver d where
  test ps q := !(hits d reps ps q).isEmpty
  correct ps q := by
    rw [Bool.not_eq_true', List.isEmpty_eq_false_iff, witnesses reps full]

end Emela.Matching
