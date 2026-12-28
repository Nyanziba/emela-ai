import Emela.ShortCircuit

/-! [fn.loop], [target.tail-call]. A projection after resolution and renaming.
σ contains the frame and the observable state. Argument evaluation prepares
the fresh frame, including any persistent bindings captured by closures.
Nested calls in non-tail positions are part of an opaque Step, as are bodies
with work to do on return (with and escape). A guard tree represents selected
arms. A fuel unit is an activation of this function, not a time bound. -/
namespace Emela.Tail
open ShortCircuit Extracted

variable {σ : Type}

/-- none means transfer to the same body with the new frame. A final
observation includes both successful return and abnormal completion. -/
structure Result (σ : Type) where
  answer : Option (Except Stop Bool)
  state : σ
  trace : List Nat

abbrev Run (σ : Type) := σ → Result σ

def prepend (log : List Nat) (r : Result σ) : Result σ :=
  { r with trace := log ++ r.trace }

def finish (f : Step σ) : Run σ := fun s =>
  let r := f s
  ⟨some r.result, r.state, r.trace⟩

def jump (prepare : Step σ) : Run σ := fun s =>
  let r := prepare s
  match r.result with
  | .error e => ⟨some (.error e), r.state, r.trace⟩
  | .ok _ => ⟨none, r.state, r.trace⟩

def check (f : Step σ) (t e : Run σ) : Run σ := fun s =>
  let r := f s
  match r.result with
  | .error err => ⟨some (.error err), r.state, r.trace⟩
  | .ok b => prepend r.trace ((if b then t else e) r.state)

inductive Body (σ : Type) where
  | ret (value : Step σ)
  | selfCall (prepare : Step σ)
  | seq (binding : Step σ) (body : Body σ)
  | branch (guard : Step σ) (yes no : Body σ)
  | logical (op : Logic) (guard : Step σ) (rhs : Body σ)

def hasCall : Body σ → Bool
  | .ret _ => false
  | .selfCall _ => true
  | .seq _ b => hasCall b
  | .branch _ t e => hasCall t || hasCall e
  | .logical _ _ r => hasCall r

def source : Body σ → Run σ
  | .ret f => finish f
  | .selfCall f => jump f
  | .seq f b => check f (source b) (source b)
  | .branch f t e => check f (source t) (source e)
  | .logical .both f r => check f (source r) (finish (constant false))
  | .logical .either f r => check f (finish (constant true)) (source r)

inductive Code (σ : Type) where
  | plain (expr : Body σ)
  | recur (args : Step σ)
  | seq (binding : Step σ) (body : Code σ)
  | branch (cond : Step σ) (yes no : Code σ)

def lower : Body σ → Code σ
  | .ret f => .plain (.ret f)
  | .selfCall f => .recur f
  | .seq f b => .seq f (lower b)
  | .branch f a b => .branch f (lower a) (lower b)
  | .logical op f r =>
    if hasCall r then
      let arms := tailArms op (lower r) (fun b => Code.plain (.ret (constant b)))
      .branch f arms.1 arms.2
    else .plain (.logical op f r)

def noSelfCall : Code σ → Bool
  | .plain e => !hasCall e
  | .recur _ => true
  | .seq _ b => noSelfCall b
  | .branch _ a b => noSelfCall a && noSelfCall b

def execute : Code σ → Run σ
  | .plain e => source e
  | .recur f => jump f
  | .seq f b => check f (execute b) (execute b)
  | .branch f a b => check f (execute a) (execute b)

theorem all_tail_calls_replaced (e : Body σ) : noSelfCall (lower e) = true := by
  induction e with
  | ret | selfCall => rfl
  | seq f b ih => exact ih
  | branch f a b ha hb => simp [lower, noSelfCall, ha, hb]
  | logical op f r ih =>
    cases op <;> cases h : hasCall r <;>
      simp [lower, h, tailArms, noSelfCall, hasCall, ih]

theorem body_correct (e : Body σ) : execute (lower e) = source e := by
  induction e with
  | ret | selfCall => rfl
  | seq f b ih => simp only [lower, execute, source, ih]
  | branch f a b ha hb => simp only [lower, execute, source, ha, hb]
  | logical op f r ih =>
    cases op <;> cases h : hasCall r <;>
      simp [lower, h, tailArms, execute, source, ih]

def recursive (e : Body σ) : Nat → σ → Result σ
  | 0, s => ⟨none, s, []⟩
  | k+1, s =>
    let r := source e s
    match r.answer with
    | some _ => r
    | none => prepend r.trace (recursive e k r.state)

/-- One frame, with the execution log accumulated from the left. -/
def iterate (b : Code σ) : Nat → σ → List Nat → Result σ
  | 0, s, acc => ⟨none, s, acc⟩
  | k+1, s, acc =>
    let r := execute b s
    match r.answer with
    | some _ => prepend acc r
    | none => iterate b k r.state (acc ++ r.trace)

theorem accumulate (e : Body σ) (k : Nat) (s : σ) (acc : List Nat) :
    iterate (lower e) k s acc = prepend acc (recursive e k s) := by
  induction k generalizing s acc with
  | zero => simp [iterate, recursive, prepend]
  | succ k ih =>
    simp only [iterate, recursive, body_correct]
    cases h : (source e s).answer with
    | some => rfl
    | none => simp [ih, prepend, List.append_assoc]

theorem loop_correct (e : Body σ) (k : Nat) (s : σ) :
    iterate (lower e) k s [] = recursive e k s := by
  rw [accumulate]
  simp [prepend]

theorem failure_before_jump (prepare : Step σ) (s : σ) (k : Nat) (err : Stop)
    (bad : (prepare s).result = .error err) :
    iterate (lower (.selfCall prepare)) (k+1) s [] =
      ⟨some (.error err), (prepare s).state, (prepare s).trace⟩ := by
  rw [loop_correct]
  simp [recursive, source, jump, bad]

end Emela.Tail
