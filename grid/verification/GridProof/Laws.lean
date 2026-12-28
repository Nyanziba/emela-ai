import GridProof.Model

namespace GridProof

theorem product_machine (h w : Int) (h0 : 0 ≤ h) (w0 : 0 ≤ w)
    (h1 : h ≤ limit) (w1 : w ≤ limit) :
    (h * w).bmod (2 ^ 64) = h * w := by
  have lo := Int.mul_nonneg h0 w0
  have hi := Int.mul_le_mul h1 w1 w0 (by decide)
  unfold limit at hi
  apply Int.bmod_eq_of_le_mul_two <;> omega

theorem narrow_safe (h w : Int) (v : Valid h w) :
    (h * w).bmod (2 ^ 32) = h * w := by
  have lo := Int.mul_nonneg v.1 v.2.1
  have hi := v.2.2
  unfold limit at hi
  apply Int.bmod_eq_of_le_mul_two <;> omega

theorem size_checked (h w : Int) :
    size h w = if Valid h w then .ok (h * w) else .error (.shape h w) := by
  unfold size Valid
  split <;> split <;> first | rfl | omega | split <;> first | rfl | omega

theorem size_accepts (h w : Int) :
    (∃ n, size h w = .ok n) ↔ Valid h w := by
  rw [size_checked]
  split <;> simp_all <;> exact ‹_›

theorem size_overflow_example :
    size 46341 46341 = .error (.shape 46341 46341) ∧
    size 2147483647 2147483647 = .error (.shape 2147483647 2147483647) := by exact ⟨rfl, rfl⟩

theorem row_bounds (h w r : Int) (v : Valid h w) (hr : 0 ≤ r ∧ r < h) :
    0 ≤ r * w ∧ r * w ≤ r * w + w ∧ r * w + w ≤ h * w ∧ h * w ≤ limit := by
  have step := Int.mul_le_mul_of_nonneg_right (show r + 1 ≤ h by omega) v.2.1
  rw [Int.add_mul, Int.one_mul] at step
  exact ⟨Int.mul_nonneg hr.1 v.2.1, Int.le_add_of_nonneg_right v.2.1, step, v.2.2⟩

theorem offset_bounds (h w r c : Int) (v : Valid h w) (p : Inside h w r c) :
    Linear h w (r * w + c) ∧ (r * w).bmod (2 ^ 32) = r * w ∧
    (r * w + c).bmod (2 ^ 32) = r * w + c := by
  have b := row_bounds h w r v ⟨p.1, p.2.1⟩
  unfold Inside at p
  unfold limit at b
  exact ⟨⟨by omega, by omega⟩, Int.bmod_eq_of_le_mul_two (by omega) (by omega),
    Int.bmod_eq_of_le_mul_two (by omega) (by omega)⟩

theorem checked_cell (h w r c : Int) :
    checkedOffset h w r c =
      if Inside h w r c then .ok (r * w + c) else .error (.cell r c) := by
  unfold checkedOffset Inside
  split <;> split <;> first | rfl | omega

theorem offset_checked (h w r c : Int) (v : Valid h w) :
    offset h w r c =
      if Inside h w r c then .ok (r * w + c) else .error (.cell r c) := by
  simp [offset, size_checked, ite_eq_left v, checked_cell]

theorem offset_accepts (h w r c : Int) :
    (∃ i, offset h w r c = .ok i) ↔ Valid h w ∧ Inside h w r c := by
  by_cases v : Valid h w
  · rw [offset_checked h w r c v]
    split <;> simp_all <;> exact ⟨v, ‹_›⟩
  · simp [offset, size_checked, v]

theorem position_checked (h w i : Int) (v : Valid h w) :
    position h w i = if Linear h w i then .ok (i / w, i % w) else .error (.index i) := by
  simp only [position, size_checked, ite_eq_left v, Linear]
  split <;> split <;> first | rfl | omega

theorem positive_width (h w i : Int) (v : Valid h w) (p : Linear h w i) :
    0 < w := by
  apply Int.lt_of_not_ge
  intro neg
  have zero : w = 0 := Int.le_antisymm neg v.2.1
  simp [Linear, zero] at p
  omega

