import Emela.DigitRules

/-! [lex.literal], [grammar.lex], [grammar.pattern].
The input is one complete token candidate without a sign. A sign can be
supplied by the pattern grammar. An expression's unary minus is a later
operation. The checked fold models from_str_radix on nonempty ASCII digits. -/
namespace Emela.Numerals
open DigitRules Extracted

def basis : Base → Nat
  | .dec => 10
  | .hex => 16
  | .bin => 2

def marker : Base → List Char
  | .dec => []
  | .hex => ['0', 'x']
  | .bin => ['0', 'b']

/-- A value outside all three alphabets represents a non-digit. -/
def digit (c : Char) : Nat :=
  if 48 ≤ c.toNat ∧ c.toNat ≤ 57 then c.toNat - 48 else
  if 65 ≤ c.toNat ∧ c.toNat ≤ 70 then c.toNat - 55 else
  if 97 ≤ c.toNat ∧ c.toNat ≤ 102 then c.toNat - 87 else 16

def Digit (b : Base) (c : Char) := digit c < basis b

def Good (b : Base) : List Char → Prop
  | [] => False
  | c :: ds => Digit b c ∧ ∀ d ∈ ds, Digit b d ∨ d = '_'

def Grammar (s : List Char) := ∃ b ds, s = marker b ++ ds ∧ Good b ds

