import Emela.Extracted

/-! [cmd.build], [ext.decl]. Target names are selected
before checking the dependency list. A bad project setting can be bypassed
by an explicit valid flag. Errors in the rest of the manifest are not modeled. -/
namespace Emela.Targets
open Extracted

def cliName : Backend → String
  | .js => "js"
  | .native => "native"
  | .wasm => "wasm"

def externalName : Backend → String
  | .js => "js"
  | .native => "c"
  | .wasm => "wasm"

theorem vocabulary (b : Backend) :
    targetText b = cliName b ∧ hostText b = externalName b ∧ flagTarget b = b := by
  cases b <;> decide

theorem roundtrip (b : Backend) : parseTarget (targetText b) = some b := by
  cases b <;> decide

theorem accepted_names (s : String) (b : Backend) :
    parseTarget s = some b ↔ s = cliName b := by
  unfold parseTarget
  split <;> cases b <;> simp_all [cliName]

theorem native_spelling :
    parseTarget "c" = none ∧ parseTarget "native" = some .native ∧
    hostText .native = "c" ∧ defaultTarget = .js := by decide

def choose (flag : Option Backend) (project : Option String) : Option Backend :=
  match flag with
  | some b => some (flagTarget b)
  | none => match project with
    | some s => parseTarget s
    | none => some defaultTarget

theorem flag_priority (b : Backend) (project : Option String) :
    choose (some b) project = some b := by simp [choose, (vocabulary b).2.2]

theorem project_selection (s : String) (b : Backend) :
    choose none (some s) = some b ↔ s = cliName b := accepted_names s b

end Emela.Targets
