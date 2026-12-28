import GridProof.Laws
import GridProof.Machine

namespace GridProof

theorem machine_size_agrees (h w : Int) (hh : h ≤ limit) (ww : w ≤ limit) :
    machineSize h w = size h w := by
  unfold machineSize size wide narrow
  by_cases bad : h < 0 ∨ w < 0
  · rw [ite_eq_left bad, ite_eq_left bad]
  · rw [ite_eq_right bad, ite_eq_right bad]
    have h0 : 0 ≤ h := by omega
    have w0 : 0 ≤ w := by omega
    rw [product_machine h w h0 w0 hh ww]
    dsimp only
    unfold limit
    split
    · rfl
    · rw [narrow_safe h w ⟨h0, w0, by unfold limit; omega⟩]

theorem machine_cell_agrees (h w r c : Int) (v : Valid h w) :
    machineCell h w r c = checkedOffset h w r c := by
  unfold machineCell checkedOffset narrow
  split
  · rfl
  · have p : Inside h w r c := by unfold Inside; omega
    have b := offset_bounds h w r c v p
    rw [b.2.1, b.2.2]

theorem machine_offset_agrees (h w r c : Int) (hh : h ≤ limit) (ww : w ≤ limit) :
    machineOffset h w r c = offset h w r c := by
  rw [machineOffset, offset, machine_size_agrees h w hh ww]
  cases eq : size h w with
  | error _ => rfl
  | ok n => exact machine_cell_agrees h w r c ((size_accepts h w).mp ⟨n, eq⟩)

theorem machine_position_agrees (h w i : Int) (hh : h ≤ limit) (ww : w ≤ limit) :
    machinePosition h w i = position h w i := by
  rw [machinePosition, position, machine_size_agrees h w hh ww]
  cases size h w with
  | error _ => rfl
  | ok n =>
    dsimp only
    split
    · rfl
    · have nonneg : 0 ≤ i := by omega
      rw [Int.tdiv_eq_ediv_of_nonneg nonneg, Int.tmod_eq_emod_of_nonneg nonneg]

theorem machine_transpose_agrees (h w i : Int) (hh : h ≤ limit) (ww : w ≤ limit) :
    machineTranspose h w i = transposeIndex h w i := by
  rw [machineTranspose, transposeIndex, machine_position_agrees h w i hh ww]
  by_cases v : Valid h w
  · rw [position_checked h w i v]
    by_cases lin : Linear h w i
    · rw [ite_eq_left lin]
      have b := position_bounds h w i v lin
      have vt : Valid w h := ⟨v.2.1, v.1, by rw [Int.mul_comm]; exact v.2.2⟩
      have bt : Inside w h (i % w) (i / w) := ⟨b.2.2.1, b.2.2.2, b.1, b.2.1⟩
      have safe := offset_bounds _ _ _ _ vt bt
      simp only [narrow, safe.2.1, safe.2.2]
    · rw [ite_eq_right lin]
  · simp [position, size_checked, v]

theorem machine_row_agrees (h w r : Int) (hh : h ≤ limit) (ww : w ≤ limit) :
    machineRow h w r = rowRange h w r := by
  rw [machineRow, rowRange, machine_size_agrees h w hh ww]
  cases eq : size h w with
  | error _ => rfl
  | ok n =>
    dsimp only
    split
    · rfl
    · have v := (size_accepts h w).mp ⟨n, eq⟩
      have safe := row_bounds h w r v (by omega)
      unfold limit at safe
      have start : narrow (r * w) = r * w :=
        Int.bmod_eq_of_le_mul_two (by omega) (by omega)
      have stop : narrow (r * w + w) = r * w + w :=
        Int.bmod_eq_of_le_mul_two (by omega) (by omega)
      simp only [start, stop]

theorem machine_get_agrees {α : Type} (xs : Array α) (h w r c : Int)
    (hh : h ≤ limit) (ww : w ≤ limit) (fit : (xs.size : Int) ≤ limit) :
    machineGet xs h w r c = get xs h w r c := by
  rw [machineGet, get, machine_size_agrees h w hh ww]
  cases eq : size h w with
  | error _ => rfl
  | ok n =>
    have v := (size_accepts h w).mp ⟨n, eq⟩
    unfold limit at fit
    have valid : narrow ↑xs.size = ↑xs.size := Int.bmod_eq_of_le_mul_two (by omega) (by omega)
    simp only [valid, machine_cell_agrees _ _ _ _ v]
    rfl

theorem get_accepts {α : Type} (xs : Array α) (h w r c : Int) :
    (∃ y, get xs h w r c = .ok y) ↔ Valid h w ∧ (xs.size : Int) = h * w ∧ Inside h w r c := by
  constructor
  · rintro ⟨y, ok⟩
    rw [get, size_checked] at ok
    by_cases v : Valid h w
    · rw [ite_eq_left v] at ok
      dsimp only at ok
      by_cases len : (xs.size : Int) = h * w
      · by_cases p : Inside h w r c
        · exact ⟨v, len, p⟩
        · simp [len, checked_cell, p] at ok
      · simp [len] at ok
    · simp [v] at ok
  · rintro ⟨v, len, p⟩
    obtain ⟨i, _, hi, ok⟩ := get_exact xs h w r c v len p
    exact ⟨_, ok⟩

end GridProof
