import Emela.Extracted

/-! [dyn.order], [fn.if], [fn.operator]. A typed Bool fragment with arbitrary
stateful, fallible primitives. The LIR projection retains branch selection
and the yielded value. Branch construction itself does not execute a branch. -/

namespace Emela.ShortCircuit
open Extracted

inductive Stop where
  | error (tag : Nat)
  | defect (msg : String)
  | interrupted
  deriving Repr, DecidableEq

structure Observation (σ : Type) where
  result : Except Stop Bool
  state : σ
  trace : List Nat

abbrev Step (σ : Type) := σ → Observation σ
abbrev Host (σ : Type) := Nat → σ → Except Stop Bool × σ

variable {σ : Type}

def constant (b : Bool) : Step σ := fun s => ⟨.ok b, s, []⟩

def perform (host : Host σ) (token : Nat) : Step σ := fun s =>
  let (v, next) := host token s
  ⟨v, next, [token]⟩

def bind (p : Step σ) (k : Bool → Step σ) : Step σ := fun s =>
  let a := p s
  match a.result with
  | .error _ => a
  | .ok value =>
    let b := k value a.state
    { b with trace := a.trace ++ b.trace }

def select (test yes no : Step σ) : Step σ :=
  bind test (fun b => if b then yes else no)

inductive Expr where
  | lit (b : Bool)
  | action (token : Nat)
  | ite (c t f : Expr)
  | logical (op : Logic) (left right : Expr)
  deriving Repr

inductive Block where
  | yield (value : Bool)
  | call (token : Nat)
  | branch (cond yes no : Block)
  deriving Repr

def evaluate (host : Host σ) : Expr → Step σ
  | .lit b => constant b
  | .action n => perform host n
  | .ite c t f => select (evaluate host c) (evaluate host t) (evaluate host f)
  | .logical .both l r =>
    bind (evaluate host l) (fun a => if a then evaluate host r else constant false)
  | .logical .either l r =>
    bind (evaluate host l) (fun a => if a then constant true else evaluate host r)

def execute (host : Host σ) : Block → Step σ
  | .yield b => constant b
  | .call n => perform host n
  | .branch c t f => select (execute host c) (execute host t) (execute host f)

def arm (op : Logic) (rhs : Block) : Branch → Block
  | .rhs => rhs
  | .shorted => .yield (shortValue op)

def lower : Expr → Block
  | .lit b => .yield b
  | .action n => .call n
  | .ite c t f => .branch (lower c) (lower t) (lower f)
  | .logical op l r =>
    let (yes, no) := branches op
    .branch (lower l) (arm op (lower r) yes) (arm op (lower r) no)

theorem lowering_correct (host : Host σ) (e : Expr) :
    execute host (lower e) = evaluate host e := by
  induction e with
  | lit | action => rfl
  | ite c t f hc ht hf => simp only [lower, execute, hc, ht, hf, evaluate]
  | logical op l r hl hr =>
    cases op <;> simp [lower, execute, branches, arm, shortValue, hl, hr, evaluate, select]

/-- An operational observation of a single branch. A stopped guard propagates
unchanged, even when one of its alternatives would itself stop. -/
theorem stopped_guard (test yes no : Step σ) (s : σ) (err : Stop)
    (h : (test s).result = .error err) : select test yes no s = test s := by
  simp [select, bind, h]

theorem chosen_trace (test yes no : Step σ) (s : σ) (b : Bool)
    (h : (test s).result = .ok b) :
    (select test yes no s).trace =
      (test s).trace ++ ((if b then yes else no) (test s).state).trace := by
  simp [select, bind, h]

theorem false_and (host : Host σ) (r : Expr) :
    execute host (lower (.logical .both (.lit false) r)) = constant false := by
  rw [lowering_correct]
  rfl

theorem true_or (host : Host σ) (r : Expr) :
    execute host (lower (.logical .either (.lit true) r)) = constant true := by
  rw [lowering_correct]
  rfl

theorem right_once (host : Host σ) (l r : Nat) (s : σ) (s' : σ)
    (h : host l s = (.ok true, s')) :
    (execute host (lower (.logical .both (.action l) (.action r))) s).trace = [l, r] := by
  rw [lowering_correct]
  simp [evaluate, perform, bind, h]

end Emela.ShortCircuit
