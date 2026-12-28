import Std

/-! [target.number], [target.js.value]. An explicit assumption on a
nonnegative rational approximation n/d to the magnitude x/y. Exact integer
quotients stay exact. We use a weak relative error bound (2^-52). This
module does not assume or axiomatize a semantics for a browser or Node. -/
namespace Emela.Rounding

structure Close (x y n d : Nat) : Prop where
  divisor : 0 < y
  scale : 0 < d
  over : n * y ≤ x * d + x * d / 4503599627370496
  under : x * d ≤ n * y + x * d / 4503599627370496
  exactInt : x / y * y = x → n * y = x * d

theorem error_below_gap (x d : Nat) (hx : x < 2^32) (hd : 0 < d) :
    x * d / 4503599627370496 < d := by
  apply (Nat.div_lt_iff_lt_mul (by decide : 0 < 4503599627370496)).mpr
  rw [Nat.mul_comm d]
  exact Nat.mul_lt_mul_of_pos_right (by omega) hd

/-- The error is strictly smaller than a 1/y separation between adjacent
rational inputs. Both the lower and upper integer boundaries matter. -/
theorem truncation {x y n d : Nat} (hx : x < 2^32) (approx : Close x y n d) :
    n / d = x / y := by
  have gap := error_below_gap x d hx approx.scale
  have low := approx.under
  have high := approx.over
  have hy := approx.divisor
  apply Nat.div_eq_of_lt_le
  · apply Nat.le_of_not_gt
    intro lt
    have strict := Nat.mul_lt_mul_of_pos_right lt hy
    rw [Nat.mul_right_comm (x / y) d y] at strict
    have base := Nat.div_mul_le_self x y
    by_cases eq : x / y * y = x
    · rw [eq, approx.exactInt eq] at strict
      exact Nat.lt_irrefl _ strict
    · have room : x / y * y + 1 ≤ x := by omega
      have sep := Nat.mul_le_mul_right d room
      rw [Nat.add_mul, Nat.one_mul] at sep
      omega
  · apply Nat.lt_of_not_ge
    intro tooLarge
    have large := Nat.mul_le_mul_right y tooLarge
    rw [Nat.mul_right_comm (x / y + 1) d y] at large
    have next : x < (x / y + 1) * y := (Nat.div_lt_iff_lt_mul hy).mp (by omega)
    have sep := Nat.mul_le_mul_right d (show x + 1 ≤ (x / y + 1) * y by omega)
    rw [Nat.add_mul, Nat.one_mul] at sep
    omega

theorem signed_truncation {x y n d : Nat} (hx : x ≤ 2147483648)
    (approx : Close x y n d) (negative : Bool) :
    (if negative then -(↑(n / d) : Int) else ↑(n / d)) =
    (if negative then -(↑(x / y) : Int) else ↑(x / y)) := by
  rw [truncation (by omega) approx]

theorem exact_is_close (x y : Nat) (hy : 0 < y) : Close x y x y := by
  exact ⟨hy, hy, Nat.le_add_right _ _, Nat.le_add_right _ _, fun _ => rfl⟩

end Emela.Rounding