theorem position_bounds (h w i : Int) (v : Valid h w) (p : Linear h w i) :
    Inside h w (i / w) (i % w) := by
  have pos := positive_width h w i v p
  exact ⟨Int.ediv_nonneg p.1 v.2.1, (Int.ediv_lt_iff_lt_mul pos).mpr p.2,
    Int.emod_nonneg _ (by omega), Int.emod_lt_of_pos _ pos⟩

theorem position_offset (h w r c : Int) (v : Valid h w) (p : Inside h w r c) :
    offset h w r c = .ok (r * w + c) ∧ position h w (r * w + c) = .ok (r, c) := by
  have b := (offset_bounds h w r c v p).1
  have qr : (r * w + c) / w = r ∧ (r * w + c) % w = c := by
    apply (Int.ediv_emod_unique (positive_width _ _ _ v b)).mpr
    exact ⟨by rw [Int.mul_comm w r, Int.add_comm], p.2.2⟩
  rw [offset_checked _ _ _ _ v, ite_eq_left p, position_checked _ _ _ v, ite_eq_left b, qr.1, qr.2]
  exact ⟨rfl, rfl⟩

theorem offset_position (h w i : Int) (v : Valid h w) (p : Linear h w i) :
    position h w i = .ok (i / w, i % w) ∧ offset h w (i / w) (i % w) = .ok i := by
  have b := position_bounds h w i v p
  have rev : i % w + w * (i / w) = i :=
    ((Int.ediv_emod_unique (positive_width _ _ _ v p)).mp ⟨rfl, rfl⟩).1
  rw [position_checked _ _ _ v, ite_eq_left p, offset_checked _ _ _ _ v, ite_eq_left b,
      Int.mul_comm (i / w), Int.add_comm (w * _), rev]
  exact ⟨rfl, rfl⟩

theorem transpose_involution (h w i : Int) (v : Valid h w) (p : Linear h w i) :
    ∃ j, transposeIndex h w i = .ok j ∧ Linear w h j ∧ transposeIndex w h j = .ok i := by
  have b := position_bounds h w i v p
  have vt : Valid w h := ⟨v.2.1, v.1, by rw [Int.mul_comm]; exact v.2.2⟩
  have bt : Inside w h (i % w) (i / w) := ⟨b.2.2.1, b.2.2.2, b.1, b.2.1⟩
  have eq := offset_position _ _ _ v p
  refine ⟨i % w * h + i / w, ?_, (offset_bounds _ _ _ _ vt bt).1, ?_⟩
  · simp only [transposeIndex, eq.1]
  · rw [transposeIndex, (position_offset _ _ _ _ vt bt).2]
    rw [← eq.2, offset_checked _ _ _ _ v, ite_eq_left b]

theorem row_checked (h w r : Int) (v : Valid h w) :
    rowRange h w r = if 0 ≤ r ∧ r < h then .ok (r * w, r * w + w) else .error (.row r) := by
  simp only [rowRange, size_checked, ite_eq_left v]
  split <;> split <;> first | rfl | omega

theorem get_exact {α : Type} (xs : Array α) (h w r c : Int) (v : Valid h w)
    (len : (xs.size : Int) = h * w) (p : Inside h w r c) :
    ∃ i, offset h w r c = .ok i ∧ ∃ valid : i.toNat < xs.size, get xs h w r c = .ok xs[i.toNat]
    := by
  have b := (offset_bounds h w r c v p).1
  have inside : (r * w + c).toNat < xs.size := by unfold Linear at b; omega
  refine ⟨r * w + c, (position_offset _ _ _ _ v p).1, inside, ?_⟩
  simp only [get, size_checked, ite_eq_left v, len, ne_eq, not_true_eq_false, ite_false, checked_cell,
    ite_eq_left p, Array.getElem?_eq_getElem inside]

theorem get_wrong_length {α : Type} (xs : Array α) (h w r c : Int)
    (v : Valid h w) (ne : (xs.size : Int) ≠ h * w) :
    get xs h w r c = .error (.storage (h * w) xs.size) := by
  simp [get, size_checked, ite_eq_left v, ne]

end GridProof
