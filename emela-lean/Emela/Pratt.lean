import Emela.Frontend

/-! [grammar.expr], [fn.operator]. A head operand plus any number of
(operator, operand) pairs. Atoms are already parsed, so parentheses can seal a
subexpression. Unary/postfix parsing and missing operands are not modeled.
The loop records the presence of E1106 and keeps consuming the chain. -/
namespace Emela.Pratt
open Extracted Frontend
variable {α : Type}

inductive Tree (α : Type) where
  | atom (value : α)
  | bin (lhs : Tree α) (op : Op) (rhs : Tree α)
  deriving Repr, DecidableEq

abbrev Rest (α : Type) := List (Op × α)

def top : Tree α → Nat
  | .atom _ => 0
  | .bin _ op _ => rank op

def leftOK (l : Tree α) (op : Op) : Prop :=
  top l ≤ rank op ∧ (nonassoc op = true → top l < rank op)

/-- Independent declarative condition on a legal infix tree from ranks 3–8.
Lower numbers bind more tightly. Only the left side may have the same rank,
and equal comparison operators require explicit parentheses. -/
def Legal : Tree α → Prop
  | .atom _ => True
  | .bin l op r => Legal l ∧ Legal r ∧ leftOK l op ∧ top r < rank op

def linear : Tree α → List (Sum α Op)
  | .atom a => [.inl a]
  | .bin l op r => linear l ++ (.inr op :: linear r)

def tokens : Rest α → List (Sum α Op)
  | [] => []
  | (op, a) :: xs => .inr op :: .inl a :: tokens xs

def comparison (op : Op) := decide (power op = comparisonPower)
def afterComparison : Tree α → Bool
  | .atom _ => false
  | .bin _ op _ => comparison op

structure Reply (α : Type) where
  tree : Tree α
  rest : Rest α
  error : Bool
  deriving Repr

def finish (l : Tree α) (xs : Rest α) : Reply α := ⟨l, xs, false⟩

def report (l : Tree α) (op : Op) (rhs out : Reply α) : Reply α :=
  { out with error := (afterComparison l && comparison op) || rhs.error || out.error }

/-- The two calls at smaller fuel represent Pratt's recursive right-hand
parse and the continuation of the enclosing loop. -/
def climb (threshold : Nat) : Nat → Tree α → Rest α → Reply α
  | 0, l, xs => finish l xs
  | _ + 1, l, [] => finish l []
  | k + 1, l, (op, a) :: xs =>
    if power op < threshold then finish l ((op, a) :: xs) else
      let rhs := climb (power op + rhsIncrement) k (.atom a) xs
      let out := climb threshold k (.bin l op rhs.tree) rhs.rest
      report l op rhs out

def stopped (threshold : Nat) : Rest α → Prop
  | [] => True
  | (op, _) :: _ => power op < threshold

def ready (l : Tree α) : Rest α → Prop
  | [] => True
  | (op, _) :: _ => top l ≤ rank op

theorem atom_ready (a : α) (xs : Rest α) : ready (.atom a) xs := by
  cases xs <;> simp [ready, top]

theorem comparison_rank (op : Op) :
    comparison op = true ↔ rank op = 5 := by
  cases op <;> decide

theorem left_guard (l : Tree α) (op : Op) (ok : top l ≤ rank op) :
    leftOK l op ↔ (afterComparison l && comparison op) = false := by
  have prev : afterComparison l = true ↔ top l = 5 := by
    cases l with
    | atom => simp [afterComparison, top]
    | bin => exact comparison_rank _
  have cmp : nonassoc op = true ↔ rank op = 5 := (comparison_guard op).symm.trans
    (decide_eq_true_iff.symm.trans (comparison_rank op))
  rw [← Bool.not_eq_true, Bool.and_eq_true, prev, comparison_rank]
  unfold leftOK
  rw [cmp]
  omega

theorem ready_again (l r : Tree α) (op : Op) (rest : Rest α)
    (ended : stopped (power op + rhsIncrement) rest) : ready (.bin l op r) rest := by
  cases rest with
  | nil => trivial
  | cons x xs =>
    obtain ⟨next, a⟩ := x
    exact Nat.le_of_not_gt (fun h => Nat.not_le.mpr ended ((rhs_tighter op next).mpr h))

structure Facts (minPower : Nat) (l : Tree α) (xs : Rest α) (result : Reply α) : Prop where
  length : result.rest.length ≤ xs.length
  stop : stopped minPower result.rest
  binding : top result.tree + minPower ≤ 9
  inorder : linear l ++ tokens xs = linear result.tree ++ tokens result.rest
  diagnosis : Legal result.tree ↔ Legal l ∧ result.error = false

