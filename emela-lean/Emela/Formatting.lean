import Std

/-! [fmt.io], [cmd.fmt], [lsp.formatting]. Model the acceptance gate and
its clients for one readable path, after the documented syntax rewrites.
A token is the complete normalized token, not a hash. -/

namespace Emela.Formatting

structure Parsed where
  tokens : List String
  comments : List String
  deriving DecidableEq, Repr

structure Attempt where
  before : Option Parsed
  missingComments : Nat
  proposed : String
  after : Option Parsed

def accept (a : Attempt) : Option String :=
  match a.before, a.after with
  | some old, some fresh =>
    if a.missingComments != 0 then none
    else if old.tokens != fresh.tokens then none
    else if old.comments != fresh.comments then none
    else some a.proposed
  | _, _ => none

theorem accepted_exactly (a : Attempt) (s : String) :
    accept a = some s ↔
    (∃ parsed, a.before = some parsed ∧ a.after = some parsed) ∧
    a.missingComments = 0 ∧ s = a.proposed := by
  obtain ⟨before, n, text, after⟩ := a
  cases before with
  | none => simp [accept]
  | some old =>
    cases after with
    | none => simp [accept]
    | some fresh =>
      rcases old with ⟨ts, cs⟩
      rcases fresh with ⟨ts', cs'⟩
      by_cases a : n = 0 <;> by_cases b : ts = ts' <;> by_cases c : cs = cs' <;>
        simp [accept, a, b, c] <;> grind

inductive Report where
  | invalid
  | unchanged
  | edit (text : String)
  deriving DecidableEq, Repr

def driver (original : String) (result : Option String) : Report :=
  match result with
  | none => .invalid
  | some out => if out = original then .unchanged else .edit out

def browser (original : String) : Report → Bool × String
  | .invalid => (false, original)
  | .unchanged => (true, original)
  | .edit s => (true, s)

def editor : Report → Option (List String)
  | .invalid => none
  | .unchanged => some []
  | .edit s => some [s]

def cli (checkOnly : Bool) : Report → Nat × Option String
  | .invalid => (1, none)
  | .unchanged => (0, none)
  | .edit s => if checkOnly then (1, none) else (0, some s)

theorem rejected_untouched (original : String) (checkOnly : Bool) (a : Attempt)
    (h : accept a = none) :
    let r := driver original (accept a)
    browser original r = (false, original) ∧ editor r = none ∧ cli checkOnly r = (1, none) := by
  simp [driver, h, browser, editor, cli]

theorem clients_agree (original out : String) :
    let r := driver original (some out)
    browser original r = (true, out) ∧
    editor r = some (if out = original then [] else [out]) ∧
    (cli false r).2.getD original = out := by
  by_cases h : out = original <;> simp [h, driver, browser, editor, cli]

theorem read_only (original : String) (x : Option String) :
    let r := driver original x
    (cli true r).2 = none ∧ ((cli true r).1 = 0 ↔ x = some original) := by
  cases x with
  | none => simp [driver, cli]
  | some s => by_cases h : s = original <;> simp [driver, h, cli]

end Emela.Formatting
