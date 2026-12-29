import Emela.Checker

/-! [task.interrupt], [dyn.suspend]. The input is the finite expression tree
    after marking calls. Sequence represents the children enumerated by Core.
    A mark can occur on an untaken branch. No scheduler behavior is assumed. -/
namespace Emela.Suspension
open Checker

inductive Tree where
  | empty
  | pair (left right : Tree)
  | wrap (site : HoldSite) (children : Tree)

def scan : Tree → Bool
  | .empty => false
  | .pair l r => scan l || scan r
  | .wrap site body => holdStep (scan body) site

def marked (site : HoldSite) : Prop :=
  site = .call true ∨ site = .capture true ∨ site = .stop

-- A marked site is visible if no enclosing lambda hides its body.
def visible : Tree → Prop
  | .empty => False
  | .pair l r => visible l ∨ visible r
  | .wrap site body => marked site ∨ (site ≠ .lambda ∧ visible body)

theorem step_iff (site : HoldSite) (children : Bool) :
    holdStep children site = true ↔ marked site ∨ site ≠ .lambda ∧ children = true := by
  cases site with
  | call b | capture b => cases b <;> simp [holdStep, marked]
  | _ => simp [holdStep, marked]

theorem scan_iff (t : Tree) : scan t = true ↔ visible t := by
  induction t with
  | empty => simp [scan, visible]
  | pair _ _ l r => simp [scan, visible, l, r]
  | wrap _ _ ih => simp only [scan, step_iff, visible, ih]

inductive Context where
  | hole
  | left (c : Context) (r : Tree)
  | right (l : Tree) (c : Context)
  | outer (site : HoldSite) (c : Context)

def plug (x : Tree) : Context → Tree
  | .hole => x
  | .left c r => .pair (plug x c) r
  | .right l c => .pair l (plug x c)
  | .outer site c => .wrap site (plug x c)

def exposed : Context → Prop
  | .hole => True
  | .left c _ | .right _ c => exposed c
  | .outer site c => site ≠ .lambda ∧ exposed c

theorem context_iff (c : Context) (x : Tree) :
    scan (plug x c) = true ↔ scan (plug .empty c) = true ∨ (exposed c ∧ scan x = true) := by
  simp only [scan_iff]
  induction c with
  | hole => simp [plug, visible, exposed]
  | left _ _ ih | right _ _ ih | outer _ _ ih =>
    simp only [plug, visible, exposed, ih]
    grind

-- Adding a suspending call matters only if it is visible and the rest of the
-- release has no independent reason to hold off interruption.
theorem changes_iff (c : Context) (x : Tree) :
    scan (plug x c) ≠ scan (plug .empty c) ↔
      scan (plug .empty c) = false ∧ exposed c ∧ scan x = true := by
  have same := context_iff c x
  cases a : scan (plug x c) <;> cases b : scan (plug .empty c) <;>
    simp_all

theorem lambda_opaque (c : Context) (x y : Tree) :
    scan (plug x (.outer .lambda c)) = scan (plug y (.outer .lambda c)) := by
  rfl

end Emela.Suspension
