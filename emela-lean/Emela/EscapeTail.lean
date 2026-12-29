import Emela.Tail

/-! A target and its guards have already produced a result or chosen an arm.
    Model the state and trace at this boundary, including unhandled exits. -/
namespace Emela.EscapeTail
open Tail Extracted

variable {σ : Type}

/-- The target or the tests can finish the expression without running an arm.
    On a match the continuation receives the state after all the tests. -/
inductive Route (σ : Type) where
  | done (result : Result σ)
  | arm (index : Nat) (state : σ) (trace : List Nat)

def dispatch {α : Type} (run : α → Run σ) (arms : List α) : Route σ → Option (Result σ)
  | .done r => some r
  | .arm i s log => arms[i]?.map fun b => prepend log (run b s)

theorem detection (arms : List (Body σ)) :
    tailInArms hasCall arms = true ↔ ∃ b ∈ arms, hasCall b = true := by
  simp [tailInArms]

theorem no_call_left (arms : List (Body σ)) :
    ∀ c ∈ rewriteArms lower arms, noSelfCall c = true := by
  simp [rewriteArms, all_tail_calls_replaced]

theorem dispatch_correct (arms : List (Body σ)) (outcome : Route σ) :
    dispatch execute (rewriteArms lower arms) outcome = dispatch source arms outcome := by
  cases outcome with
  | done => rfl
  | arm i s log =>
    simp only [dispatch, rewriteArms, List.getElem?_map]
    cases arms[i]? <;> simp [body_correct]

theorem selected_jump (arms : List (Body σ)) (i : Nat) (s : σ) (log : List Nat)
    (f : ShortCircuit.Step σ) (picked : arms[i]? = some (.selfCall f)) :
    dispatch execute (rewriteArms lower arms) (.arm i s log) = some (prepend log (jump f s)) := by
  rw [dispatch_correct]
  simp [dispatch, picked, source]

theorem target_preserved (arms : List (Body σ)) (result : Result σ) :
    dispatch execute (rewriteArms lower arms) (.done result) = some result := rfl

end Emela.EscapeTail
