import Std

/-! [api.list]. Finite sequences. The representation of a nonnegative index
is mathematical unless a bound on the 32-bit counter is explicit. -/
namespace Emela.Lists
variable {α β : Type}

def fold (f : β → α → β) : List α → β → β
  | [], z => z
  | x :: xs, z => fold f xs (f z x)

theorem fold_left (f : β → α → β) (xs : List α) (z : β) :
    fold f xs z = xs.foldl f z := by
  induction xs generalizing z <;> simp_all [fold]

def reverseOnto : List α → List α → List α
  | [], acc => acc
  | x :: xs, acc => reverseOnto xs (x :: acc)

theorem reverse_onto (xs acc : List α) : reverseOnto xs acc = xs.reverse ++ acc := by
  induction xs generalizing acc <;> simp_all [reverseOnto]

def reverse (xs : List α) := reverseOnto xs []

def append (xs ys : List α) := reverseOnto (reverse xs) ys

theorem reverse_order (xs : List α) : reverse xs = xs.reverse := by
  simp [reverse, reverse_onto]

theorem append_order (xs ys : List α) : append xs ys = xs ++ ys := by
  simp [append, reverse_order, reverse_onto]

def map (f : α → β) (xs : List α) :=
  reverse (fold (fun acc x => f x :: acc) xs [])

theorem map_order (f : α → β) (xs : List α) : map f xs = xs.map f := by
  suffices ∀ acc, reverse (fold (fun acc x => f x :: acc) xs acc) =
      acc.reverse ++ xs.map f from by simpa [map] using this []
  intro acc
  induction xs generalizing acc with
  | nil => simp [fold, reverse_order]
  | cons _ _ ih => simp [fold, ih]

def filter (p : α → Bool) (xs : List α) :=
  reverse (fold (fun acc x => if p x then x :: acc else acc) xs [])

theorem filter_order (p : α → Bool) (xs : List α) : filter p xs = xs.filter p := by
  suffices ∀ acc, reverse (fold (fun acc x => if p x then x :: acc else acc) xs acc) =
      acc.reverse ++ xs.filter p from by simpa [filter] using this []
  intro acc
  induction xs generalizing acc with
  | nil => simp [fold, reverse_order]
  | cons x _ ih => cases h : p x <;> simp [fold, ih, h]

def flatten (xss : List (List α)) :=
  fold (fun acc xs => append xs acc) (reverse xss) []

theorem flatten_order (xss : List (List α)) : flatten xss = xss.flatten := by
  rw [flatten, fold_left, reverse_order, List.foldl_reverse]
  induction xss <;> simp_all [append_order]

theorem flat_map_order (f : α → List β) (xs : List α) :
    flatten (map f xs) = xs.flatMap f := by
  rw [flatten_order, map_order]
  induction xs <;> simp_all

def filterOnto (f : α → Option β) : List α → List β → List β
  | [], acc => reverse acc
  | x :: xs, acc =>
    match f x with
    | some y => filterOnto f xs (y :: acc)
    | none => filterOnto f xs acc

theorem filter_map_order (f : α → Option β) (xs : List α) (acc : List β) :
    filterOnto f xs acc = acc.reverse ++ xs.filterMap f := by
  induction xs generalizing acc with
  | nil => simp [filterOnto, reverse_order]
  | cons x _ ih => cases h : f x <;> simp [filterOnto, h, ih]

def partitionFrom (p : α → Bool) (xs ys ns : List α) :=
  let (yes, no) := fold (fun (b : List α × List α) x =>
    if p x then (x :: b.1, b.2) else (b.1, x :: b.2)) xs (ys, ns)
  (reverse yes, reverse no)

theorem partition_order (p : α → Bool) (xs ys ns : List α) :
    partitionFrom p xs ys ns =
      (ys.reverse ++ xs.filter p, ns.reverse ++ xs.filter (fun x => !(p x))) := by
  induction xs generalizing ys ns with
  | nil => simp [partitionFrom, fold, reverse_order]
  | cons x xs ih =>
    cases h : p x
    · simpa [partitionFrom, fold, h, List.filter_cons] using ih ys (x :: ns)
    · simpa [partitionFrom, fold, h, List.filter_cons] using ih (x :: ys) ns

