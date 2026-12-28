import Emela.CheckedRules

/-! [api.int], [api.int64], [api.uint8], [api.uint], [api.uint64].
Integer guards used by the code generators, up to the Option representation.
Mathematical operations are used for widened operands. -/
namespace Emela.Checked
open CheckedRules

def result (op : Op) (x y : Int) : Int :=
  match op with
  | .add => x + y
  | .sub => x - y

abbrev Valid (w : Width) (v : Int) :=
  (Frontend.bounds w).1 ≤ v ∧ v ≤ (Frontend.bounds w).2

def precheck (op : Op) (x y : Int) : Bool :=
  let hi := (9223372036854775807 : Int)
  let lo := (-9223372036854775808 : Int)
  match op with
  | .add => decide (¬((y > 0 ∧ x > hi - y) ∨ (y < 0 ∧ x < lo - y)))
  | .sub => decide (¬((y < 0 ∧ x > hi + y) ∨ (y > 0 ∧ x < lo + y)))

def signTest (op : Op) (a b : BitVec 64) : Bool :=
  let r := match op with | .add => a + b | .sub => a - b
  let k := match op with | .add => b ^^^ r | .sub => a ^^^ b
  !(((a ^^^ r) &&& k).msb)

def test (g : Test) (op : Op) (x y : Int) : Bool :=
  let r := result op x y
  match g with
  | .window lo hi => decide (lo ≤ r ∧ r ≤ hi)
  | .signedRound n => r.bmod (2 ^ n) == r
  | .unsignedRound n => r % (2 ^ n) == r
  | .cap hi => decide (r ≤ hi)
  | .nonnegative => decide (0 ≤ r)
  | .precheck => precheck op x y
  | .ordered => decide (y ≤ x)
  | .biased => decide ((r + 2147483648) % 18446744073709551616 ≤ 4294967295)
  | .signs => signTest op (BitVec.ofInt 64 x) (BitVec.ofInt 64 y)
  | .carry n => decide (x ≤ r % (2 ^ n))

