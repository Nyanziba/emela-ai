import Emela.Lists
import Emela.Extracted

/-! [api.list], [trait.builtin]. The compiler ships a bottom-up merge sort.
Stability is equality of the entire subsequence in every equivalence class,
so payloads of distinct items with tied keys are distinguished. -/
namespace Emela.StableSort
open Lists Extracted
variable {α : Type}

abbrev CmpFn (α : Type) := α → α → Ordering
def le (cmp : CmpFn α) (x y : α) : Bool := cmp x y != .gt
def tie (cmp : CmpFn α) (key x : α) := le cmp x key && le cmp key x
def Sorted (cmp : CmpFn α) (xs : List α) := xs.Pairwise (fun a b => le cmp a b = true)
structure Lawful (cmp : CmpFn α) : Prop where
  trans : ∀ a b c, le cmp a b → le cmp b c → le cmp a c
  total : ∀ a b, (le cmp a b || le cmp b a) = true

theorem ties_go_left (o : Ordering) : takeLeft o = (o != .gt) := by
  cases o <;> rfl

def mergeOnto (cmp : CmpFn α) : List α → List α → List α → List α
  | [], ys, acc => reverseOnto acc ys
  | x :: xs, [], acc => reverseOnto acc (x :: xs)
  | x :: xs, y :: ys, acc =>
    if takeLeft (cmp x y) then mergeOnto cmp xs (y :: ys) (x :: acc)
    else mergeOnto cmp (x :: xs) ys (y :: acc)
termination_by xs ys _ => xs.length + ys.length

theorem merge_order (cmp : CmpFn α) (xs ys acc : List α) :
    mergeOnto cmp xs ys acc = acc.reverse ++ List.merge xs ys (le cmp) := by
  induction xs, ys using List.merge.induct (le cmp) generalizing acc with
  | case1 => simp [mergeOnto, reverse_onto]
  | case2 xs h => cases xs <;> simp_all [mergeOnto, reverse_onto]
  | case3 x xs y ys h ih =>
    have take : takeLeft (cmp x y) = true := (ties_go_left _).trans h
    rw [mergeOnto, ite_eq_left take, ih, List.merge, ite_eq_left h]
    simp
  | case4 x xs y ys h ih =>
    have right : ¬ takeLeft (cmp x y) = true := by rw [ties_go_left]; exact h
    rw [mergeOnto, ite_eq_right right, ih, List.merge, ite_eq_right h]
    simp

/-- If the right element must come first, none of the remaining sorted
left elements can tie it, so passing them preserves their order in every class. -/
theorem skip_left {cmp : CmpFn α} (ok : Lawful cmp) (x y key : α) (xs : List α)
    (ordered : Sorted cmp (x :: xs)) (right : ¬ le cmp x y = true)
    (same : tie cmp key y = true) : (x :: xs).filter (tie cmp key) = [] := by
  apply List.filter_eq_nil_iff.mpr
  intro z hz eq
  have xz : le cmp x z := by
    rcases List.mem_cons.mp hz with rfl | member
    · simpa using ok.total z z
    · exact (List.pairwise_cons.mp ordered).1 z member
  exact right (ok.trans x key y (ok.trans x z key xz (Bool.and_eq_true_iff.mp eq).1)
    (Bool.and_eq_true_iff.mp same).2)

theorem merge_stable {cmp : CmpFn α} (ok : Lawful cmp) (key : α) (xs ys : List α)
    (ordered : Sorted cmp xs) :
    (List.merge xs ys (le cmp)).filter (tie cmp key) =
      xs.filter (tie cmp key) ++ ys.filter (tie cmp key) := by
  induction xs, ys using List.merge.induct (le cmp) with
  | case1 => simp
  | case2 => simp
  | case3 x xs y ys h ih =>
    rw [List.merge, ite_eq_left h, List.filter_cons, ih (List.pairwise_cons.mp ordered).2]
    cases e : tie cmp key x <;> simp [e]
  | case4 x xs y ys h ih =>
    rw [List.merge, ite_eq_right h, List.filter_cons, ih ordered]
    cases e : tie cmp key y with
    | false => simp [e]
    | true =>
      rw [skip_left ok x y key xs ordered h e]
      simp [e]

def pairsOnto (cmp : CmpFn α) : List (List α) → List (List α) → List (List α)
  | a :: b :: rest, acc => pairsOnto cmp rest (mergeOnto cmp a b [] :: acc)
  | [a], acc => reverse (a :: acc)
  | [], acc => reverse acc

def pairs (cmp : CmpFn α) : List (List α) → List (List α)
  | a :: b :: rest => a.merge b (le cmp) :: pairs cmp rest
  | [a] => [a]
  | [] => []

theorem pairs_order (cmp : CmpFn α) (runs acc : List (List α)) :
    pairsOnto cmp runs acc = acc.reverse ++ pairs cmp runs := by
  induction runs using pairs.induct generalizing acc <;>
    simp_all [pairsOnto, pairs, reverse_order, merge_order]

