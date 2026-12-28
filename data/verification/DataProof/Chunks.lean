import DataProof.Bounds

namespace DataProof

variable {α : Type}

-- Use k + 1 for a validated width. Each recursive call consumes at least one element.
def chunksRev (xs : List α) (k : Nat) (acc : List (List α)) : List (List α) :=
  match xs with
  | [] => acc.reverse
  | x :: rest =>
    chunksRev ((x :: rest).drop (k + 1)) k (((x :: rest).take (k + 1)) :: acc)
termination_by xs.length
decreasing_by simp; omega

def chunks (xs : List α) (size : Int) : Except Problem (List (List α)) :=
  if badSize size then .error (.invalidSize size)
  else .ok (chunksRev xs (size.toNat - 1) [])

def Portions (size : Nat) : List α → List (List α) → Prop
  | xs, [] => xs = []
  | xs, y :: ys => xs ≠ [] ∧ y = xs.take size ∧ Portions size (xs.drop size) ys

theorem chunksRev_spec (xs : List α) (k : Nat) (acc : List (List α)) :
    ∃ rows, chunksRev xs k acc = acc.reverse ++ rows ∧ Portions (k + 1) xs rows := by
  cases xs with
  | nil => exact ⟨[], by simp [chunksRev], rfl⟩
  | cons x rest =>
    obtain ⟨tail, run, spec⟩ := chunksRev_spec ((x :: rest).drop (k + 1)) k
      (((x :: rest).take (k + 1)) :: acc)
    refine ⟨(x :: rest).take (k + 1) :: tail, ?_, ?_⟩
    · rw [chunksRev]
      simpa using run
    · exact ⟨by simp, rfl, spec⟩
termination_by xs.length
decreasing_by simp; omega

theorem portions_flatten (k : Nat) (xs : List α) (rows : List (List α)) (h : Portions k xs rows) :
    rows.flatten = xs := by
  induction rows generalizing xs with
  | nil => exact (show xs = [] from h).symm
  | cons y ys ih =>
    obtain ⟨_, rfl, tail⟩ := h
    rw [List.flatten_cons, ih _ tail, List.take_append_drop]

theorem portions_at (k : Nat) (xs : List α) (rows : List (List α)) (h : Portions k xs rows)
    (i : Nat) :
    rows[i]? = if i * k < xs.length then some ((xs.drop (i * k)).take k) else none := by
  induction rows generalizing xs i with
  | nil =>
    have e : xs = [] := h
    simp [e]
  | cons y ys ih =>
    obtain ⟨ne, rfl, tail⟩ := h
    cases i with
    | zero => simp [List.length_pos_iff.mpr ne]
    | succ i =>
      have test : i * k < (xs.drop k).length ↔ i.succ * k < xs.length := by
        rw [List.length_drop, Nat.succ_mul]
        omega
      rw [List.getElem?_cons_succ, ih _ tail i]
      simp only [test, List.drop_drop]
      rw [Nat.succ_mul, Nat.add_comm k]

theorem chunks_correct (xs : List α) (size : Int) (pos : 0 < size) :
    ∃ rows, chunks xs size = .ok rows ∧ Portions size.toNat xs rows := by
  obtain ⟨rows, run, spec⟩ := chunksRev_spec xs (size.toNat - 1) []
  rw [show size.toNat - 1 + 1 = size.toNat by omega] at spec
  exact ⟨rows, by simp [chunks, badSize, Int.not_le.mpr pos, run], spec⟩

theorem chunks_join (xs : List α) (size : Int) (pos : 0 < size) :
    ∃ rows, chunks xs size = .ok rows ∧ rows.flatten = xs := by
  obtain ⟨rows, run, spec⟩ := chunks_correct xs size pos
  exact ⟨rows, run, portions_flatten _ _ _ spec⟩

theorem chunks_at (xs : List α) (size : Int) (pos : 0 < size) (i : Nat) :
    ∃ rows, chunks xs size = .ok rows ∧
      rows[i]? = if i * size.toNat < xs.length then
        some ((xs.drop (i * size.toNat)).take size.toNat) else none := by
  obtain ⟨rows, run, spec⟩ := chunks_correct xs size pos
  exact ⟨rows, run, portions_at _ _ _ spec i⟩

theorem chunks_width (xs : List α) (size : Int) (pos : 0 < size) (i : Nat)
    (rows : List (List α)) (run : chunks xs size = .ok rows)
    (row : List α) (atRow : rows[i]? = some row) :
    0 < row.length ∧ row.length ≤ size.toNat ∧
      (row.length < size.toNat → rows[i + 1]? = none) := by
  obtain ⟨out, ok, spec⟩ := chunks_correct xs size pos
  rw [run] at ok
  cases ok
  rw [portions_at _ _ _ spec i] at atRow
  split at atRow
  · cases atRow
    rw [List.length_take, List.length_drop, portions_at _ _ _ spec (i + 1), Nat.succ_mul]
    have small : 0 < size.toNat := by omega
    rename_i inside
    refine ⟨Nat.lt_min.mpr ⟨small, Nat.sub_pos_of_lt inside⟩, Nat.min_le_left _ _, ?_⟩
    intro short
    rw [ite_eq_right]
    have h : xs.length - i * size.toNat < size.toNat := by omega
    omega
  · contradiction

theorem chunks_bad_size (xs : List α) (size : Int) (h : size ≤ 0) :
    chunks xs size = .error (.invalidSize size) := by
  simp [chunks, badSize, h]

end DataProof
