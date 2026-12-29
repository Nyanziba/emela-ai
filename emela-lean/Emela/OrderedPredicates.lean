import Emela.Checker

/-! Ordered observations of Map.any, Map.all and their Set delegates.
    none represents a predicate failure. The trace includes the failing call. -/
namespace Emela.OrderedPredicates
open Checker
variable {α : Type}

inductive Tree (α : Type) where
  | empty
  | node (left : Tree α) (item : α) (right : Tree α)

def inorder : Tree α → List α
  | .empty => []
  | .node left item right => inorder left ++ item :: inorder right

abbrev Trace (α : Type) := List α × Option Bool

def combine (neutral : Bool) (a b : Trace α) : Trace α :=
  if a.2 = some neutral then (a.1 ++ b.1, b.2) else a

def walk (neutral : Bool) (f : α → Option Bool) : Tree α → Trace α
  | .empty => ([], some neutral)
  | .node left item right =>
    combine neutral (walk neutral f left) (combine neutral ([item], f item) (walk neutral f right))

def scan (neutral : Bool) (f : α → Option Bool) : List α → Trace α
  | [] => ([], some neutral)
  | x :: xs => combine neutral ([x], f x) (scan neutral f xs)

theorem scan_append (b : Bool) (f : α → Option Bool) (xs ys : List α) :
    scan b f (xs ++ ys) = combine b (scan b f xs) (scan b f ys) := by
  induction xs with
  | nil => simp [scan, combine]
  | cons x xs ih =>
    by_cases h : f x = some b
    · simp [scan, ih, combine, h]
      split <;> simp
    · simp [scan, combine, h]

theorem tree_order (b : Bool) (f : α → Option Bool) (t : Tree α) :
    walk b f t = scan b f (inorder t) := by
  induction t with
  | empty => rfl
  | node l x r left right => rw [inorder, scan_append, walk, left, right, scan]

theorem all_visited (b : Bool) (f : α → Option Bool) (xs : List α)
    (keeps : ∀ x ∈ xs, f x = some b) : scan b f xs = (xs, some b) := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    have tail := ih (fun y hy => keeps y (by simp [hy]))
    simp [scan, combine, tail, keeps x (by simp)]

theorem first_stop (b : Bool) (f : α → Option Bool) (t : Tree α)
    (before after : List α) (x : α) (order : inorder t = before ++ x :: after)
    (keeps : ∀ y ∈ before, f y = some b) (stop : f x ≠ some b) :
    walk b f t = (before ++ [x], f x) := by
  rw [tree_order, order, scan_append, all_visited b f before keeps]
  simp [scan, combine, stop]

theorem any_result (f : α → Bool) (t : Tree α) :
    (walk anyNeutral (fun x => some (f x)) t).2 = some ((inorder t).any f) := by
  rw [tree_order]
  generalize inorder t = xs
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    cases h : f x <;> simp [scan, combine, anyNeutral, h] at ih ⊢ <;> assumption

theorem all_result (f : α → Bool) (t : Tree α) :
    (walk allNeutral (fun x => some (f x)) t).2 = some ((inorder t).all f) := by
  rw [tree_order]
  generalize inorder t = xs
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    cases h : f x <;> simp [scan, combine, allNeutral, h] at ih ⊢ <;> assumption

theorem set_projection (b : Bool) (f : α → Option Bool) (tree : Tree (α × Unit)) :
    let result := walk b (fun p => f p.1) tree
    (result.1.map Prod.fst, result.2) = scan b f ((inorder tree).map Prod.fst) := by
  simp only [tree_order]
  generalize inorder tree = pairs
  induction pairs with
  | nil => rfl
  | cons p ps ih =>
    rw [List.map_cons, scan, scan, ← ih]
    unfold combine
    split <;> simp

end Emela.OrderedPredicates
