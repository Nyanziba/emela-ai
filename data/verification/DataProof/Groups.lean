import DataProof.Bounds

namespace DataProof

variable {α κ σ ε : Type} [DecidableEq κ]

-- A lookup models the observable part of each map. Keys must agree with Emela Ord.
def sameKey (key : α → κ) (k : κ) (x : α) : Bool := decide (key x = k)

def addCount (key : α → κ) (m : κ → Int) (x : α) (k : κ) : Int :=
  if key x = k then wrap (m k + 1) else m k

def countBy (key : α → κ) (xs : List α) (k : κ) : Option Int :=
  let n := xs.foldl (addCount key) (fun _ => 0) k
  if n = 0 then none else some n

theorem count_fold (key : α → κ) (xs : List α) (k : κ) (m : κ → Int)
    (lo : 0 ≤ m k) (fit : m k + (xs.filter (sameKey key k)).length ≤ maxInt) :
    xs.foldl (addCount key) m k = m k + (xs.filter (sameKey key k)).length := by
  induction xs generalizing m with
  | nil => simp
  | cons x rest ih =>
    rw [List.foldl_cons]
    by_cases pos : key x = k
    · simp only [List.filter_cons, sameKey, pos, decide_true, ite_true, List.length_cons] at fit ⊢
      have new : addCount key m x k = m k + 1 := by
        rw [addCount, ite_eq_left pos, wrap_exact _ (by omega) (by omega)]
      rw [ih _ (by rw [new]; omega) (by rw [new]; omega), new]
      omega
    · simp only [List.filter_cons, sameKey, pos, decide_false, Bool.false_eq_true, ite_false] at fit ⊢
      have same : addCount key m x k = m k := by simp [addCount, pos]
      rw [ih _ (by rwa [same]) (by rwa [same]), same]

theorem count_by_exact (key : α → κ) (xs : List α) (k : κ)
    (fit : ((xs.filter (sameKey key k)).length : Int) ≤ maxInt) :
    countBy key xs k =
      if (xs.filter (sameKey key k)).length = 0 then none
      else some ((xs.filter (sameKey key k)).length : Int) := by
  unfold countBy
  rw [count_fold key xs k _ (by simp) (by simpa)]
  simp

theorem counts_exact [DecidableEq α] (xs : List α) (x : α)
    (fit : ((xs.filter (sameKey id x)).length : Int) ≤ maxInt) :
    countBy id xs x = if (xs.filter (sameKey id x)).length = 0 then none
      else some ((xs.filter (sameKey id x)).length : Int) :=
  count_by_exact id xs x fit

def prepend (key : α → κ) (m : κ → List α) (x : α) (k : κ) : List α :=
  if key x = k then x :: m k else m k

def groupBy (key : α → κ) (xs : List α) (k : κ) : List α :=
  (xs.foldl (prepend key) (fun _ => []) k).reverse

theorem group_fold (key : α → κ) (xs : List α) (k : κ) (m : κ → List α) :
    (xs.foldl (prepend key) m k).reverse = (m k).reverse ++ xs.filter (sameKey key k) := by
  induction xs generalizing m with
  | nil => simp
  | cons x xs ih =>
    rw [List.foldl_cons, ih]
    by_cases pos : key x = k <;> simp [prepend, sameKey, pos]

theorem group_by_in_order (key : α → κ) (xs : List α) (k : κ) :
    groupBy key xs k = xs.filter (sameKey key k) := by
  simp [groupBy, group_fold]

theorem count_group_agree (key : α → κ) (xs : List α) (k : κ)
    (fit : ((groupBy key xs k).length : Int) ≤ maxInt) :
    (countBy key xs k).getD 0 = ((groupBy key xs k).length : Int) := by
  rw [group_by_in_order] at fit ⊢
  rw [count_by_exact _ _ _ fit]
  split
  · rename_i empty
    rw [empty]; rfl
  · rfl

abbrev Seen (κ : Type) := κ → Bool

def insertKey (seen : Seen κ) (k : κ) : Seen κ :=
  fun t => if k = t then true else seen t

