import Emela.Layout

/-! [lex.continuation]. At each step i is the absolute index of the
current token. The unprocessed suffix has not yet been retagged. A
cached position at or behind i will be recomputed on demand. -/
namespace Emela.LayoutCache
open LayoutRules

theorem refresh (i next count : Nat) (stale : next ≤ i) :
    position i next count = i + 1 + count := by
  unfold position
  split <;> omega

theorem hold (i next count : Nat) (live : ¬ next ≤ i) :
    position i next count = next := by
  unfold position
  split <;> omega

open Layout

def first (i : Nat) (ts : List Token) : Nat :=
  i + (ts.takeWhile ignorable).length

def valid (i next : Nat) (ts : List Token) : Prop :=
  next ≤ i ∨ next = first i ts

def seek (i next : Nat) (ts : List Token) : Nat :=
  position i next (ts.takeWhile ignorable).length

theorem skip_one (i : Nat) (t : Token) (ts : List Token) :
    first i (t :: ts) = if ignorable t then first (i + 1) ts else i := by
  cases h : ignorable t <;> simp [first, List.takeWhile, h] <;> omega

theorem keep (i next : Nat) (t : Token) (ts : List Token)
    (inv : valid i next (t :: ts)) : valid (i + 1) next ts := by
  unfold valid at *
  rw [skip_one] at inv
  split at inv <;> omega

theorem reuse (i next : Nat) (ts : List Token)
    (inv : valid i next (.newline :: ts)) :
    seek i next ts = first (i + 1) ts := by
  unfold valid at inv
  rw [skip_one, show ignorable .newline = true from rfl, ite_eq_left rfl] at inv
  by_cases stale : next ≤ i
  · exact refresh i next _ stale
  · rw [seek, hold i next _ stale]
    exact inv.resolve_left stale

/-- The right endpoint is allowed. It denotes an empty slice at EOF. -/
theorem bounds (i next : Nat) (ts : List Token)
    (inv : valid i next (.newline :: ts)) :
    i + 1 ≤ seek i next ts ∧ seek i next ts ≤ i + 1 + ts.length := by
  rw [reuse i next ts inv]
  have split : ts.takeWhile ignorable ++ ts.dropWhile ignorable = ts := List.takeWhile_append_dropWhile
  have eq := congrArg List.length split
  rw [List.length_append] at eq
  unfold first
  omega

theorem suffix (i next : Nat) (ts : List Token)
    (inv : valid i next (.newline :: ts)) :
    ts.drop (seek i next ts - (i + 1)) = ts.dropWhile ignorable := by
  rw [reuse i next ts inv, first, Nat.add_sub_cancel_left]
  have h (xs ys : List Token) : (xs ++ ys).drop xs.length = ys := by simp
  simpa only [List.takeWhile_append_dropWhile] using
    h (ts.takeWhile ignorable) (ts.dropWhile ignorable)

def startsHere (completed : Bool) : List Token → Bool
  | [] => false
  | t :: ts =>
    direct t ||
    (t == .matchKw && nextAny ts == some .brace) ||
    (t == .insteadName && nextLineToken ts == some .brace) ||
    ((t == .fails || t == .uses) && (nextLineToken ts).any setHead) ||
    (completed && t == .bar)

theorem after_skip (completed : Bool) (ts : List Token) :
    startsHere completed (ts.dropWhile ignorable) = look completed ts := by
  induction ts with
  | nil => rfl
  | cons t ts ih =>
    cases h : ignorable t
    · simp [List.dropWhile, h, look, startsHere]
    · simpa [List.dropWhile, h, look] using ih

def cached (stk : List Token) (p : Phase) (i next : Nat) : List Token → List Bool
  | [] => []
  | t :: ts =>
    if t == .newline then
      if stk.head?.any inside then
        true :: cached stk p (i + 1) next ts
      else
        let pos := seek i next ts
        let cont := startsHere (p == .done) (ts.drop (pos - (i + 1)))
        cont :: cached stk (if cont then p else .out) (i + 1) pos ts
    else if t == .trivia then cached stk p (i + 1) next ts
    else cached (adjust stk t) (advance p t) (i + 1) next ts

theorem agrees (stk : List Token) (p : Phase) (i next : Nat) (ts : List Token)
    (inv : valid i next ts) : cached stk p i next ts = scan stk p ts := by
  induction ts generalizing stk p i next with
  | nil => rfl
  | cons t ts ih =>
    have kept := keep i next t ts inv
    by_cases nl : t = .newline
    · subst t
      cases insideStack : stk.head?.any inside
      · have fresh : valid (i + 1) (seek i next ts) ts := Or.inr (reuse i next ts inv)
        simp [cached, scan, insideStack, suffix i next ts inv, after_skip,
          ih _ _ _ _ fresh]
      · simp [cached, scan, insideStack, ih _ _ _ _ kept]
    · simp [cached, scan, nl, ih _ _ _ _ kept]

theorem newlines (ts : List Token) : cached [] .out 0 0 ts = reference [] [] ts := by
  rw [agrees _ _ _ _ _ (Or.inl (Nat.le_refl 0)), Layout.newlines]

/-- Count only the tokens accepted by `take_while` during cache refreshes.
This excludes checks for a following brace, tokenization, and all other work. -/
def skipped (stk : List Token) (i next : Nat) : List Token → Nat
  | [] => 0
  | t :: ts =>
    if t == .newline then
      if stk.head?.any inside then skipped stk (i + 1) next ts
      else
        let pos := seek i next ts
        (if next ≤ i then pos - (i + 1) else 0) + skipped stk (i + 1) pos ts
    else if t == .trivia then skipped stk (i + 1) next ts
    else skipped (adjust stk t) (i + 1) next ts

theorem remaining (stk : List Token) (i next : Nat) (ts : List Token)
    (inv : valid i next ts) : skipped stk i next ts + (next - i) ≤ ts.length := by
  induction ts generalizing stk i next with
  | nil =>
    simp [valid, first] at inv
    simp [skipped]
    omega
  | cons t ts ih =>
    have kept := keep i next t ts inv
    have same := ih stk _ _ kept
    have changed := ih (adjust stk t) _ _ kept
    simp only [skipped, List.length_cons]
    split
    · rename_i h
      simp at h
      subst t
      split
      · omega
      · have nextInv : valid (i+1) (seek i next ts) ts := Or.inr (reuse i next ts inv)
        have fresh := ih stk _ _ nextInv
        split
        · omega
        · rename_i live
          rw [seek, hold i next _ live] at fresh ⊢
          omega
    · split <;> omega

theorem skipped_bound (ts : List Token) : skipped [] 0 0 ts ≤ ts.length := by
  simpa using remaining [] 0 0 ts (Or.inl (Nat.le_refl 0))

end Emela.LayoutCache
