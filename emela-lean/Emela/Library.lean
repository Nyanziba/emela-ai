import Emela.Extracted

/-! Pure total callbacks and fully constructed arguments. In [api.result],
Ok is encoded as Except.ok and Err as Except.error. For [api.bool], a parse
failure is represented by its input field. -/
namespace Emela.Library
open Extracted
variable {α β γ ε : Type}

theorem option_observations (a : Option α) (fallback : α) :
    optOr fallback a = a.getD fallback ∧ isSome a = a.isSome ∧ isNone a = a.isNone := by
  cases a <;> exact ⟨rfl, rfl, rfl⟩

theorem option_map (a : Option α) (f : α → β) :
    optMap f a = a.map f := by cases a <;> rfl

theorem option_and_then (a : Option α) (f : α → Option β) :
    optBind f a = a.bind f := by cases a <;> rfl

theorem option_fusion (a : Option α) (f : α → β) (g : β → γ) :
    optMap g (optMap f a) = optMap (fun x => g (f x)) a := by cases a <;> rfl

theorem option_associative (a : Option α) (f : α → Option β) (g : β → Option γ) :
    optBind g (optBind f a) = optBind (fun x => optBind g (f x)) a := by cases a <;> rfl

theorem exact_failure (a : Option α) (e t : ε) :
    orFail e a = .error t ↔ a = none ∧ e = t := by cases a <;> simp [orFail]

theorem or_fail_preserves (a : Option α) (e : ε) : okValue (orFail e a) = a := by
  cases a <;> rfl

theorem result_observations (r : Except ε α) (fallback : α) :
    resultOr fallback r = optOr fallback (okValue r) ∧
    isOk r = isSome (okValue r) ∧ isErr r = isSome (errValue r) ∧
    isOk r = !isErr r := by
  cases r <;> exact ⟨rfl, rfl, rfl, rfl⟩

theorem result_preserves_payload (r : Except ε α) (x : α) (e : ε) :
    (okValue r = some x ↔ r = .ok x) ∧ (errValue r = some e ↔ r = .error e) := by
  cases r <;> simp [okValue, errValue]

theorem bool_roundtrip (b : Bool) : parseBool (boolText b) = .ok b := by
  cases b <;> rfl

theorem bool_parse_exact (s : String) :
    (parseBool s = .ok true ↔ s = "True") ∧ (parseBool s = .ok false ↔ s = "False") ∧
    (parseBool s = .error s ↔ s ≠ "True" ∧ s ≠ "False") := by
  unfold parseBool
  split <;> simp_all

end Emela.Library
