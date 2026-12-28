import Emela.Pratt
import Emela.Backend

/-! [grammar.expr], [fn.operator], [dyn.order], [target.number]. A single
width throughout. Reads stand for already parsed opaque operands. The
target semantics projects away representation, allocation and naming, keeping
the selected word operation and its zero check at each remaining node. -/
namespace Emela.Pipeline
open Backend Folding
variable {wide : Bool}

abbrev Term (wide : Bool) := Folding.Expr (Word wide)
abbrev Host (wide : Bool) := Nat → Except Fault (Word wide)

def law : (wide : Bool) → Laws (Word wide) Int
  | false => int32
  | true => int64

theorem decode_value (x : Word wide) : (law wide).decode x = x.toInt := by
  cases wide <;> rfl

theorem spec_table (wide : Bool) : (law wide).spec = Arithmetic.signedSpec (width wide) := by
  cases wide <;> rfl

def decode : Except Fault (Word wide) → Except Fault Int
  | .ok x => .ok x.toInt
  | .error f => .error f

def observeResult (r : Result (Word wide)) : Result Int := (r.1, decode r.2)

def constant : Term wide → Option Int
  | .lit value => some value.toInt
  | _ => none

def run (target : Extracted.Backend) (host : Host wide) : Term wide → Result (Word wide)
  | .lit x => ([], .ok x)
  | .read id => ([id], host id)
  | .bin op l r =>
    let apply := fun action => applyOp (wide := wide) target action (constant r)
    combine apply op (run target host l) (run target host r)

theorem hint_valid (target : Extracted.Backend) (host : Host wide)
    (e : Term wide) (y : Word wide) (returns : (run target host e).2 = .ok y) :
    Known (constant e) y := by
  cases e with
  | lit x =>
    change Except.ok x = (Except.ok y : Except Fault _) at returns
    cases returns
    exact fun _ h => (Option.some.inj h).symm
  | read | bin => intro v h; cases h

theorem observed_op (t : Extracted.Backend) (op : Arith) (known : Option Int)
    (x y : Word wide) (ok : Known known y) :
    decode (observe (applyOp t op known x y)) =
    observe ((law wide).spec op x.toInt y.toInt) := by
  rw [spec_table, ← machine_correct t op known x y ok]
  cases applyOp t op known x y <;> rfl

theorem observed_node (t : Extracted.Backend) (op : Arith) (known : Option Int)
    (l r : Result (Word wide)) (safe : ∀ y, r.2 = .ok y → Known known y) :
    observeResult (combine (fun f => applyOp t f known) op l r) =
    combine (law wide).spec op (observeResult l) (observeResult r) := by
  cases hl : l.2 with
  | error => simp [combine, observeResult, decode, hl]
  | ok x =>
    cases hr : r.2 with
    | error => simp [combine, observeResult, decode, hl, hr]
    | ok y =>
      simp [combine, observeResult, decode, hl, hr]
      exact observed_op t op known x y (safe y hr)

theorem target_correct (t : Extracted.Backend) (h : Host wide) (e : Term wide) :
    observeResult (run t h e) = eval (law wide) (fun i => decode (h i)) e := by
  induction e with
  | lit => simp [run, observeResult, decode, eval, decode_value]
  | read => rfl
  | bin op l r left right =>
    rw [eval, ← left, ← right, run]
    exact observed_node t op (constant r) _ _ (hint_valid t h r)

theorem optimized_target (t : Extracted.Backend) (h : Host wide) (e : Term wide) :
    observeResult (run t h (optimize (law wide).fold e)) =
      eval (law wide) (fun i => decode (h i)) e := by
  rw [target_correct, preserves]

inductive Atom (wide : Bool) where
  | literal (x : Word wide)
  | read (id : Nat)

def arithmetic : Extracted.Op → Option Arith
  | .PLUS => some .add
  | .MINUS => some .sub
  | .STAR => some .mul
  | .SLASH => some .div
  | .PERCENT => some .rem
  | _ => none

def lower : Pratt.Tree (Atom wide) → Option (Term wide)
  | .atom (.literal x) => some (.lit x)
  | .atom (.read id) => some (.read id)
  | .bin l op r => do
    let f ← arithmetic op
    return .bin f (← lower l) (← lower r)

def compile (a : Atom wide) (xs : Pratt.Rest (Atom wide)) : Option (Term wide) :=
  let result := Pratt.parse a xs
  if result.error then none else
    (lower result.tree).map (optimize (law wide).fold)

/-- Forward direction from any declaratively legal arithmetic tree. -/
theorem from_syntax (tree : Pratt.Tree (Atom wide)) (ok : Pratt.Legal tree)
    (e : Term wide) (typed : lower tree = some e) (t : Extracted.Backend) (h : Host wide) :
    (compile (Pratt.head tree) (Pratt.tail tree)).map (fun c => observeResult (run t h c)) =
    some (eval (law wide) (fun i => decode (h i)) e) := by
  simp [compile, Pratt.roundtrip tree ok, Pratt.finish, typed, optimized_target]

/-- Reverse direction from any accepted input, with the same read trace
and the same first fault. In particular, the source tree is unique. -/
theorem to_syntax (a : Atom wide) (xs : Pratt.Rest (Atom wide)) (code : Term wide)
    (accepted : compile a xs = some code) :
    ∃ tree e, Pratt.Legal tree ∧ Pratt.head tree = a ∧ Pratt.tail tree = xs ∧
      lower tree = some e ∧ ∀ t h, observeResult (run t h code) =
        eval (law wide) (fun i => decode (h i)) e := by
  unfold compile at accepted
  cases bad : (Pratt.parse a xs).error with
  | true => simp [bad] at accepted
  | false =>
    obtain ⟨legal, head, tail⟩ : Pratt.Legal (Pratt.parse a xs).tree ∧
        Pratt.head (Pratt.parse a xs).tree = a ∧ Pratt.tail (Pratt.parse a xs).tree = xs :=
      ⟨(Pratt.parse_correct a xs).2.2.mpr bad, Pratt.split_exact a xs⟩
    cases source : lower (Pratt.parse a xs).tree with
    | none => simp [bad, source] at accepted
    | some e =>
      simp [bad, source] at accepted
      subst code
      exact ⟨_, e, legal, head, tail, source, fun t h => optimized_target t h e⟩

end Emela.Pipeline
