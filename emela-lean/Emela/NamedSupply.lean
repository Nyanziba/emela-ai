import Emela.Checker
import Emela.Supplies

/-! [module.resolution], [effect.with]. A path already denotes an effect.
    The name of a built-in handler may coincide with this effect.
    We model only the switch to that handler, not how the path was found. -/
namespace Emela.NamedSupply
open Checker Extracted Supplies

theorem switches_iff (site : SupplySite) (args twin : Bool) :
    opensBuiltin site args twin = true ↔
      twin = true ∧ (site = .plain ∨ site = .layer ∨ args = true) := by
  cases site <;> simp [opensBuiltin]

theorem binds_iff (site : SupplySite) (args : Bool) :
    opensBuiltin site args true = false ↔
      (site = .named ∨ site = .byItem) ∧ args = false := by
  cases site <;> simp [opensBuiltin]

-- The handler accepts zero arguments. Spelling () is significant even though no
-- argument values are provided. The effect branch skips the handler check.
def handlerCheck (site : SupplySite) (args : Bool) : Option Response :=
  if opensBuiltin site args true then
    some (checkZero driverParens true (if args then .empty else .absent))
  else none

theorem missing_iff (site : SupplySite) (args : Bool) :
    handlerCheck site args = some (.missing true "E4108") ↔
      (site = .plain ∨ site = .layer) ∧ args = false := by
  cases site <;> cases args <;> decide

theorem empty_opens (site : SupplySite) :
    handlerCheck site true = some .accept := by
  cases site <;> rfl

theorem named_is_not_an_implicit_open :
    handlerCheck .named false = none ∧
    handlerCheck .named true = some .accept ∧
    handlerCheck .plain false = some (.missing true "E4108") := by decide

end Emela.NamedSupply