theorem sign_bit (op : Op) (a b : BitVec 64) :
    signTest op a b = true ↔ Valid .int64 (result op a.toInt b.toInt) := by
  have ha := BitVec.le_toInt a
  have hb := BitVec.le_toInt b
  have ha' := BitVec.toInt_lt (x := a)
  have hb' := BitVec.toInt_lt (x := b)
  simp [Valid, ← Frontend.exact_limits, Extracted.limits] at *
  cases op <;>
    simp only [signTest, BitVec.msb_and, BitVec.msb_xor] <;>
    simp only [BitVec.msb_eq_toInt,
      BitVec.toInt_add, BitVec.toInt_sub, result, Int.bmod_eq_emod] <;>
    (repeat' split) <;> simp <;> omega

theorem sign_guard (op : Op) (a b : Int) (ha : Valid .int64 a) (hb : Valid .int64 b) :
    signTest op (BitVec.ofInt 64 a) (BitVec.ofInt 64 b) = true ↔
      Valid .int64 (result op a b) := by
  simp [Valid, ← Frontend.exact_limits, Extracted.limits] at ha hb
  rw [sign_bit, BitVec.toInt_ofInt_eq_self (by decide) (by omega) (by omega),
      BitVec.toInt_ofInt_eq_self (by decide) (by omega) (by omega)]

theorem precheck_exact (op : Op) (x y : Int) (hx : Valid .int64 x) (hy : Valid .int64 y) :
    precheck op x y = true ↔ Valid .int64 (result op x y) := by
  cases op <;>
    simp [Valid, ← Frontend.exact_limits, Extracted.limits, precheck, result] at * <;> omega

/-- Short-circuit evaluation of the C guard only forms a representable bound. -/
theorem safe_thresholds (y : Int) (hy : Valid .int64 y) :
    (0 < y → Valid .int64 (9223372036854775807 - y) ∧ Valid .int64 (-9223372036854775808 + y)) ∧
    (y < 0 → Valid .int64 (-9223372036854775808 - y) ∧ Valid .int64 (9223372036854775807 + y)) := by
  simp [Valid, ← Frontend.exact_limits, Extracted.limits] at *
  omega

set_option maxHeartbeats 650000 in
theorem check_exact (t : Extracted.Backend) (w : Width) (op : Op) (x y : Int)
    (hx : Valid w x) (hy : Valid w y) :
    test (strategy t w op) op x y = true ↔ Valid w (result op x y) := by
  cases t <;> cases w <;> cases op <;> simp only [strategy, test]
  all_goals try exact sign_guard _ _ _ hx hy
  all_goals try exact precheck_exact _ _ _ hx hy
  all_goals try rw [decide_eq_true_eq]
  all_goals
    simp [Valid, ← Frontend.exact_limits, Extracted.limits, result, Int.bmod_eq_emod] at * <;>
      (repeat' split) <;> omega

/-- The intermediate result in widened 8/32 bit arithmetic is exact
within the integer range of an IEEE binary64 number and a signed i64. -/
theorem widened (w : Width) (small : Frontend.bits w ≤ 32)
    (op : Op) (x y : Int) (hx : Valid w x) (hy : Valid w y) :
    let r := result op x y
    (-9007199254740991 : Int) ≤ r ∧ r ≤ 9007199254740991 ∧ Valid .int64 r ∧
    (w = .uint8 → Valid .int r) := by
  cases w <;> cases op <;>
    simp [Valid, ← Frontend.exact_limits, Extracted.limits, Frontend.bits, result] at * <;> omega

def encode (w : Width) (v : Int) : Int :=
  if Frontend.signed w then v.bmod (2 ^ Frontend.bits w)
  else v % (2 ^ Frontend.bits w)

theorem payload (w : Width) (v : Int) (ok : Valid w v) : encode w v = v := by
  cases w <;> simp [Valid, ← Frontend.exact_limits, Extracted.limits, encode, Frontend.bits,
    Frontend.signed] at * <;> first
    | apply Int.bmod_eq_of_le_mul_two <;> omega
    | apply Int.emod_eq_of_lt <;> omega

def checked (t : Extracted.Backend) (w : Width) (op : Op) (x y : Int) : Option Int :=
  if test (strategy t w op) op x y then some (encode w (result op x y)) else none

def contract (w : Width) (op : Op) (x y : Int) : Option Int :=
  let v := result op x y
  if Valid w v then some v else none

theorem agrees (t : Extracted.Backend) (w : Width) (op : Op) (x y : Int)
    (hx : Valid w x) (hy : Valid w y) : checked t w op x y = contract w op x y := by
  simp only [checked, contract, check_exact t w op x y hx hy]
  by_cases ok : Valid w (result op x y)
  · rw [payload _ _ ok]
  · simp [ok]

theorem some_iff (t : Extracted.Backend) (w : Width) (op : Op) (x y v : Int)
    (hx : Valid w x) (hy : Valid w y) :
    checked t w op x y = some v ↔ v = result op x y ∧ Valid w v := by
  rw [agrees t w op x y hx hy]
  dsimp [contract]
  split <;> simp <;> grind

theorem none_iff (t : Extracted.Backend) (w : Width) (op : Op) (x y : Int)
    (hx : Valid w x) (hy : Valid w y) :
    checked t w op x y = none ↔
      result op x y < (Frontend.bounds w).1 ∨ (Frontend.bounds w).2 < result op x y := by
  rw [agrees t w op x y hx hy]
  simp [contract, Valid]
  omega

theorem recover (t : Extracted.Backend) (w : Width) (a b c : Int)
    (ha : Valid w a) (hb : Valid w b) (ok : checked t w .add a b = some c) :
    checked t w .sub c b = some a := by
  obtain ⟨eq, hc⟩ := (some_iff t w .add a b c ha hb).mp ok
  rw [some_iff t w .sub c b a hc hb]
  exact ⟨by simp [eq, result], ha⟩

end Emela.Checked
