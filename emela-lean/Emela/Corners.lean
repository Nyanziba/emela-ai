import Emela.Arithmetic

/-! [fn.operator], [target.number]. Enclosing every integer result in a
rectangle by its four corners. For division the divisor cannot cross zero.
Remainders use the sign of the dividend and a magnitude bound instead. -/

namespace Emela.Corners

def Between (a x b : Int) : Prop := a ≤ x ∧ x ≤ b ∨ b ≤ x ∧ x ≤ a

def box (f : Int → Int → Int) (a b c d : Int) : Int × Int :=
  (min (min (f a c) (f a d)) (min (f b c) (f b d)),
   max (max (f a c) (f a d)) (max (f b c) (f b d)))

def Inside (p : Int × Int) (x : Int) : Prop := p.1 ≤ x ∧ x ≤ p.2

theorem rectangle (f : Int → Int → Int) (a b c d x y : Int)
    (left : Between (f a c) (f a y) (f a d))
    (right : Between (f b c) (f b y) (f b d))
    (inside : Between (f a y) (f x y) (f b y)) :
    Inside (box f a b c d) (f x y) := by
  unfold Between at *
  simp only [Inside, box]
  omega

theorem mul_between (a b x y : Int) (ha : a ≤ x) (hb : x ≤ b) :
    Between (a * y) (x * y) (b * y) := by
  by_cases h : 0 ≤ y
  · exact .inl ⟨Int.mul_le_mul_of_nonneg_right ha h, Int.mul_le_mul_of_nonneg_right hb h⟩
  · exact .inr ⟨Int.mul_le_mul_of_nonpos_right hb (by omega),
      Int.mul_le_mul_of_nonpos_right ha (by omega)⟩

theorem products (a b c d x y : Int) (ha : a ≤ x) (hb : x ≤ b) (hc : c ≤ y) (hd : y ≤ d) :
    Inside (box (· * ·) a b c d) (x * y) := by
  apply rectangle (· * ·) a b c d x y
  · simpa only [Int.mul_comm _ a] using mul_between c d y a hc hd
  · simpa only [Int.mul_comm _ b] using mul_between c d y b hc hd
  · exact mul_between a b x y ha hb

theorem div_smaller (x a b : Int) (hx : 0 ≤ x) (ha : 0 < a) (hb : a ≤ b) :
    x.tdiv b ≤ x.tdiv a := by
  have pb : 0 < b := by omega
  have nonneg := Int.tdiv_nonneg hx (Int.le_of_lt pb)
  rw [Int.tdiv_eq_ediv_of_nonneg hx] at nonneg
  rw [Int.tdiv_eq_ediv_of_nonneg hx, Int.tdiv_eq_ediv_of_nonneg hx]
  exact (Int.le_ediv_iff_mul_le ha).mpr (Int.le_trans
    (Int.mul_le_mul_of_nonneg_left hb nonneg)
    ((Int.le_ediv_iff_mul_le pb).mp (Int.le_refl _)))

theorem denom_pos (x c d y : Int) (hc : c ≤ y) (hd : y ≤ d) (pos : 0 < c) :
    Between (x.tdiv c) (x.tdiv y) (x.tdiv d) := by
  by_cases h : 0 ≤ x
  · exact .inr ⟨div_smaller x y d h (by omega) hd, div_smaller x c y h pos hc⟩
  · have h₁ := div_smaller (-x) y d (by omega) (by omega) hd
    have h₂ := div_smaller (-x) c y (by omega) pos hc
    simp only [Int.neg_tdiv] at h₁ h₂
    exact .inl (by omega)

theorem denom_between (x c d y : Int) (hc : c ≤ y) (hd : y ≤ d) (nz : d < 0 ∨ 0 < c) :
    Between (x.tdiv c) (x.tdiv y) (x.tdiv d) := by
  rcases nz with neg | pos
  · have h := denom_pos x (-d) (-c) (-y) (by omega) (by omega) (by omega)
    simp only [Between, Int.tdiv_neg] at h
    unfold Between
    omega
  · exact denom_pos x c d y hc hd pos

theorem quotients (a b c d x y : Int) (ha : a ≤ x) (hb : x ≤ b)
    (hc : c ≤ y) (hd : y ≤ d) (nz : d < 0 ∨ 0 < c) :
    Inside (box Int.tdiv a b c d) (x.tdiv y) := by
  refine rectangle Int.tdiv a b c d x y (denom_between a c d y hc hd nz)
    (denom_between b c d y hc hd nz) ?_
  by_cases hy : 0 < y
  · exact .inl ⟨Int.tdiv_le_tdiv hy ha, Int.tdiv_le_tdiv hy hb⟩
  · have pos : 0 < -y := by omega
    have h₁ := Int.tdiv_le_tdiv pos ha
    have h₂ := Int.tdiv_le_tdiv pos hb
    simp only [Int.tdiv_neg] at h₁ h₂
    exact .inr (by omega)

def remBounds (a b c d : Int) : Int × Int :=
  let m : Int := (max c.natAbs d.natAbs : Nat) - (1 : Int)
  if a ≥ 0 then (0, m) else if b ≤ 0 then (-m, 0) else (-m, m)

theorem remainders (a b c d x y : Int) (ha : a ≤ x) (hb : x ≤ b)
    (hc : c ≤ y) (hd : y ≤ d) (nz : d < 0 ∨ 0 < c) :
    Inside (remBounds a b c d) (x.tmod y) := by
  have hy : 0 < y.natAbs := by omega
  have h : (x.tmod y).natAbs < y.natAbs := by
    rw [Int.natAbs_tmod]
    exact Nat.mod_lt _ hy
  have pos := @Int.tmod_nonneg x y
  have neg := @Int.tmod_nonneg (-x) y
  rw [Int.neg_tmod] at neg
  unfold remBounds
  dsimp only
  split
  · simp only [Inside]; omega
  · split <;> simp only [Inside] <;> omega

theorem extremes_fit_i128 (x y : Int)
    (hx : -(2^63) ≤ x ∧ x < 2^63) (hy : -(2^63) ≤ y ∧ y < 2^63) :
    -(2^127) ≤ x + y ∧ x + y < 2^127 ∧ -(2^127) ≤ x - y ∧ x - y < 2^127 ∧
    -(2^127) ≤ x * y ∧ x * y < 2^127 := by
  have h := products (-(2^63)) (2^63) (-(2^63)) (2^63) x y hx.1 (by omega) hy.1 (by omega)
  change -85070591730234615865843651857942052864 ≤ x * y ∧
    x * y ≤ 85070591730234615865843651857942052864 at h
  omega

end Emela.Corners