theorem alphabet (b : Base) (c : Char) : digitClass c b = true ↔ Digit b c := by
  cases b <;> simp [digitClass, Digit, basis, digit] <;> (repeat' split) <;> omega

theorem radix_exact (b : Base) : radix b = basis b := by cases b <;> rfl

theorem token_iff (b : Base) (ds : List Char) : token b ds = true ↔ Good b ds := by
  cases ds <;> simp [token, Good, List.all_eq_true, alphabet]

theorem split_valid (b : Base) (ds : List Char) (h : Good b ds) :
    splitBase (marker b ++ ds) = (b, ds) := by
  cases b with
  | hex | bin => rfl
  | dec =>
    change splitBase ds = _
    unfold splitBase
    split
    · have no : ¬ Digit .dec 'x' := by unfold Digit; decide
      exact (no ((h.2 'x' (by simp)).resolve_right (by decide))).elim
    · have no : ¬ Digit .dec 'b' := by unfold Digit; decide
      exact (no ((h.2 'b' (by simp)).resolve_right (by decide))).elim
    · rfl

theorem restore (s : List Char) : marker (splitBase s).1 ++ (splitBase s).2 = s := by
  unfold splitBase
  split <;> rfl

theorem grammar_iff (s : List Char) :
    token (splitBase s).1 (splitBase s).2 = true ↔ Grammar s := by
  constructor
  · intro h
    exact ⟨_, _, (restore s).symm, (token_iff _ _).mp h⟩
  · rintro ⟨b, ds, rfl, h⟩
    rw [split_valid b ds h]
    exact (token_iff _ _).mpr h

def digits (b : Base) (ds : List Char) : List Nat :=
  ds.filterMap fun c => if digit c < basis b then some (digit c) else none

theorem strip_exact (b : Base) (ds : List Char) (h : Good b ds) :
    (strip ds).map digit = digits b ds ∧ digits b ds ≠ [] ∧
      ∀ d ∈ digits b ds, d < radix b := by
  have skip : ¬ Digit b '_' := by unfold Digit; cases b <;> decide
  have allDigits : ∀ c ∈ ds, Digit b c ∨ c = '_' := by
    cases ds with
    | nil => contradiction
    | cons c cs =>
      intro d hd
      rcases List.mem_cons.mp hd with rfl | h'
      · exact .inl h.1
      · exact h.2 _ h'
  have eq : (strip ds).map digit = digits b ds := by
    clear h
    induction ds with
    | nil => rfl
    | cons c cs ih =>
      have tail := ih (fun d hd => allDigits d (List.mem_cons_of_mem c hd))
      rcases allDigits c (by simp) with good | rfl
      · have ne : c ≠ '_' := by intro hc; subst c; contradiction
        unfold Digit at good
        simp [strip, digits, good, ne] at tail ⊢
        exact tail
      · unfold Digit at skip
        simp [strip, digits, skip] at tail ⊢
        exact tail
  refine ⟨eq, ?_, ?_⟩
  · cases ds with
    | nil => contradiction
    | cons c cs =>
      have valid : digit c < basis b := h.1
      simp [digits, valid]
  · intro d hd
    obtain ⟨c, _, val⟩ := List.mem_filterMap.mp hd
    split at val
    · cases val
      rwa [radix_exact]
    · contradiction

/-- Independent positional semantics, with the most significant digit first. -/
def positional (r : Nat) : List Nat → Nat
  | [] => 0
  | d :: ds => d * r ^ ds.length + positional r ds

def evaluate (b : Base) (ds : List Char) : Nat := positional (basis b) (digits b ds)

/-- Multiply and add from the left. Fail at the first overflowing digit. -/
def checked (r : Nat) (acc : Nat) : List Nat → Option Nat
  | [] => if acc < limit then some acc else none
  | d :: ds =>
    let n := acc * r + d
    if n < limit then checked r n ds else none

theorem checked_exact (r : Nat) (pos : 0 < r) (acc : Nat) (ds : List Nat) :
    checked r acc ds =
      let v := acc * r ^ ds.length + positional r ds
      if v < limit then some v else none := by
  induction ds generalizing acc with
  | nil => simp [checked, positional]
  | cons d ds ih =>
    have eq : acc * r ^ (ds.length + 1) + (d * r ^ ds.length + positional r ds) =
        (acc * r + d) * r ^ ds.length + positional r ds := by
      rw [Nat.pow_succ, Nat.mul_comm (r ^ ds.length) r, ← Nat.mul_assoc, Nat.add_mul,
        Nat.add_assoc]
    simp only [checked, List.length_cons, positional, eq]
    split
    · exact ih _
    · have h := Nat.le_mul_of_pos_right (acc * r + d) (Nat.pow_pos (n := ds.length) pos)
      rw [ite_eq_right (by omega)]

def read (negative : Bool) (s : List Char) : Option Int :=
  let (b, ds) := splitBase s
  if token b ds then
    (checked (radix b) 0 ((strip ds).map digit)).map (signed negative)
  else none

theorem conversion (neg : Bool) (b : Base) (ds : List Char) (h : Good b ds) :
    read neg (marker b ++ ds) =
      if evaluate b ds < limit then some (signed neg (evaluate b ds)) else none := by
  have pos : 0 < basis b := by cases b <;> decide
  simp only [read, split_valid b ds h, (token_iff _ _).mpr h, ite_true, (strip_exact b ds h).1,
    radix_exact, checked_exact _ pos, Nat.zero_mul, Nat.zero_add, evaluate]
  by_cases ok : positional (basis b) (digits b ds) < limit <;> simp [ok]

def Denotes (s : List Char) (neg : Bool) (v : Int) :=
  ∃ b ds, s = marker b ++ ds ∧ Good b ds ∧ v = signed neg (evaluate b ds)

theorem read_iff (s : List Char) (neg : Bool) (v : Int) :
    read neg s = some v ↔ Denotes s neg v ∧ -(limit : Int) < v ∧ v < limit := by
  constructor
  · intro ok
    have syntaxOk : Grammar s := by
      rw [← grammar_iff]
      unfold read at ok
      cases eq : splitBase s with
      | mk b ds =>
        rw [eq] at ok
        cases ht : token b ds <;> simp [ht] at ok ⊢
    obtain ⟨b, ds, rfl, h⟩ := syntaxOk
    rw [conversion neg b ds h] at ok
    split at ok
    · cases ok
      exact ⟨⟨b, ds, rfl, h, rfl⟩, by unfold signed; split <;> omega⟩
    · contradiction
  · rintro ⟨⟨b, ds, rfl, h, rfl⟩, lo, hi⟩
    rw [conversion neg b ds h, ite_eq_left]
    unfold signed at lo hi
    cases neg <;> simp at lo hi <;> omega

theorem accepts (ty : Width) (s : List Char) (neg : Bool) :
    Frontend.fits ty (read neg s) = true ↔
      ∃ v, Denotes s neg v ∧ (Frontend.bounds ty).1 ≤ v ∧ v ≤ (Frontend.bounds ty).2 := by
  rw [Frontend.literal_fits]
  constructor
  · rintro ⟨v, eq, range⟩
    exact ⟨v, ((read_iff s neg v).mp eq).1, range⟩
  · rintro ⟨v, h, lo, hi⟩
    refine ⟨v, (read_iff s neg v).mpr ⟨h, ?_⟩, lo, hi⟩
    rw [← Frontend.exact_limits] at lo hi
    cases ty <;> simp [limits, limit] at lo hi ⊢ <;> omega

theorem minus_position :
    Frontend.fits .int (read false "2_147_483_648".toList) = false ∧
    Frontend.fits .int (read true "0x8000_0000".toList) = true ∧
    Frontend.fits .int64 (read false "9_223_372_036_854_775_808".toList) = false ∧
    Frontend.fits .int64 (read true "0x8000_0000_0000_0000".toList) = true := by decide

end Emela.Numerals
