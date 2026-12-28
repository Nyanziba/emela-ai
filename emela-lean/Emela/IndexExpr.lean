import Emela.Bounds
import Emela.Numerals

/-! A complete fragment from integer token text to the observation made
by a match on Array.get. The separators between atoms are already lexed,
and each nonliteral leaf denotes a supplied read. -/
namespace Emela.IndexExpr
open Numerals Pipeline Pratt Folding

inductive Raw where
  | text (ds : List Char)
  | load (key : Nat)

variable {wide : Bool}

def word (wide : Bool) (s : List Char) : Option (Backend.Word wide) :=
  let v := Numerals.read false s
  if Frontend.fits (Ranges.kind wide) v then v.map (BitVec.ofInt _) else none

theorem word_iff (s : List Char) (w : Backend.Word wide) :
    word wide s = some w ↔ Denotes s false w.toInt := by
  have hi := BitVec.toInt_lt (x := w)
  have lo := BitVec.le_toInt w
  have small : 0 < Backend.width wide := by cases wide <;> decide
  have cap : (Frontend.bounds (Ranges.kind wide)) =
      (-2 ^ (Backend.width wide - 1), 2 ^ (Backend.width wide - 1) - 1) := by
    cases wide <;> decide
  constructor
  · intro h
    dsimp only [word] at h
    split at h
    · rename_i ok
      obtain ⟨i, eq, lower, upper⟩ := (Frontend.literal_fits _ _).mp ok
      rw [cap] at lower upper
      rw [eq, Option.map_some] at h
      cases h
      rw [BitVec.toInt_ofInt_eq_self small lower (by simp only at upper; omega)]
      exact ((read_iff _ _ _).mp eq).1
    · contradiction
  · intro den
    have ok := (accepts (Ranges.kind wide) s false).mpr
      ⟨w.toInt, den, by rw [cap]; exact lo, by rw [cap]; simp only; omega⟩
    have readEq : Numerals.read false s = some w.toInt := by
      apply (read_iff _ _ _).mpr
      refine ⟨den, ?_⟩
      cases wide <;> simp [DigitRules.limit, Backend.width] at lo hi ⊢ <;> omega
    dsimp only [word]
    rw [ite_eq_left ok, readEq, Option.map_some, BitVec.ofInt_toInt]

def dec (wide : Bool) : Raw → Option (Atom wide)
  | .text ds => (word wide ds).map Atom.literal
  | .load key => some (.read key)

def Represents : Raw → Atom wide → Prop
  | .text ds, .literal v => Denotes ds false v.toInt
  | .load key, .read id => key = id
  | _, _ => False

theorem dec_iff (a : Raw) (b : Atom wide) :
    dec wide a = some b ↔ Represents a b := by
  cases a <;> cases b <;> simp [dec, Represents, Option.map_eq_some_iff, word_iff]

def decodeRest (wide : Bool) : Rest Raw → Option (Rest (Atom wide))
  | [] => some []
  | (op, a) :: xs => do
    let x ← dec wide a
    let ys ← decodeRest wide xs
    return (op, x) :: ys

