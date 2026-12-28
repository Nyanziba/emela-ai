import DataProof.Bounds

namespace DataProof

variable {α β : Type}

def sliceExact (xs : Array α) (lo hi : Int) : Except Problem (Array α) :=
  if validRange lo hi xs.size then .ok (xs.extract lo.toNat hi.toNat)
  else .error (.invalidRange lo hi xs.size)

theorem slice_accepts (xs : Array α) (lo hi : Int) :
    (∃ ys, sliceExact xs lo hi = .ok ys) ↔ 0 ≤ lo ∧ lo ≤ hi ∧ hi ≤ xs.size := by
  simp only [sliceExact, validRange, decide_eq_true_eq]
  split <;> simp_all

theorem slice_rejects (xs : Array α) (lo hi : Int) :
    sliceExact xs lo hi = .error (.invalidRange lo hi xs.size) ↔
    lo < 0 ∨ hi < lo ∨ xs.size < hi := by
  simp only [sliceExact, validRange, decide_eq_true_eq]
  split <;> simp <;> omega

theorem slice_size (xs ys : Array α) (lo hi : Int) (ok : sliceExact xs lo hi = .ok ys) :
    (ys.size : Int) = hi - lo := by
  simp only [sliceExact, validRange, decide_eq_true_eq] at ok
  split at ok
  · cases ok
    rw [Array.size_extract]
    omega
  · contradiction

theorem slice_index (xs ys : Array α) (lo hi : Int) (ok : sliceExact xs lo hi = .ok ys)
    (i : Nat) (inside : i < ys.size) :
    0 ≤ lo + i ∧ lo + i < hi ∧ (lo + i).toNat < xs.size ∧
    ys[i]? = xs[(lo + i).toNat]? := by
  simp only [sliceExact, validRange, decide_eq_true_eq] at ok
  split at ok
  · cases ok
    rw [Array.size_extract] at inside
    refine ⟨by omega, by omega, by omega, ?_⟩
    rw [Array.getElem?_extract_of_lt inside, show (lo + i).toNat = lo.toNat + i by omega]
    exact (Array.getElem?_eq_getElem (by omega)).symm
  · contradiction

def zipRev (xs : List α) (ys : List β) (acc : List (α × β)) :
    Except Problem (List (α × β)) :=
  match xs, ys with
  | [], [] => .ok acc.reverse
  | x :: left, y :: right => zipRev left right ((x, y) :: acc)
  | _, _ => .error (.mismatch (wrap acc.length))

def zipExact (xs : List α) (ys : List β) : Except Problem (List (α × β)) :=
  zipRev xs ys []

theorem zipRev_spec (xs : List α) (ys : List β) (acc : List (α × β)) :
    zipRev xs ys acc =
      if xs.length = ys.length then .ok (acc.reverse ++ xs.zip ys)
      else .error (.mismatch (wrap ((acc.length + min xs.length ys.length : Nat) : Int))) := by
  induction xs generalizing ys acc with
  | nil => cases ys <;> simp [zipRev]
  | cons x left ih =>
    cases ys with
    | nil => simp [zipRev]
    | cons y right =>
      rw [zipRev, ih]
      simp [Nat.succ_min_succ, Nat.add_assoc, Nat.succ_add]

theorem zip_accepts (xs : List α) (ys : List β) :
    (∃ pairs, zipExact xs ys = .ok pairs) ↔ xs.length = ys.length := by
  rw [zipExact, zipRev_spec]
  split <;> simp_all

theorem zip_roundtrip (xs : List α) (ys : List β) (pairs : List (α × β))
    (ok : zipExact xs ys = .ok pairs) :
    pairs.unzip = (xs, ys) ∧ pairs.length = xs.length ∧ pairs.length = ys.length := by
  rw [zipExact, zipRev_spec] at ok
  split at ok
  · rename_i eq
    cases ok
    simp [List.unzip_zip eq, eq]
  · contradiction

theorem zip_first_missing (xs : List α) (ys : List β) (ne : xs.length ≠ ys.length)
    (fit : (min xs.length ys.length : Nat) ≤ maxInt) :
    zipExact xs ys = .error (.mismatch (min xs.length ys.length : Nat)) := by
  rw [zipExact, zipRev_spec, ite_eq_right ne]
  simp only [List.length_nil, Nat.zero_add]
  rw [wrap_exact _ (by omega) fit]

end DataProof
