import Emela.Unsigned

/-! Bottom-up constant folding. The preservation theorem ranges over every
finite tree, including nested zero divisors and ordered effects in opaque leaves.
A table is connected to the proof by its literal-level correctness theorem. -/

namespace Emela.Folding
variable {α V : Type}

inductive Expr (α : Type) where
  | lit (a : α)
  | read (id : Nat)
  | bin (op : Arith) (left right : Expr α)

inductive Fault where
  | leaf (code : Nat)
  | zero
  | compiler
  deriving DecidableEq

abbrev Result (V : Type) := List Nat × Except Fault V
abbrev Table (α : Type) := Arith → α → α → Fold α

structure Laws (α V : Type) where
  decode : α → V
  fold : Table α
  spec : Table V
  refines : ∀ op a b, (fold op a b).map decode = spec op (decode a) (decode b)

def observe : Fold V → Except Fault V
  | .literal x => .ok x
  | .keep => .error .zero
  | .panic => .error .compiler

def combine (spec : Table V) (op : Arith) (l r : Result V) : Result V :=
  match l.2 with
  | .error _ => l
  | .ok x =>
    let result := match r.2 with
      | .error e => .error e
      | .ok y => observe (spec op x y)
    (l.1 ++ r.1, result)

def eval (L : Laws α V) (host : Nat → Except Fault V) : Expr α → Result V
  | .lit n => ([], .ok (L.decode n))
  | .read i => ([i], host i)
  | .bin op l r => combine L.spec op (eval L host l) (eval L host r)

def step (table : Table α) (op : Arith) (l r : Expr α) : Expr α :=
  match l, r with
  | .lit x, .lit y =>
    match table op x y with
    | .literal n => .lit n
    | _ => .bin op l r
  | _, _ => .bin op l r

def optimize (table : Table α) : Expr α → Expr α
  | .lit v => .lit v
  | .read n => .read n
  | .bin op l r => step table op (optimize table l) (optimize table r)

theorem step_preserves (L : Laws α V) (host : Nat → Except Fault V)
    (op : Arith) (l r : Expr α) :
    eval L host (step L.fold op l r) =
      combine L.spec op (eval L host l) (eval L host r) := by
  cases l with
  | lit x =>
    cases r with
    | lit y =>
      have hr := L.refines op x y
      cases h : L.fold op x y with
      | literal v => simp [step, h, eval, combine, ← hr, Fold.map, observe]
      | keep | panic => simp [step, h, eval]
    | read | bin => rfl
  | read | bin => rfl

theorem preserves (L : Laws α V) (host : Nat → Except Fault V) (e : Expr α) :
    eval L host (optimize L.fold e) = eval L host e := by
  induction e with
  | lit | read => rfl
  | bin op l r hl hr => rw [optimize, step_preserves, hl, hr, eval]

def nodes : Expr α → Nat
  | .lit _ | .read _ => 1
  | .bin _ a b => nodes a + nodes b + 1

theorem step_size (table : Table α) (op : Arith) (l r : Expr α) :
    nodes (step table op l r) ≤ nodes l + nodes r + 1 := by
  unfold step
  split
  · split <;> simp [nodes]
  · simp [nodes]

theorem nonexpansive (table : Table α) (e : Expr α) :
    nodes (optimize table e) ≤ nodes e := by
  induction e with
  | lit | read => exact Nat.le_refl _
  | bin op l r hl hr =>
    rw [optimize, nodes]
    exact Nat.le_trans (step_size table op _ _) (by omega)

theorem step_normal (table : Table α) (op : Arith) (l r : Expr α)
    (hl : optimize table l = l) (hr : optimize table r = r) :
    optimize table (step table op l r) = step table op l r := by
  generalize h : step table op l r = t
  have shape : (∃ a, t = .lit a) ∨ t = .bin op l r := by
    rw [← h]
    unfold step
    split
    · split <;> simp
    · simp
  rcases shape with ⟨a, rfl⟩ | rfl
  · rfl
  · rw [optimize, hl, hr, h]

theorem idempotent (table : Table α) (e : Expr α) :
    optimize table (optimize table e) = optimize table e := by
  induction e with
  | lit | read => rfl
  | bin op l r hl hr =>
    exact step_normal table op (optimize table l) (optimize table r) hl hr

def int32 : Laws (BitVec 32) Int where
  decode := BitVec.toInt
  fold op := Arithmetic.signedMachine (Extracted.foldInt op)
  spec := Arithmetic.signedSpec 32
  refines := Arithmetic.int_correct

def int64 : Laws (BitVec 64) Int where
  decode := BitVec.toInt
  fold op := Arithmetic.signedMachine (Extracted.foldInt64 op)
  spec := Arithmetic.signedSpec 64
  refines := Arithmetic.int64_correct

def unsigned (w : Nat) (h : Unsigned.Supported w) : Laws (BitVec w) Nat where
  decode := BitVec.toNat
  fold op := Unsigned.machine (Extracted.foldUnsigned op)
  spec := Unsigned.spec w
  refines := Unsigned.unsigned_correct h

theorem signed_pipeline (host : Nat → Except Fault Int) (e : Expr (BitVec 32))
    (f : Expr (BitVec 64)) :
    eval int32 host (optimize int32.fold e) = eval int32 host e ∧
    eval int64 host (optimize int64.fold f) = eval int64 host f :=
  ⟨preserves int32 host e, preserves int64 host f⟩

theorem unsigned_pipeline (w : Nat) (h : Unsigned.Supported w)
    (host : Nat → Except Fault Nat) (e : Expr (BitVec w)) :
    eval (unsigned w h) host (optimize (unsigned w h).fold e) =
    eval (unsigned w h) host e := preserves _ host e

theorem zero_preserved (x : BitVec 32) :
    optimize int32.fold (.bin .div (.lit x) (.lit 0#32)) = .bin .div (.lit x) (.lit 0#32) := by
  simp [optimize, step, int32, Arithmetic.signedMachine, Extracted.foldInt]

end Emela.Folding