theorem halves (cmp : CmpFn α) (runs : List (List α)) :
    (pairs cmp runs).length = (runs.length + 1) / 2 := by
  induction runs using pairs.induct <;> simp only [pairs, List.length_cons, List.length_nil] <;> omega

def Ready (cmp : CmpFn α) (runs : List (List α)) := ∀ r ∈ runs, Sorted cmp r

structure Preserved (cmp : CmpFn α) (input output : List α) : Prop where
  perm : output.Perm input
  stable : ∀ k, output.filter (tie cmp k) = input.filter (tie cmp k)

theorem one_pass {cmp : CmpFn α} (ok : Lawful cmp) (runs : List (List α)) (h : Ready cmp runs) :
    Ready cmp (pairs cmp runs) ∧ Preserved cmp runs.flatten (pairs cmp runs).flatten := by
  induction runs using pairs.induct with
  | case1 a b rs ih =>
    have ha := h a (by simp)
    have hb := h b (by simp)
    obtain ⟨tailOk, tail⟩ := ih (fun r hr => h r (by simp [hr]))
    rw [pairs]
    constructor
    · intro r hr
      rcases List.mem_cons.mp hr with rfl | ht
      · exact List.pairwise_merge ok.trans ok.total a b ha hb
      · exact tailOk r ht
    · constructor
      · rw [List.flatten_cons, List.flatten_cons, List.flatten_cons, ← List.append_assoc]
        exact (List.merge_perm_append _).append tail.perm
      · intro k
        simp only [List.flatten_cons, List.filter_append, merge_stable ok k a b ha, tail.stable,
          List.append_assoc]
  | case2 | case3 => exact ⟨h, List.Perm.refl _, fun _ => rfl⟩

/-- Record the exact number of passes. The nonempty recursive case always
has fewer runs, regardless of the ordering passed to it. -/
def mergeAll (cmp : CmpFn α) : List (List α) → List α × Nat
  | [] => ([], 0)
  | [a] => (a, 0)
  | a :: b :: rs =>
    let result := mergeAll cmp (pairsOnto cmp (a :: b :: rs) [])
    (result.1, result.2 + 1)
termination_by runs => runs.length
decreasing_by
  rw [pairs_order, List.reverse_nil, List.nil_append, halves]
  simp only [List.length_cons]
  omega

theorem merging {cmp : CmpFn α} (ok : Lawful cmp) (runs : List (List α)) (h : Ready cmp runs) :
    Sorted cmp (mergeAll cmp runs).1 ∧ Preserved cmp runs.flatten (mergeAll cmp runs).1 ∧
    ∀ k : Nat, runs.length ≤ 2^k → (mergeAll cmp runs).2 ≤ k := by
  induction runs using mergeAll.induct cmp with
  | case1 =>
    rw [mergeAll]
    exact ⟨.nil, ⟨.refl _, fun _ => rfl⟩, fun _ _ => Nat.zero_le _⟩
  | case2 a =>
    rw [mergeAll, List.flatten_singleton]
    exact ⟨h a (by simp), ⟨.refl _, fun _ => rfl⟩, fun _ _ => Nat.zero_le _⟩
  | case3 a b rs ih =>
    rw [mergeAll, pairs_order, List.reverse_nil, List.nil_append]
    rw [pairs_order, List.reverse_nil, List.nil_append] at ih
    obtain ⟨ready, pass⟩ := one_pass ok (a :: b :: rs) h
    obtain ⟨sorted, kept, bound⟩ := ih ready
    refine ⟨sorted, ⟨kept.perm.trans pass.perm,
      fun k => (kept.stable k).trans (pass.stable k)⟩, ?_⟩
    intro k n
    cases k with
    | zero => simp at n
    | succ k =>
      apply Nat.succ_le_succ
      apply bound
      rw [halves]
      rw [Nat.pow_succ] at n
      omega

def sortBy (cmp : CmpFn α) (xs : List α) : List α × Nat :=
  mergeAll cmp (Lists.map (fun x => [x]) xs)

theorem stable_sort {cmp : CmpFn α} (ok : Lawful cmp) (xs : List α) :
    Sorted cmp (sortBy cmp xs).1 ∧
    (sortBy cmp xs).1.Perm xs ∧
    (∀ k, (sortBy cmp xs).1.filter (tie cmp k) = xs.filter (tie cmp k)) ∧
    (∀ k : Nat, xs.length ≤ 2^k → (sortBy cmp xs).2 ≤ k) := by
  have ready : Ready cmp (xs.map (fun x => [x])) := by
    intro r hr
    obtain ⟨x, _, rfl⟩ := List.mem_map.mp hr
    simp [Sorted]
  have singles : (xs.map (fun x => [x])).flatten = xs := by
    clear ready
    induction xs <;> simp_all only [List.map_nil, List.flatten_nil, List.map_cons,
      List.flatten_cons, List.singleton_append]
  obtain ⟨ordered, p, bound⟩ := merging ok _ ready
  rw [singles] at p
  rw [List.length_map] at bound
  unfold sortBy
  rw [map_order]
  exact ⟨ordered, p.perm, p.stable, bound⟩

end Emela.StableSort