def zipOnto : List α → List β → List (α × β) → List (α × β)
  | x :: xs, y :: ys, acc => zipOnto xs ys ((x, y) :: acc)
  | _, _, acc => reverse acc

theorem zip_order (xs : List α) (ys : List β) (acc : List (α × β)) :
    zipOnto xs ys acc = acc.reverse ++ xs.zip ys := by
  induction xs generalizing ys acc with
  | nil => simp [zipOnto, reverse_order]
  | cons _ _ ih => cases ys <;> simp [zipOnto, reverse_order, ih]

theorem zip_shorter (xs : List α) (ys : List β) :
    (zipOnto xs ys []).length = min xs.length ys.length := by
  simp [zip_order]

def unzip (xs : List (α × β)) : List α × List β :=
  fold (fun b x => (x.1 :: b.1, x.2 :: b.2)) (reverse xs) ([], [])

theorem unzip_order (xs : List (α × β)) : unzip xs = (xs.map Prod.fst, xs.map Prod.snd) := by
  rw [unzip, fold_left, reverse_order, List.foldl_reverse]
  induction xs <;> simp_all

def countOnto : List α → Int → Int
  | [], n => n
  | _ :: xs, n => countOnto xs ((n + 1).bmod (2 ^ 32))

theorem count_exact (xs : List α) (n : Int) (hn : 0 ≤ n) (fit : n + xs.length ≤ 2147483647) :
    countOnto xs n = n + xs.length := by
  induction xs generalizing n with
  | nil => simp [countOnto]
  | cons x xs ih =>
    simp only [List.length_cons, Int.natCast_succ] at *
    rw [countOnto, Int.bmod_eq_of_le_mul_two (by omega) (by omega), ih (n + 1) (by omega) (by omega)]
    omega

def get : List α → Int → Option α
  | [], _ => none
  | x :: xs, i => if i < 0 then none else if i = 0 then some x else get xs (i - 1)

theorem get_index (xs : List α) (i : Int) :
    get xs i = if i < 0 then none else xs[i.toNat]? := by
  induction xs generalizing i with
  | nil => simp [get]
  | cons x xs ih =>
    by_cases n : i < 0
    · simp [get, n]
    by_cases z : i = 0
    · simp [get, z]
    have step : i.toNat = (i - 1).toNat + 1 := by omega
    rw [step]
    simp [get, n, z, ih, show ¬ i - 1 < 0 by omega]

def takeOnto : List α → Int → List α → List α
  | [], _, acc => reverse acc
  | x :: xs, i, acc => if i ≤ 0 then reverse acc else takeOnto xs (i-1) (x :: acc)

def drop : List α → Int → List α
  | [], _ => []
  | x :: xs, i => if i ≤ 0 then x :: xs else drop xs (i - 1)

theorem take_order (xs acc : List α) (i : Int) :
    takeOnto xs i acc = acc.reverse ++ xs.take i.toNat := by
  induction xs generalizing i acc with
  | nil => simp [takeOnto, reverse_order]
  | cons x xs ih =>
    by_cases z : i ≤ 0
    · simp [takeOnto, z, reverse_order, show i.toNat = 0 by omega]
    · rw [show i.toNat = (i-1).toNat + 1 by omega]
      simp [takeOnto, z, ih]

theorem drop_order (xs : List α) (i : Int) : drop xs i = xs.drop i.toNat := by
  induction xs generalizing i with
  | nil => simp [drop]
  | cons x xs ih =>
    by_cases z : i ≤ 0
    · simp [drop, z, show i.toNat = 0 by omega]
    · rw [show i.toNat = (i-1).toNat + 1 by omega]
      simp [drop, z, ih]

theorem split_reconstruct (xs : List α) (i : Int) :
    append (takeOnto xs i []) (drop xs i) = xs := by
  simp [append_order, take_order, drop_order]

end Emela.Lists
