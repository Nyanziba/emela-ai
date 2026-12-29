import Emela.Checker

/-! [intro.experimental], [cmd.build], [pome.manifest], [data.basic].
One feature name at a time. An enabled experimental switch and a feature
that is already stable both provide access, but the latter warns on use
of the old configuration key. -/
namespace Emela.Features
open Checker

inductive Setting where
  | absent | off | on | invalid
  deriving DecidableEq, Repr

def active (name : String) (setting : Setting) (flag : Bool) : Bool :=
  match stage name with
  | some .stable => true
  | some .experimental => setting == .on || flag
  | _ => false

def warnName (name : String) (setting : Setting) (flag : Bool) : Bool :=
  (setting != .absent || flag) && stage name != some .experimental

def warnType (setting : Setting) : Bool := setting == .invalid

theorem flags_only_add (name : String) (setting : Setting) (already : active name setting false = true) :
    active name setting true = true := by
  unfold active at *
  split at already <;> simp_all

theorem invalid_key_and_value (name : String) (h : stage name ≠ some .experimental) (flag : Bool) :
    warnName name .invalid flag = true ∧ warnType .invalid = true := by
  simp [warnName, warnType, h]

theorem switch_effect (name : String) (h : stage name = some .experimental)
    (setting : Setting) (flag : Bool) :
    (active name setting flag = true ↔ setting = .on ∨ flag = true) ∧
    warnName name setting flag = false := by
  simp [active, warnName, h]

theorem removed (setting : Setting) (flag : Bool) :
    active "capture-checking" setting flag = false ∧
    (warnName "capture-checking" setting flag ↔ setting ≠ .absent ∨ flag = true) := by
  cases setting <;> cases flag <;> decide

theorem listed (name : String) : name ∈ switches ↔ stage name = some .experimental := by
  simp [switches, stage]
  split <;> simp_all

theorem stable_or_missing (name : String) :
    (name ∈ experimental ∧ name ∉ switches) ↔ name = "unsigned-int" ∨ name = "markup" := by
  simp only [experimental, switches, List.mem_cons, List.not_mem_nil, or_false]
  grind

theorem no_extra_switches (name : String) (h : name ∈ switches) : name ∈ experimental := by
  simp only [switches, experimental, List.mem_cons, List.not_mem_nil, or_false] at *
  grind

theorem markup_unavailable (setting : Setting) (flag : Bool) :
    "markup" ∈ experimental ∧ stage "markup" = none ∧
    active "markup" setting flag = false ∧
    (warnName "markup" setting flag = true ↔ setting ≠ .absent ∨ flag = true) := by
  cases setting <;> cases flag <;> decide

theorem unsigned_always_on (setting : Setting) (flag : Bool) :
    "unsigned-int" ∈ experimental ∧ stage "unsigned-int" = some .stable ∧
    active "unsigned-int" setting flag = true ∧
    (warnName "unsigned-int" setting flag = true ↔ setting ≠ .absent ∨ flag = true) := by
  cases setting <;> cases flag <;> decide

end Emela.Features
