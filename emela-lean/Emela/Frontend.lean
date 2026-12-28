import Emela.Extracted

/-! [kw.reserved], [kw.contextual], [kw.future], [fn.operator], [lex.literal].
The lexer result studied here is reservedness, before token use in a syntax node.
The integer range check starts with a decoded value (or decoding failure). -/

namespace Emela.Frontend
open Extracted

def reserved (enable : Bool) (word : String) : Prop :=
  word ∈ rustReserved ∨ word ∈ rustFuture ∨ (enable = true ∧ word ∈ rustEnsure)

def specified (enable : Bool) (word : String) : Prop :=
  word ∈ specReserved ∨ (word ∈ specFuture ∧ word ∉ specWarning) ∨
    (enable = true ∧ word ∈ specEnsure)

theorem keyword_tables :
    rustReserved = specReserved ∧ rustReserved.length = 29 ∧
    rustEnsure = specEnsure ∧ rustWarning = specWarning ∧
    rustFuture = specFuture.filter (fun w => !specWarning.contains w) := by
  decide

theorem all_words (enable : Bool) (word : String) :
    reserved enable word ↔ specified enable word := by
  obtain ⟨rfl₁, _, rfl₂, _, eq⟩ := keyword_tables
  have mem : specWarning.contains word = false ↔ word ∉ specWarning := by
    rw [← Bool.not_eq_true, List.contains_iff_mem]
  simp only [reserved, specified, rfl₁, rfl₂, eq, List.mem_filter, Bool.not_eq_true', mem]

theorem contextual_never_reserved (w : String) (h : w ∈ specContext) (enable : Bool) :
    ¬reserved enable w := by
  have disjoint : ∀ w ∈ specContext, w ∉ rustReserved ∧ w ∉ rustFuture ∧ w ∉ rustEnsure := by
    decide
  obtain ⟨a, b, c⟩ := disjoint w h
  simp [reserved, a, b, c]

theorem binding_power (op : Op) : power op + rank op = 9 := by
  cases op <;> decide

/-- After consuming an operator, the recursive call takes exactly tighter operators. -/
theorem rhs_tighter (left right : Op) :
    power left + rhsIncrement ≤ power right ↔ rank right < rank left := by
  have := binding_power left
  have := binding_power right
  unfold rhsIncrement
  omega

theorem same_rank_returns (left right : Op) (h : rank left = rank right) :
    power right < power left + rhsIncrement := by
  exact Nat.lt_of_not_ge (fun e => (Nat.ne_of_lt ((rhs_tighter left right).mp e)) h.symm)

theorem comparison_guard (op : Op) :
    power op = comparisonPower ↔ nonassoc op = true := by
  cases op <;> decide

theorem chained_comparison (a b : Op) :
    (power a = comparisonPower ∧ power b = comparisonPower) ↔
    (nonassoc a = true ∧ nonassoc b = true) := by
  rw [comparison_guard, comparison_guard]

def bits : Width → Nat
  | .uint8 => 8
  | .int | .uint => 32
  | .int64 | .uint64 => 64

def signed : Width → Bool
  | .int | .int64 => true
  | _ => false

def bounds (ty : Width) : Int × Int :=
  if signed ty then (-(2 ^ (bits ty - 1)), 2 ^ (bits ty - 1) - 1)
  else (0, 2 ^ bits ty - 1)

def fits (ty : Width) : Option Int → Bool
  | none => false
  | some n => decide ((limits ty).1 ≤ n ∧ n ≤ (limits ty).2)

theorem exact_limits (ty : Width) : limits ty = bounds ty := by
  cases ty <;> decide

theorem literal_fits (ty : Width) (v : Option Int) :
    fits ty v = true ↔ ∃ n, v = some n ∧ (bounds ty).1 ≤ n ∧ n ≤ (bounds ty).2 := by
  cases v <;> simp [fits, exact_limits]

theorem no_reinterpretation (ty : Width) (n : Int) (hi : (bounds ty).2 < n) :
    fits ty (some n) = false := by
  simp [fits, exact_limits, Int.not_le.mpr hi]

/-- The positive operand of unary minus is checked first. -/
theorem int_min_literal :
    fits .int (some 2147483648) = false ∧ fits .int (some (-2147483648)) = true ∧
    fits .int64 (some 9223372036854775808) = false ∧
    fits .int64 (some (-9223372036854775808)) = true := by decide

end Emela.Frontend