theorem done (m : Nat) (l : Tree α) (xs : Rest α) (binding : top l + m ≤ 9)
    (stop : stopped m xs) : Facts m l xs (finish l xs) :=
  ⟨Nat.le_refl _, stop, binding, rfl, by simp [finish]⟩

theorem combine (m : Nat) (l : Tree α) (op : Op) (a : α) (xs : Rest α)
    (rhs out : Reply α) (left : top l ≤ rank op)
    (hr : Facts (power op + rhsIncrement) (.atom a) xs rhs)
    (ho : Facts m (.bin l op rhs.tree) rhs.rest out) :
    Facts m l ((op, a) :: xs) (report l op rhs out) := by
  have tight : top rhs.tree < rank op := by
    have hb := hr.binding
    have := binding_power op
    unfold rhsIncrement at hb
    omega
  refine ⟨Nat.le_trans ho.length (Nat.le.step hr.length), ho.stop, ho.binding, ?_, ?_⟩
  · change _ = linear out.tree ++ tokens out.rest
    rw [← ho.inorder, linear, List.append_assoc, List.cons_append, ← hr.inorder]
    rfl
  · change Legal out.tree ↔ _
    rw [ho.diagnosis, Legal, hr.diagnosis, Legal, left_guard l op left]
    simp only [tight, and_true, true_and, report, Bool.or_eq_false_iff]
    exact ⟨fun ⟨⟨hl, hr', guard⟩, done'⟩ => ⟨hl, ⟨guard, hr'⟩, done'⟩,
           fun ⟨hl, ⟨guard, hr'⟩, done'⟩ => ⟨⟨hl, hr', guard⟩, done'⟩⟩

theorem climb_correct (fuel m : Nat) (l : Tree α) (xs : Rest α)
    (budget : xs.length ≤ fuel) (binding : top l + m ≤ 9) (next : ready l xs) :
    Facts m l xs (climb m fuel l xs) := by
  induction fuel generalizing m l xs with
  | zero =>
    have empty : xs = [] := List.eq_nil_of_length_eq_zero (by omega)
    subst xs
    exact done m l [] binding trivial
  | succ k ih =>
    cases xs with
    | nil => exact done m l [] binding trivial
    | cons hd xs =>
      obtain ⟨op, a⟩ := hd
      rw [climb]
      split
      · rename_i stop
        exact done m l _ binding stop
      · rename_i active
        have h := binding_power op
        have len : xs.length ≤ k := by simpa using budget
        have hr := ih (power op + rhsIncrement) (.atom a) xs len
          (by simp only [top]; cases op <;> decide) (atom_ready a xs)
        let right := climb (power op + rhsIncrement) k (.atom a) xs
        have ho := ih m (.bin l op right.tree) right.rest (Nat.le_trans hr.length len)
          (by simp only [top]; omega) (ready_again l right.tree op right.rest hr.stop)
        exact combine m l op a xs _ _ next hr ho

def parse (head : α) (xs : Rest α) : Reply α := climb 0 xs.length (.atom head) xs

theorem parse_correct (head : α) (xs : Rest α) :
    (parse head xs).rest = [] ∧
    linear (parse head xs).tree = .inl head :: tokens xs ∧
    (Legal (parse head xs).tree ↔ (parse head xs).error = false) := by
  have h : Facts 0 (.atom head) xs (parse head xs) :=
    climb_correct _ _ _ _ (Nat.le_refl _) (by simp [top]) (atom_ready _ _)
  have rest : (parse head xs).rest = [] := by
    have ended := h.stop
    cases r : (parse head xs).rest <;> simp [r, stopped] at *
  exact ⟨rest, by simpa [linear, rest, tokens] using h.inorder.symm,
    by simpa [Legal] using h.diagnosis⟩

def head : Tree α → α
  | .atom a => a
  | .bin l _ _ => head l

def tail : Tree α → Rest α
  | .atom _ => []
  | .bin l op r => tail l ++ (op, head r) :: tail r

theorem stop_now (m k : Nat) (t : Tree α) (xs : Rest α) (stop : stopped m xs) :
    climb m k t xs = finish t xs := by
  cases k with
  | zero => rfl
  | succ k =>
    cases xs with
    | nil => rfl
    | cons pair xs =>
      obtain ⟨op, a⟩ := pair
      have h : power op < m := stop
      simp only [climb, h, ↓reduceIte]

theorem right_ends (l : Tree α) (op : Op) (r : Tree α) (xs : Rest α)
    (binds : top r < rank op) (ok : ready (.bin l op r) xs) :
    ready r xs ∧ stopped (power op + rhsIncrement) xs := by
  cases xs with
  | nil => exact ⟨trivial, trivial⟩
  | cons pair xs =>
    obtain ⟨next, a⟩ := pair
    have h : rank op ≤ rank next := ok
    exact ⟨Nat.le_trans (Nat.le_of_lt binds) h,
      Nat.lt_of_not_ge (fun e => Nat.not_lt_of_ge h ((rhs_tighter op next).mp e))⟩

