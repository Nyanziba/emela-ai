import Emela.Structural

/-! Self-comparison with sharing. An address identifies one immutable cell.
    A finite unfolding supplies the specification and a rank for every address.
    The evaluator reads only the cells, never the specification. -/
namespace Emela.Shared
open Structural Extracted

inductive Cell where
  | leaf (nan : Bool)
  | pair (left right : Nat)

abbrev Read := Nat → Cell

structure Unfolding (read : Read) where
  value : Nat → Value
  leaf : ∀ i nan, read i = .leaf nan → value i = .atom nan
  pair : ∀ i a b, read i = .pair a b → value i = .pair (value a) (value b)

def mark (i n : Nat) (seen : List Nat) : List Nat :=
  if (n + 1) % eqMemoPeriod = 0 then i :: seen else seen

/-- A step pops one address. The count tracks expanded objects, excluding cache hits.
    Exhausting fuel is distinct from returning false. -/
def visit (read : Read) (floats : Bool) :
    Nat → List Nat → List Nat → Nat → Option (Bool × Nat)
  | _, [], _, n => some (true, n)
  | 0, _ :: _, _, _ => none
  | fuel+1, i :: tail, seen, n =>
    match read i with
    | .leaf nan =>
      if nan then some (false, n) else visit read floats fuel tail seen n
    | .pair a b =>
      if eqSkip true floats true (decide (i ∈ seen)) then visit read floats fuel tail seen n
      else visit read floats fuel (a :: b :: tail) (mark i n seen) (n+1)

theorem period : eqMemoPeriod = 8 := by decide

theorem type_limit (n : Nat) : eqOverTypeLimit n = true ↔ 1000 < n := by
  simp [eqOverTypeLimit]

theorem hit (floats : Bool) (i : Nat) (seen : List Nat) :
    eqSkip true floats true (decide (i ∈ seen)) = true ↔ floats = false ∨ i ∈ seen := by
  simp [eqSkip]

variable {read : Read}

-- A remembered parent can still be under inspection. It would be unsound to
-- assume that all remembered objects are free of NaN. Keep a smaller pending
-- witness instead, so an identity shortcut cannot discard the last bad path.
private inductive Pending (u : Unfolding read) (floats : Bool)
    (todo seen : List Nat) : Bool → Prop where
  | clear (ok : ∀ j ∈ todo, hasNaN (u.value j) = false) : Pending u floats todo seen true
  | found (flag : floats = true) (j : Nat) (mem : j ∈ todo)
      (nan : hasNaN (u.value j) = true)
      (smaller : ∀ k ∈ seen, hasNaN (u.value k) = true → nodes (u.value j) < nodes (u.value k)) :
      Pending u floats todo seen false

private theorem pop {u : Unfolding read} {floats expected : Bool}
    {todo seen : List Nat} {i : Nat}
    (inv : Pending u floats (i :: todo) seen expected)
    (skip : hasNaN (u.value i) = false ∨ floats = false ∨ i ∈ seen) :
    Pending u floats todo seen expected := by
  cases inv with
  | clear ok => exact .clear fun j h => ok j (List.mem_cons_of_mem _ h)
  | found flag j mem nan smaller =>
    refine .found flag j ?_ nan smaller
    rcases List.mem_cons.mp mem with rfl | rest
    · rcases skip with good | off | prev
      · simp_all
      · simp_all
      · exact (Nat.lt_irrefl _ (smaller _ prev nan)).elim
    · exact rest

private theorem expand {u : Unfolding read} {floats expected : Bool} {todo seen : List Nat}
    {i a b : Nat} (n : Nat) (cell : read i = .pair a b)
    (inv : Pending u floats (i :: todo) seen expected) :
    Pending u floats (a :: b :: todo) (mark i n seen) expected := by
  have tree := u.pair i a b cell
  have keep : ∀ k ∈ mark i n seen, k = i ∨ k ∈ seen := by
    intro k hk
    unfold mark at hk
    split at hk
    · exact List.mem_cons.mp hk
    · exact .inr hk
  cases inv with
  | clear ok =>
    have clean := ok i (by simp)
    rw [tree, hasNaN] at clean
    simp only [Bool.or_eq_false_iff] at clean
    apply Pending.clear
    simp only [List.forall_mem_cons]
    exact ⟨clean.1, clean.2, fun j h => ok j (List.mem_cons_of_mem _ h)⟩
  | found flag j mem nan smaller =>
    by_cases earlier : hasNaN (u.value i) = true ∧ nodes (u.value i) ≤ nodes (u.value j)
    · obtain ⟨bad, le⟩ := earlier
      have child : ∃ z ∈ [a, b], hasNaN (u.value z) = true ∧ nodes (u.value z) < nodes (u.value i) := by
        rw [tree, hasNaN, Bool.or_eq_true] at bad
        rcases bad with h | h
        · exact ⟨a, by simp, h, by rw [tree, nodes]; omega⟩
        · exact ⟨b, by simp, h, by rw [tree, nodes]; omega⟩
      obtain ⟨z, hz, badz, lt⟩ := child
      refine .found flag z ?_ badz ?_
      · simp at hz
        rcases hz with rfl | rfl <;> simp
      · intro k hk badk
        rcases keep k hk with rfl | prev
        · exact lt
        · exact Nat.lt_trans (Nat.lt_of_lt_of_le lt le) (smaller k prev badk)
    · have rest : j ∈ todo := by
        rcases List.mem_cons.mp mem with rfl | rest
        · exact (earlier ⟨nan, Nat.le_refl _⟩).elim
        · exact rest
      refine .found flag j (by simp [rest]) nan ?_
      intro k hk badk
      rcases keep k hk with rfl | prev
      · exact Nat.lt_of_not_ge (fun h => earlier ⟨badk, h⟩)
      · exact smaller k prev badk