def Aligned : Rest Raw → Rest (Atom wide) → Prop
  | [], [] => True
  | (op, a) :: xs, (op', b) :: ys => op = op' ∧ Represents a b ∧ Aligned xs ys
  | _, _ => False

theorem aligned_iff (xs : Rest Raw) (ys : Rest (Atom wide)) :
    decodeRest wide xs = some ys ↔ Aligned xs ys := by
  induction xs generalizing ys with
  | nil => cases ys <;> simp [decodeRest, Aligned]
  | cons p xs ih =>
    rcases p with ⟨op, a⟩
    cases ys with
    | nil => simp [decodeRest, Option.bind_eq_some_iff, Aligned]
    | cons q ys =>
      rcases q with ⟨op', b⟩
      simp [decodeRest, Option.bind_eq_some_iff, Aligned, dec_iff, ih, and_assoc, and_comm, and_left_comm]

def Meaning (a : Raw) (xs : Rest Raw) (t : Tree (Atom wide)) :=
  Legal t ∧ Represents a (head t) ∧ Aligned xs (tail t)

theorem unique_tree (a : Raw) (xs : Rest Raw) (t u : Tree (Atom wide))
    (ht : Meaning a xs t) (hu : Meaning a xs u) : t = u := by
  apply Pratt.unique t u ht.1 hu.1
  · exact Option.some.inj (((dec_iff a _).mpr ht.2.1).symm.trans ((dec_iff a _).mpr hu.2.1))
  · exact Option.some.inj (((aligned_iff xs _).mpr ht.2.2).symm.trans ((aligned_iff xs _).mpr hu.2.2))

def translate (wide : Bool) (a : Raw) (xs : Rest Raw) : Option (Term wide) := do
  let first ← dec wide a
  let rest ← decodeRest wide xs
  Pipeline.compile first rest

theorem compile_tree (a : Raw) (xs : Rest Raw) (tree : Tree (Atom wide)) (e : Term wide)
    (ok : Meaning a xs tree) (typed : lower tree = some e) :
    translate wide a xs = some (optimize (law wide).fold e) := by
  have headOk := (dec_iff _ _).mpr ok.2.1
  have tailOk := (aligned_iff _ _).mpr ok.2.2
  simp [translate, headOk, tailOk, Pipeline.compile, roundtrip tree ok.1, finish, typed]

theorem compile_iff (a : Raw) (xs : Rest Raw) (code : Term wide) :
    translate wide a xs = some code ↔
      ∃ tree e, Meaning a xs tree ∧ lower tree = some e ∧ code = optimize (law wide).fold e := by
  constructor
  · intro h
    have source := h
    change ((dec wide a).bind fun first => (decodeRest wide xs).bind fun rest =>
      Pipeline.compile first rest) = some code at h
    simp only [Option.bind_eq_some_iff] at h
    obtain ⟨first, ha, rest, hx, accepted⟩ := h
    obtain ⟨tree, e, legal, eq, eq', lowered, _⟩ := Pipeline.to_syntax first rest code accepted
    subst first rest
    have good : Meaning a xs tree := ⟨legal, (dec_iff _ _).mp ha, (aligned_iff _ _).mp hx⟩
    exact ⟨tree, e, good, lowered,
      Option.some.inj (source.symm.trans (compile_tree a xs tree e good lowered))⟩
  · rintro ⟨tree, e, good, lowered, rfl⟩
    exact compile_tree a xs tree e good lowered

variable {α β : Type}

def execute (target : Extracted.Backend) (host : Host false)
    (env : Nat → RangeRules.Interval) (len : Option Nat) (code : Term false)
    (arr : Result (List α)) (hit : α → Result β) (miss : Result β) : Result β :=
  Bounds.optimized len (Ranges.analyze env code) arr (observeResult (run target host code)) hit miss

/-- Array, index, then the selected arm. The code we analyze is already
folded. All failures and ordered effects form part of the equality. -/
theorem array_match (a : Raw) (xs : Rest Raw) (code : Term false)
    (accepted : translate false a xs = some code)
    (target : Extracted.Backend) (host : Host false)
    (env : Nat → RangeRules.Interval)
    (sound : Ranges.Sound env (fun i => Pipeline.decode (host i)))
    (len : Option Nat) (arr : Result (List α)) (hit : α → Result β) (miss : Result β)
    (known : ∀ as n, arr.2 = .ok as → len = some n → as.length = n) :
    ∃ tree e, Meaning (wide := false) a xs tree ∧ lower tree = some e ∧
      (∀ other, Meaning a xs other → other = tree) ∧
      execute target host env len code arr hit miss =
      Bounds.matchGet arr (eval (law false) (fun i => Pipeline.decode (host i)) e) hit miss := by
  obtain ⟨tree, e, good, typed, eq⟩ := (compile_iff a xs code).mp accepted
  refine ⟨tree, e, good, typed, fun other ho => unique_tree a xs other tree ho good, ?_⟩
  unfold execute
  rw [target_correct]
  rw [Bounds.ordered _ _ _ _ _ _ known (Ranges.expression_sound env _ sound code)]
  rw [eq, preserves]

/-- Removing the check cannot introduce an unchecked out-of-range access. -/
theorem erased_access (code : Term false) (target : Extracted.Backend) (host : Host false)
    (env : Nat → RangeRules.Interval)
    (sound : Ranges.Sound env (fun i => Pipeline.decode (host i))) (as : List α)
    (erased : Bounds.eliminated (some as.length) (Ranges.analyze env code) = true)
    (i : Int) (ok : (observeResult (run target host code)).2 = .ok i) :
    ∃ x, Arrays.get as i = some x ∧ ∀ (hit : α → Result β), Bounds.unchecked as i hit = hit x := by
  rw [target_correct] at ok
  have range := Ranges.expression_sound env _ sound code i ok
  have valid := Bounds.provable as.length _ erased i range
  have nonneg := valid.1
  have index : i.toNat < as.length := by unfold Arrays.Valid at valid; omega
  refine ⟨as[i.toNat], ?_, ?_⟩
  · simp [Arrays.get, show ¬ i < 0 by omega, index]
  · intro hit
    simp [Bounds.unchecked, nonneg, index]

end Emela.IndexExpr