/-- A complete legal tree can be parsed in front of any compatible suffix.
The same outer loop then continues with that tree as its new left operand. -/
theorem replay (t : Tree α) (legal : Legal t) (m k : Nat) (xs : Rest α)
    (bound : top t + m ≤ 9) (next : ready t xs)
    (enough : (tail t ++ xs).length ≤ k) :
    ∃ j, xs.length ≤ j ∧
      climb m k (.atom (head t)) (tail t ++ xs) = climb m j t xs := by
  induction t generalizing m k xs with
  | atom a => exact ⟨k, enough, rfl⟩
  | bin l op r il ir =>
    obtain ⟨hl, hr, hleft, hright⟩ := legal
    change rank op + m ≤ 9 at bound
    have bleft : top l + m ≤ 9 := by have := hleft.1; omega
    have pow := binding_power op
    have active : ¬power op < m := by omega
    rw [tail, List.append_assoc, List.cons_append] at enough
    rw [tail, List.append_assoc, List.cons_append, head]
    obtain ⟨j, len, first⟩ := il hl m k ((op, head r) :: (tail r ++ xs)) bleft hleft.1 enough
    rw [first]
    cases j with
    | zero => simp at len
    | succ j =>
      have budget : (tail r ++ xs).length ≤ j := Nat.le_of_succ_le_succ len
      obtain ⟨nextR, stop⟩ := right_ends l op r xs hright next
      have br : top r + (power op + rhsIncrement) ≤ 9 := by unfold rhsIncrement; omega
      obtain ⟨j', _, found⟩ := ir hr _ j xs br nextR budget
      rw [stop_now _ _ _ _ stop] at found
      refine ⟨j, ?_, ?_⟩
      · rw [List.length_append] at budget
        omega
      · have clean := (left_guard l op hleft.1).mp hleft
        rw [climb, ite_eq_right active]
        simp [found, finish, report, clean]

theorem roundtrip (t : Tree α) (legal : Legal t) :
    parse (head t) (tail t) = finish t [] := by
  have bound : top t + 0 ≤ 9 := by
    cases t with
    | atom => simp [top]
    | bin l op r => have := binding_power op; simp only [top]; omega
  obtain ⟨j, _, result⟩ := replay t legal 0 (tail t).length [] bound trivial (by simp)
  rw [stop_now 0 j t [] trivial] at result
  simpa [parse] using result

theorem unique (t u : Tree α) (ht : Legal t) (hu : Legal u)
    (sameHead : head t = head u) (sameTail : tail t = tail u) : t = u := by
  have h := roundtrip t ht
  rw [sameHead, sameTail, roundtrip u hu] at h
  exact (congrArg Reply.tree h).symm

theorem tokens_append (xs ys : Rest α) : tokens (xs ++ ys) = tokens xs ++ tokens ys := by
  induction xs with
  | nil => rfl
  | cons p xs ih => cases p; simp [tokens, ih]

theorem linear_head_tail (t : Tree α) :
    linear t = .inl (head t) :: tokens (tail t) := by
  induction t with
  | atom => rfl
  | bin l op r il ir => simp [linear, head, tail, tokens_append, tokens, il, ir]

theorem tokens_injective (xs ys : Rest α) (eq : tokens xs = tokens ys) : xs = ys := by
  induction xs generalizing ys with
  | nil => cases ys <;> simp_all [tokens]
  | cons x xs ih =>
    obtain ⟨op, a⟩ := x
    cases ys with
    | nil => simp [tokens] at eq
    | cons y ys =>
      obtain ⟨other, b⟩ := y
      simp only [tokens, List.cons.injEq, Sum.inr.injEq, Sum.inl.injEq] at eq
      rw [eq.1, eq.2.1, ih ys eq.2.2]

theorem split_exact (a : α) (xs : Rest α) :
    head (parse a xs).tree = a ∧ tail (parse a xs).tree = xs := by
  have h := (parse_correct a xs).2.1
  rw [linear_head_tail] at h
  simp only [List.cons.injEq, Sum.inl.injEq] at h
  exact ⟨h.1, tokens_injective _ _ h.2⟩

theorem accepted_iff (a : α) (xs : Rest α) :
    (parse a xs).error = false ↔ ∃ t : Tree α, Legal t ∧ head t = a ∧ tail t = xs := by
  constructor
  · intro ok
    exact ⟨_, (parse_correct a xs).2.2.mpr ok, split_exact a xs⟩
  · rintro ⟨t, legal, rfl, rfl⟩
    rw [roundtrip t legal]
    rfl

end Emela.Pratt
