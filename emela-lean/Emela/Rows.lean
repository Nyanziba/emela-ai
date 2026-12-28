import Std

/-! A monomorphic fragment of [type.rules]. A finite expression has a Bool
value unless it exits. The error row E and ambient requirements R share a
disjoint tag type. Opaque row variables, aliases and capability values are
not part of this calculus. A guarded arm may decline its match. -/

namespace Emela.Rows

inductive Signal where
  | error (tag : Nat)
  | missing (effect : Nat)
  deriving DecidableEq, Repr

inductive Outcome where
  | ok (v : Bool)
  | signal (s : Signal)
  | defect
  | interrupted
  deriving DecidableEq, Repr

inductive Pattern where
  | tag (id : Nat)
  | wildcard
  deriving DecidableEq, Repr

def catches (p : Pattern) : Signal → Bool
  | .missing _ => false
  | .error t => match p with
    | .wildcard => true
    | .tag id => id == t

inductive Expr where
  | ret (b : Bool)
  | fail (tag : Nat)
  | die
  | interrupt
  | ask (effect : Nat)
  | ite (cond yes no : Expr)
  | escape (body : Expr) (pat : Pattern) (arm : Expr)
  | guarded (body : Expr) (tag : Nat) (guard arm : Expr)
  | provide (effect : Nat) (answer : Bool) (body : Expr)
  deriving Repr

abbrev Env := Nat → Option Bool

def install (env : Env) (key : Nat) (b : Bool) : Env :=
  fun i => if i = key then some b else env i

def eval (env : Env) : Expr → Outcome
  | .ret b => .ok b
  | .fail t => .signal (.error t)
  | .die => .defect
  | .interrupt => .interrupted
  | .ask k => match env k with
    | none => .signal (.missing k)
    | some b => .ok b
  | .ite c x y => match eval env c with
    | .ok true => eval env x
    | .ok false => eval env y
    | stop => stop
  | .escape body pat arm => match eval env body with
    | .signal s => if catches pat s then eval env arm else .signal s
    | e => e
  | .guarded body t cond arm => match eval env body with
    | .signal (.error k) =>
      if k = t then
        match eval env cond with
        | .ok true => eval env arm
        | .ok false => .signal (.error k)
        | other => other
      else .signal (.error k)
    | other => other
  | .provide k b body => eval (install env k b) body

def row : Expr → Signal → Prop
  | .ret _, _ | .die, _ | .interrupt, _ => False
  | .fail t, s => s = .error t
  | .ask k, s => s = .missing k
  | .ite c x y, s => row c s ∨ row x s ∨ row y s
  | .escape body p arm, s => (row body s ∧ catches p s = false) ∨ row arm s
  | .guarded body _ cond arm, s => row body s ∨ row cond s ∨ row arm s
  | .provide k _ body, s => row body s ∧ s ≠ .missing k

def Absent (env : Env) : Signal → Prop
  | .error _ => True
  | .missing k => env k = none

theorem missing_not_installed (env : Env) (k : Nat) (b : Bool) (s : Signal)
    (h : Absent (install env k b) s) : s ≠ .missing k ∧ Absent env s := by
  cases s with
  | error => simp [Absent]
  | missing j =>
    by_cases e : j = k
    · simp [Absent, install, e] at h
    · simp [Absent, install, e] at h
      simp [e, Absent, h]

theorem sound (e : Expr) (env : Env) (s : Signal) (h : eval env e = .signal s) :
    row e s ∧ Absent env s := by
  induction e generalizing env s with
  | ret | die | interrupt => simp [eval] at h
  | fail t =>
    simp [eval] at h
    subst s
    simp [row, Absent]
  | ask k =>
    cases hk : env k <;> simp [eval, hk] at h
    subst s
    simp [row, Absent, hk]
  | ite c x y hc hx hy =>
    rw [row]
    cases m : eval env c with
    | ok b =>
      cases b <;> simp [eval, m] at h
      · exact ⟨.inr (.inr (hy env s h).1), (hy env s h).2⟩
      · exact ⟨.inr (.inl (hx env s h).1), (hx env s h).2⟩
    | signal a =>
      simp [eval, m] at h
      subst s
      exact ⟨.inl (hc env a m).1, (hc env a m).2⟩
    | defect | interrupted => simp [eval, m] at h
  | escape body p arm hb ha =>
    rw [row]
    cases m : eval env body with
    | signal a =>
      cases caught : catches p a with
      | true =>
        simp [eval, m, caught] at h
        exact ⟨.inr (ha env s h).1, (ha env s h).2⟩
      | false =>
        simp [eval, m, caught] at h
        subst s
        exact ⟨.inl ⟨(hb env a m).1, caught⟩, (hb env a m).2⟩
    | _ => simp [eval, m] at h
  | guarded body tag cond arm hb hc ha =>
    rw [row]
    have viaBody : eval env body = .signal s → (row body s ∨ row cond s ∨ row arm s) ∧ Absent env s :=
      fun eq => ⟨.inl (hb env s eq).1, (hb env s eq).2⟩
    cases m : eval env body with
    | signal a =>
      cases a with
      | missing => apply viaBody; simpa [eval, m] using h
      | error k =>
        by_cases isTag : k = tag
        · cases guardResult : eval env cond with
          | ok b =>
            cases b
            · apply viaBody
              simpa [eval, m, guardResult, isTag] using h
            · simp [eval, m, guardResult, isTag] at h
              exact ⟨.inr (.inr (ha env s h).1), (ha env s h).2⟩
          | signal t =>
            simp [eval, m, guardResult, isTag] at h
            subst s
            exact ⟨.inr (.inl (hc env t guardResult).1), (hc env t guardResult).2⟩
          | _ => simp [eval, m, guardResult, isTag] at h
        · apply viaBody
          simpa [eval, m, isTag] using h
    | _ => simp [eval, m] at h
  | provide k b body ih =>
    rw [eval] at h
    obtain ⟨inRow, absent⟩ := ih _ _ h
    obtain ⟨ne, outer⟩ := missing_not_installed env k b s absent
    exact ⟨by rw [row]; exact ⟨inRow, ne⟩, outer⟩

theorem closed_no_signal (e : Expr) (env : Env) (empty : ∀ s, ¬row e s) (s : Signal) :
    eval env e ≠ .signal s := fun h => empty s (sound e env s h).1

/-- Fully handling an error excludes it only when the arm cannot rethrow it. -/
theorem handled (env : Env) (body arm : Expr) (tag : Nat) (h : ¬row arm (.error tag)) :
    eval env (.escape body (.tag tag) arm) ≠ .signal (.error tag) := by
  intro failure
  have := (sound _ _ _ failure).1
  simp [row, catches, h] at this

theorem guard_may_decline (env : Env) (t : Nat) (handler : Expr) :
    eval env (.guarded (.fail t) t (.ret false) handler) = .signal (.error t) := by
  simp [eval]

theorem wildcard_boundary (env : Env) (arm : Expr) :
    eval env (.escape .die .wildcard arm) = .defect ∧
    eval env (.escape .interrupt .wildcard arm) = .interrupted := by
  exact ⟨rfl, rfl⟩

end Emela.Rows
