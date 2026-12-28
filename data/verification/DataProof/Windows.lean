import DataProof.Bounds

namespace DataProof

variable {α : Type}

def windowsRev (xs ends : List α) (size : Nat) (acc : List (List α)) : List (List α) :=
  match xs, ends with
  | x :: rest, _ :: later =>
    windowsRev rest later size (((x :: rest).take size) :: acc)
  | _, _ => acc.reverse

def windows (xs : List α) (size : Int) : Except Problem (List (List α)) :=
  if badSize size then .error (.invalidSize size)
  else .ok (windowsRev xs (xs.drop (lead size).toNat) size.toNat [])

theorem windowsRev_spec (xs ends : List α) (size : Nat) (acc : List (List α))
    (h : ends.length ≤ xs.length) :
    windowsRev xs ends size acc =
      acc.reverse ++ ((List.range ends.length).map fun i => (xs.drop i).take size) := by
  induction xs generalizing ends acc with
  | nil => cases ends <;> simp_all [windowsRev]
  | cons x rest ih =>
    cases ends with
    | nil => simp [windowsRev]
    | cons y later =>
      rw [windowsRev, ih later _ (by simpa using h)]
      simp [List.range_succ_eq_map, Function.comp_def]

theorem windows_correct (xs : List α) (size : Int) (pos : 0 < size) (cap : size ≤ maxInt) :
    windows xs size = .ok ((List.range (xs.length + 1 - size.toNat)).map
      fun i => (xs.drop i).take size.toNat) := by
  simp only [windows, badSize, decide_eq_true_eq, ite_eq_right (Int.not_le.mpr pos),
    lead_exact size pos cap]
  rw [windowsRev_spec _ _ _ _ (by simp), List.length_drop]
  rw [show xs.length - (size - 1).toNat = xs.length + 1 - size.toNat by omega]
  simp

theorem windows_count (xs : List α) (size : Int) (pos : 0 < size) (cap : size ≤ maxInt)
    (rows : List (List α)) (ok : windows xs size = .ok rows) :
    rows.length = xs.length + 1 - size.toNat := by
  rw [windows_correct xs size pos cap] at ok
  cases ok
  simp

theorem windows_at (xs : List α) (size : Int) (pos : 0 < size) (cap : size ≤ maxInt)
    (rows : List (List α)) (ok : windows xs size = .ok rows) (i : Nat)
    (inside : i < rows.length) :
    rows[i] = (xs.drop i).take size.toNat ∧ rows[i].length = size.toNat := by
  rw [windows_correct xs size pos cap] at ok
  cases ok
  simp at inside
  simp
  omega

theorem windows_bad_size (xs : List α) (size : Int) (h : size ≤ 0) :
    windows xs size = .error (.invalidSize size) := by
  simp [windows, badSize, h]

end DataProof
