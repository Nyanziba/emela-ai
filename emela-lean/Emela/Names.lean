import Std

/-! [lex.name], [module.name]. The lexer is already past reserved words.
Only the uppercase-initial branch can be a type name. The resolver tests for
a lowercase letter explicitly. Here the token is a nonempty sequence of
ASCII classes, with invalid characters represented by other. -/

namespace Emela.Names

inductive Kind where
  | upper | lower | digit | underscore | other
  deriving DecidableEq, Repr

def upperName : Kind → Bool
  | .upper | .digit | .underscore => true
  | _ => false

def alnum : Kind → Bool
  | .upper | .lower | .digit => true
  | _ => false

def lexerType : List Kind → Bool
  | .upper :: tail => !(tail.all upperName) && tail.all alnum
  | _ => false

def resolverType : List Kind → Bool
  | .upper :: tail => tail.contains .lower && tail.all alnum
  | _ => false

theorem no_lower (xs : List Kind) (h : xs.all alnum = true) :
    xs.all upperName = !xs.contains .lower := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    simp only [List.all_cons, Bool.and_eq_true] at h
    have rest := ih h.2
    cases x <;> simp_all [alnum, upperName]

theorem lexer_resolver_agree (xs : List Kind) : lexerType xs = resolverType xs := by
  cases xs with
  | nil => rfl
  | cons c cs =>
    cases c with
    | upper =>
      cases h : cs.all alnum with
      | false => simp [lexerType, resolverType, h]
      | true => simp [lexerType, resolverType, no_lower cs h, h]
    | _ => rfl

theorem needs_lowercase (xs : List Kind) (h : lexerType xs = true) :
    .lower ∈ xs := by
  rw [lexer_resolver_agree] at h
  cases xs with
  | nil => contradiction
  | cons c cs =>
    cases c <;> simp [resolverType] at h
    simp [h.1]

def cap : List Char → List Char
  | [] => []
  | c :: cs => c.toUpper :: cs

def segment (words : List (List Char)) : List Char := words.flatMap cap

theorem word_length (word : List Char) : (cap word).length = word.length := by
  cases word <;> rfl

theorem segment_length (words : List (List Char)) :
    (segment words).length = (words.map List.length).sum := by
  induction words with
  | nil => rfl
  | cons x xs ih =>
    change (cap x ++ segment xs).length = _
    simp [ih, word_length]

theorem digit_collision (word : List Char) (tail : List Char) (d : Char)
    (nonempty : word ≠ []) (unchanged : d.toUpper = d) :
    segment [word, d :: tail] = segment [word ++ d :: tail] := by
  cases word with
  | nil => contradiction
  | cons x xs => simp [segment, cap, unchanged]

theorem http_collision :
    segment ["http".toList, "2".toList] = segment ["http2".toList] := by decide

end Emela.Names
