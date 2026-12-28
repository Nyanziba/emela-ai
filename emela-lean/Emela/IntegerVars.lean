import Emela.InferenceRules

/-! Tracking the integer restriction of unbound representatives.
Only unions are attempted in the prefix under consideration. The later
mismatch rolls the equivalence relation back to its snapshot. -/
namespace Emela.IntegerVars
open InferenceRules

def Marked (rep : Classes) (marks : List Nat) (x : Nat) : Prop :=
  ∃ i ∈ marks, rep x = rep i

def Coarser (p q : Classes) : Prop := ∀ i j, p i = p j → q i = q j

def after (p : Classes) (marks : List Nat) (x y root : Nat) :=
  record (restricted p marks x) (restricted p marks y) root marks

def Same (rep : Classes) (a b : List Nat) : Prop :=
  ∀ v, restricted rep a v = restricted rep b v

theorem member_iff (p : Classes) (marks : List Nat) (x : Nat) :
    restricted p marks x = true ↔ Marked p marks x := by
  simp [restricted, List.any_eq_true, Marked]

theorem coarser_trans (p q r : Classes) (h : Coarser p q) (k : Coarser q r) :
    Coarser p r := fun i j eq => k i j (h i j eq)

theorem inherit_mark (p q : Classes) (a : List Nat) (x y : Nat)
    (le : Coarser p q) (eq : q y = q x) (h : Marked p a x) : Marked q a y := by
  obtain ⟨i, inside, same⟩ := h
  exact ⟨i, inside, eq.trans (le x i same)⟩

theorem record_iff (p : Classes) (m : List Nat) (x y r v : Nat) (q : Classes) :
    Marked q (after p m x y r) v ↔
      Marked q m v ∨ (Marked p m x ∨ Marked p m y) ∧ q v = q r := by
  simp only [after, record, Marked, Bool.or_eq_true, member_iff]
  split
  · rename_i add
    simp only [add, true_and, List.mem_append, List.mem_singleton]
    constructor
    · rintro ⟨i, hi | rfl, e⟩
      · exact .inl ⟨_, hi, e⟩
      · exact .inr e
    · rintro (⟨i, hi, e⟩ | e)
      · exact ⟨i, .inl hi, e⟩
      · exact ⟨r, .inr rfl, e⟩
  · rename_i no
    simp [no]

/-- The existing algorithm appends the root only when its class already
contains an integer variable. The append is redundant after commit. -/
theorem committed (p q : Classes) (m : List Nat) (x y r : Nat) (le : Coarser p q)
    (left : q r = q x) (right : q r = q y) :
    Same q (after p m x y r) m := by
  intro v
  rw [Bool.eq_iff_iff, member_iff, member_iff, record_iff]
  constructor
  · rintro (keep | ⟨h | h, eq⟩)
    · exact keep
    · exact inherit_mark p q m x v le (eq.trans left) h
    · exact inherit_mark p q m y v le (eq.trans right) h
  · exact Or.inl

/-- The precise point at which the explicitly recorded root becomes a
new integer restriction after a later failure. -/
theorem leak_iff (p : Classes) (m : List Nat) (x y r v : Nat) :
    let restored := rollback p (after p m x y r)
    (restricted restored.1 restored.2 v = true ∧ restricted p m v = false) ↔
    (Marked p m x ∨ Marked p m y) ∧ p v = p r ∧ ¬ Marked p m v := by
  simp only [rollback, ← Bool.not_eq_true, member_iff, record_iff]
  grind

theorem restored_iff (p : Classes) (m : List Nat) (x y r : Nat) :
    Same p (after p m x y r) m ↔
      ((Marked p m x ∨ Marked p m y) → Marked p m r) := by
  constructor
  · intro h adds
    rw [← member_iff, ← h, member_iff, record_iff]
    exact .inr ⟨adds, rfl⟩
  · intro ok v
    rw [Bool.eq_iff_iff, member_iff, member_iff, record_iff]
    constructor
    · rintro (keep | ⟨adds, eq⟩)
      · exact keep
      · exact inherit_mark p p m r v (fun _ _ h => h) eq (ok adds)
    · exact Or.inl