def keep (key : α → κ) (acc : Seen κ × List α) (x : α) : Seen κ × List α :=
  if acc.1 (key x) then acc else (insertKey acc.1 (key x), x :: acc.2)

def uniqueBy (key : α → κ) (xs : List α) : List α :=
  (xs.foldl (keep key) (fun _ => false, [])).2.reverse

def firsts (key : α → κ) (seen : Seen κ) : List α → List α
  | [] => []
  | x :: xs =>
    if seen (key x) then firsts key seen xs
    else x :: firsts key (insertKey seen (key x)) xs

theorem firsts_fold (key : α → κ) (xs : List α) (seen : Seen κ) (acc : List α) :
    (xs.foldl (keep key) (seen, acc)).2.reverse = acc.reverse ++ firsts key seen xs := by
  induction xs generalizing seen acc with
  | nil => simp [firsts]
  | cons x xs ih =>
    cases eq : seen (key x) <;> simp [firsts, keep, eq, ih]

theorem firsts_order (key : α → κ) (xs : List α) (seen : Seen κ) :
    (firsts key seen xs).Sublist xs := by
  induction xs generalizing seen with
  | nil => exact .slnil
  | cons x xs ih =>
    rw [firsts]
    split
    · exact (ih _).cons _
    · exact (ih _).cons_cons _

theorem firsts_once (key : α → κ) (xs : List α) (k : κ) (seen : Seen κ) :
    (firsts key seen xs).filter (sameKey key k) =
      if seen k then [] else (xs.find? (sameKey key k)).toList := by
  induction xs generalizing seen with
  | nil => simp [firsts]
  | cons x xs ih =>
    rw [firsts]
    by_cases hit : key x = k
    · cases s : seen k <;> simp [hit, s, ih, sameKey, insertKey]
    · cases s : seen (key x) <;> simp [ih, sameKey, hit, insertKey]

theorem unique_by_first (key : α → κ) (xs : List α) (k : κ) :
    (uniqueBy key xs).Sublist xs ∧
    (uniqueBy key xs).filter (sameKey key k) = (xs.find? (sameKey key k)).toList := by
  simp only [uniqueBy, firsts_fold, List.reverse_nil, List.nil_append]
  exact ⟨firsts_order _ _ _, by rw [firsts_once]; rfl⟩

theorem unique_first [DecidableEq α] (xs : List α) (k : α) :
    (uniqueBy id xs).filter (sameKey id k) = (xs.find? (sameKey id k)).toList :=
  (unique_by_first id xs k).2

-- Call the selector once per item, stopping without evaluating any suffix after failure.
def foldKeys (f : α → Except ε κ) (step : σ → α → κ → σ) (a : σ) :
    List α → Except ε σ
  | [] => .ok a
  | x :: xs => match f x with
    | .error e => .error e
    | .ok k => foldKeys f step (step a x k) xs

omit [DecidableEq κ] in
theorem selector_stops (f : α → Except ε κ) (step : σ → α → κ → σ) (a : σ)
    (pre post : List α) (x : α) (e : ε)
    (before : ∀ y ∈ pre, ∃ k, f y = .ok k) (bad : f x = .error e) :
    foldKeys f step a (pre ++ x :: post) = .error e := by
  induction pre generalizing a with
  | nil => simp [foldKeys, bad]
  | cons y ys ih =>
    obtain ⟨k, h⟩ := before y (by simp)
    simpa [foldKeys, h] using ih (step a y k) (fun z hz => before z (by simp [hz]))

omit [DecidableEq κ] in
theorem selector_success (f : α → Except ε κ) (step : σ → α → κ → σ)
    (a : σ) (xs : List α) (key : α → κ) (ok : ∀ x ∈ xs, f x = .ok (key x)) :
    foldKeys f step a xs = .ok (xs.foldl (fun state x => step state x (key x)) a) := by
  induction xs generalizing a with
  | nil => rfl
  | cons x xs ih =>
    have head := ok x (by simp)
    simpa [foldKeys, head] using ih (step a x (key x)) (fun y hy => ok y (by simp [hy]))

end DataProof
