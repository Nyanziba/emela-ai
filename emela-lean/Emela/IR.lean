import Std

/-! Small typed domains shared by source extraction and the independent specifications.
A recipe records a method and its guard separately, so losing a zero check is observable. -/

namespace Emela

inductive Arith where
  | add | sub | mul | div | rem
  deriving DecidableEq, Repr

inductive Cmp where
  | eq | ne | lt | le | gt | ge
  deriving DecidableEq, Repr

inductive Width where
  | int | int64 | uint8 | uint | uint64
  deriving DecidableEq, Repr

inductive Logic where
  | both | either
  deriving DecidableEq, Repr

inductive Branch where
  | rhs | shorted
  deriving DecidableEq, Repr

structure Recipe where
  method : Arith
  guardZero : Bool
  deriving DecidableEq, Repr

inductive Fold (α : Type) where
  | literal (value : α)
  | keep
  | panic
  deriving DecidableEq, Repr

def Fold.map {α β : Type} (f : α → β) : Fold α → Fold β
  | .literal x => .literal (f x)
  | .keep => .keep
  | .panic => .panic

end Emela