/-- The rank choice below describes the pinned ena default for two
distinct roots. The earlier statements are independent of its policy. -/
def representative (leftRank rightRank x y : Nat) :=
  if leftRank > rightRank then x else y

def acceptsBool (marks : List Nat) (v : Nat) : Bool :=
  bindable (restricted id marks v) .Bool

def attempt (marks : List Nat) (x y leftRank rightRank : Nat) :=
  rollback id (after id marks x y (representative leftRank rightRank x y))

theorem order_sensitive (lit fresh : Nat) (ne : lit ≠ fresh) (rank : Nat) :
    let a := attempt [lit] lit fresh rank rank
    let b := attempt [lit] fresh lit rank rank
    a.1 lit ≠ a.1 fresh ∧ b.1 lit ≠ b.1 fresh ∧
    acceptsBool [lit] fresh = true ∧ acceptsBool a.2 fresh = false ∧
      acceptsBool b.2 fresh = true := by
  simp [attempt, after, record, rollback, representative, acceptsBool, restricted, bindable,
    isInteger, ne, Ne.symm ne]

/-- An arbitrary prefix of variable unions. The implementation may pick
either representative. No new literal variables are allocated inside
this prefix. Equivalence classes can only grow while it succeeds. -/
inductive Prefix (p : Classes) (m : List Nat) : Classes → List Nat → Prop
  | start : Prefix p m p m
  | step {q t : Classes} {l : List Nat} (history : Prefix p m q l)
      (x y r : Nat) (extendsClasses : Coarser q t) (left : t r = t x) (right : t r = t y) :
      Prefix p m t (after q l x y r)

theorem old_marks (p q : Classes) (m l : List Nat) (history : Prefix p m q l) :
    ∀ i ∈ m, i ∈ l := by
  induction history with
  | start => exact fun _ hi => hi
  | step history x y r ext left right ih =>
    intro i hi
    simp only [after, record]
    split
    · exact List.mem_append_left _ (ih _ hi)
    · exact ih _ hi

theorem rollback_safe_iff (p q : Classes) (m l : List Nat) (history : Prefix p m q l) :
    Same p l m ↔ ∀ i ∈ l, Marked p m i := by
  constructor
  · intro h i hi
    rw [← member_iff, ← h, member_iff]
    exact ⟨i, hi, rfl⟩
  · intro ok v
    rw [Bool.eq_iff_iff, member_iff, member_iff]
    constructor
    · rintro ⟨i, inside, eq⟩
      exact inherit_mark p p m i v (fun _ _ e => e) eq (ok _ inside)
    · rintro ⟨i, inside, eq⟩
      exact ⟨i, old_marks p q m l history i inside, eq⟩

/-- Delete the append on variable unions. Retain only the marks from the
snapshot. This preserves membership even after further successful unions. -/
theorem no_duplicates (p q : Classes) (m l : List Nat) (history : Prefix p m q l)
    (future : Classes) (more : Coarser q future) : Same future l m := by
  induction history with
  | start => exact fun _ => rfl
  | @step q t l hist x y r ext left right ih =>
    have onward := coarser_trans q t future ext more
    have step := committed q future l x y r onward (more r x left) (more r y right)
    exact fun v => (step v).trans (ih onward v)

/-- Commit agrees with the old implementation. Aborting returns the
same primitive binding decision as if the attempt had never happened. -/
theorem candidate (p q : Classes) (m l : List Nat) (history : Prefix p m q l)
    (v : Nat) (ty : Prim) :
    bindable (restricted q l v) ty = bindable (restricted q m v) ty ∧
    let restored := rollback p m
    bindable (restricted restored.1 restored.2 v) ty = bindable (restricted p m v) ty := by
  exact ⟨congrArg (fun b => bindable b ty)
    (no_duplicates p q m l history q (fun _ _ h => h) v), rfl⟩

end Emela.IntegerVars
