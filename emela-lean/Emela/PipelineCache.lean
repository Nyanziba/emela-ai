import Emela.Checker

/-! [dyn.order]. One fusion sweep after choosing the enabled, in-budget laws.
    A zero count must leave the module unchanged. This is an assumption about
    each Rust law, not a consequence of having a counter. -/
namespace Emela.PipelineCache
open Checker

variable {M S : Type}

structure Law (M S : Type) where
  pipeline : Bool
  body : M → Option S → M × Nat
  unchanged : ∀ m s, (body m s).2 = 0 → (body m s).1 = m

def applyLaw (law : Law M S) (m : M) (s : Option S) : M × Nat :=
  if law.pipeline then
    match s with
    | none => (m, 0)
    | some _ => law.body m s
  else law.body m none

theorem no_change (law : Law M S) (m : M) (s : Option S) :
    (applyLaw law m s).2 = 0 → (applyLaw law m s).1 = m := by
  unfold applyLaw
  split
  · cases s with
    | none => exact fun _ => rfl
    | some x => exact law.unchanged m (some x)
  · exact law.unchanged m none

-- The outer option records whether the analysis ran. The inner one can cache a miss.
abbrev Cell (S : Type) := Option (Option S)
variable (analyze : M → Option S)

def Current (m : M) (c : Cell S) : Prop := c = none ∨ c = some (analyze m)

def load (m : M) (c : Cell S) (law : Law M S) : Cell S :=
  prepareSummary law.pipeline c (fun _ => analyze m)

theorem hit (m : M) (summary : Option S) (law : Law M S) :
    load analyze m (some summary) law = some summary := by
  cases h : law.pipeline <;> simp [load, prepareSummary, h]

theorem read_agrees (m : M) (c : Cell S) (law : Law M S) (ok : Current analyze m c) :
    applyLaw law m (load analyze m c law).join = applyLaw law m (analyze m) := by
  rcases ok with rfl | rfl <;> cases h : law.pipeline <;>
    simp [applyLaw, load, prepareSummary, h]

theorem preserves (m : M) (c : Cell S) (law : Law M S) (ok : Current analyze m c) :
    let out := applyLaw law m (analyze m)
    Current analyze out.1 (finishSummary out.2 (load analyze m c law)) := by
  dsimp only
  cases h : (applyLaw law m (analyze m)).2 with
  | zero =>
    rw [no_change law m _ h]
    rcases ok with rfl | rfl <;> cases u : law.pipeline <;>
      simp [Current, finishSummary, load, prepareSummary, u]
  | succ _ => exact Or.inl (by simp [finishSummary])

def fresh : M → List (Law M S) → List (M × Nat)
  | _, [] => []
  | m, law :: rest =>
    let out := applyLaw law m (analyze m)
    out :: fresh out.1 rest

def cached : M → Cell S → List (Law M S) → List (M × Nat)
  | _, _, [] => []
  | m, c, law :: rest =>
    let ready := load analyze m c law
    let out := applyLaw law m ready.join
    out :: cached out.1 (finishSummary out.2 ready) rest

theorem same_trace (laws : List (Law M S)) (m : M) (c : Cell S) (ok : Current analyze m c) :
    cached analyze m c laws = fresh analyze m laws := by
  induction laws generalizing m c with
  | nil => rfl
  | cons law rest ih =>
    simp only [cached, fresh, read_agrees analyze m c law ok]
    exact congrArg (List.cons _) (ih _ _ (preserves analyze m c law ok))

-- With a valid input, skipping debug checks on unchanged modules preserves the verdict.
theorem same_checks (valid : M → Bool) (laws : List (Law M S)) (m : M) (initial : valid m = true) :
    (cached analyze m none laws).all (fun p => !checkSummary p.2 || valid p.1) =
      (fresh analyze m laws).all (fun p => valid p.1) := by
  rw [same_trace analyze laws m none (Or.inl rfl)]
  induction laws generalizing m with
  | nil => rfl
  | cons law rest ih =>
    simp only [fresh, List.all_cons]
    cases v : valid (applyLaw law m (analyze m)).1 with
    | true => simp [ih _ v]
    | false =>
      have count : (applyLaw law m (analyze m)).2 ≠ 0 := by
        intro h
        rw [no_change law m _ h, initial] at v
        contradiction
      simp [checkSummary, Nat.pos_of_ne_zero count]

end Emela.PipelineCache