private theorem correct {u : Unfolding read} {floats expected : Bool}
    {todo seen : List Nat} {n steps fuel : Nat} {actual : Bool}
    (inv : Pending u floats todo seen expected)
    (ran : visit read floats fuel todo seen n = some (actual, steps)) : actual = expected := by
  induction fuel generalizing todo seen n with
  | zero =>
    cases todo with
    | nil => cases inv <;> simp_all [visit]
    | cons => simp [visit] at ran
  | succ fuel ih =>
    cases todo with
    | nil => cases inv <;> simp_all [visit]
    | cons i todo =>
      rw [visit] at ran
      cases cell : read i with
      | leaf nan =>
        rw [cell] at ran
        cases nan with
        | false =>
          exact ih (pop inv (.inl (by rw [u.leaf i false cell, hasNaN]))) ran
        | true =>
          cases inv with
          | clear ok =>
            have h := ok i (by simp)
            simp [u.leaf i true cell, hasNaN] at h
          | found =>
            cases ran
            rfl
      | pair a b =>
        rw [cell] at ran
        simp only [hit] at ran
        split at ran
        · next skip => exact ih (pop inv (.inr skip)) ran
        · exact ih (expand n cell inv) ran

/-- Each eighth expansion adds a fresh object to the remembered addresses. -/
theorem bounded (read : Read) (floats : Bool) (objects : List Nat)
    (covers : ∀ i a b, read i = .pair a b → i ∈ objects)
    (todo seen : List Nat) (n fuel : Nat)
    (unique : seen.Nodup) (known : seen ⊆ objects) (count : seen.length = n / 8)
    (bound : n ≤ 8 * objects.length)
    (time : 2 * (8 * objects.length - n) + todo.length ≤ fuel) :
    ∃ answer steps, visit read floats fuel todo seen n = some (answer, steps) ∧
      steps ≤ 8 * objects.length := by
  induction fuel generalizing n seen todo with
  | zero =>
    cases todo with
    | nil => exact ⟨true, n, rfl, bound⟩
    | cons => simp at time
  | succ fuel ih =>
    cases todo with
    | nil => exact ⟨true, n, rfl, bound⟩
    | cons i todo =>
      simp only [List.length_cons] at time
      rw [visit]
      cases cell : read i with
      | leaf nan =>
        cases nan
        · exact ih todo seen n unique known count bound (by omega)
        · exact ⟨false, n, rfl, bound⟩
      | pair a b =>
        simp only [hit]
        split
        · exact ih todo seen n unique known count bound (by omega)
        · next walk =>
          have fresh : (i :: seen).Nodup := List.nodup_cons.mpr ⟨fun h => walk (.inr h), unique⟩
          have sub : i :: seen ⊆ objects := List.cons_subset.mpr ⟨covers i a b cell, known⟩
          have limit := fresh.length_le_of_subset sub
          simp only [List.length_cons] at limit
          apply ih (a :: b :: todo) (mark i n seen) (n+1)
          · unfold mark; split <;> assumption
          · unfold mark; split <;> assumption
          · unfold mark
            rw [period]
            split
            · rw [List.length_cons]; omega
            · omega
          · omega
          · simp only [List.length_cons]; omega

theorem self_comparison (u : Unfolding read) (root : Nat) (floats : Bool)
    (flag : hasNaN (u.value root) = true → floats = true)
    (objects : List Nat) (covers : ∀ i a b, read i = .pair a b → i ∈ objects) :
    ∃ steps ≤ 8 * objects.length,
      visit read floats (16 * objects.length + 1) [root] [] 0 =
        some (!hasNaN (u.value root), steps) := by
  obtain ⟨answer, steps, ran, bound⟩ :=
    bounded read floats objects covers [root] [] 0 (16 * objects.length + 1)
      (by simp) (by simp) rfl (by omega) (by simp; omega)
  have inv : Pending u floats [root] [] (!hasNaN (u.value root)) := by
    cases h : hasNaN (u.value root) with
    | false => exact .clear (by simpa using h)
    | true => exact .found (flag h) root (by simp) h (by simp)
  rw [correct inv ran] at ran
  exact ⟨steps, bound, ran⟩

end Emela.Shared
