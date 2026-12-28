import Emela.SourceRules
import Emela.Layout

/-! Arithmetic fragments inside a function argument. Runs of word characters
are candidates: the next stage accepts only integer literals or x and y.
No strings, unary operators or recovery from errors outside this fragment. -/
namespace Emela.Source
open SourceRules Extracted

inductive Kind where
  | space | word | comment | cr | lf | op (o : Op) | other
  deriving DecidableEq, Repr

def classify (c : Char) :=
  if blank c then Kind.space else if wordChar c then .word else
  match c with
  | '#' => .comment
  | '\r' => .cr
  | '\n' => .lf
  | ch => ((symbol ch).map Kind.op).getD .other

def letterOrDigit (c : Char) := c.isAlphanum || c == '_'

theorem alphabet (c : Char) : wordChar c = letterOrDigit c := by
  apply Bool.eq_iff_iff.mpr
  simp [letterOrDigit, Char.isAlphanum, Char.isAlpha, Char.isLower,
    Char.isUpper, Char.isDigit, wordChar, UInt32.le_iff_toNat_le, or_assoc]

theorem horizontal (c : Char) : blank c = (c == ' ' || c == '\t') := by
  apply Bool.eq_iff_iff.mpr
  simp only [blank, decide_eq_true_eq, Bool.or_eq_true, beq_iff_eq]
  exact or_congr (@Char.toNat_inj c ' ') (@Char.toNat_inj c '\t')

def category (c : Char) :=
  if c == ' ' || c == '\t' then Kind.space else if letterOrDigit c then .word else
  match c with
  | '#' => .comment
  | '\r' => .cr
  | '\n' => .lf
  | '+' => .op .PLUS
  | '-' => .op .MINUS
  | '*' => .op .STAR
  | '/' => .op .SLASH
  | '%' => .op .PERCENT
  | _ => .other

theorem classify_exact (c : Char) : classify c = category c := by
  simp only [classify, category, horizontal, alphabet]
  split <;> first | rfl | split
  all_goals first | rfl | split
  all_goals simp [symbol] <;> split <;> grind

def stays : Kind → Char → Bool
  | .word => wordChar
  | .space => blank
  | .comment => fun c => c != '\r' && c != '\n'
  | _ => fun _ => false

def allowed : Kind → Char → Bool
  | .word => letterOrDigit
  | .space => fun c => c == ' ' || c == '\t'
  | .comment => fun c => !(c == '\r' || c == '\n')
  | _ => fun _ => false

theorem stays_exact (k : Kind) : stays k = allowed k := by
  funext c
  cases k <;> simp [stays, allowed, horizontal, alphabet, bne]

/-- A token always has a first character. -/
structure Piece where
  first : Char
  more : List Char
  deriving DecidableEq, Repr

def Piece.chars (t : Piece) := t.first :: t.more

def source (ts : List Piece) := ts.flatMap Piece.chars

def maximal (p : Char → Bool) (ds rest : List Char) : Prop :=
  ds.all p = true ∧ (∀ x xs, rest = x :: xs → p x = false)

theorem longest (p : Char → Bool) (input ds rest : List Char) :
    (input.takeWhile p, input.dropWhile p) = (ds, rest) ↔
    input = ds ++ rest ∧ maximal p ds rest := by
  constructor
  · intro h
    cases h
    refine ⟨List.takeWhile_append_dropWhile.symm, List.all_takeWhile, ?_⟩
    intro x xs eq
    simpa [eq] using List.head?_dropWhile_not p input
  · rintro ⟨rfl, good, last⟩
    have first : rest.takeWhile p = [] := by
      cases rest with
      | nil => rfl
      | cons x xs => simp [last x xs rfl]
    have cut : (ds ++ rest).takeWhile p = ds := by
      rw [List.takeWhile_append_of_pos (List.all_eq_true.mp good), first, List.append_nil]
    have same : (ds ++ rest).dropWhile p = rest := by
      apply List.append_cancel_left (as := ds)
      conv => lhs; lhs; rw [← cut]
      exact List.takeWhile_append_dropWhile
    rw [cut, same]

def splitTail (k : Kind) (cs : List Char) : Option (List Char × List Char) :=
  if k = .other then none else if k = .cr then
    match cs with
    | '\n' :: rest => some (['\n'], rest)
    | _ => none
  else some (cs.takeWhile (stays k), cs.dropWhile (stays k))

def Matches (k : Kind) (ds rest : List Char) : Prop :=
  k ≠ .other ∧ if k = .cr then ds = ['\n'] else maximal (allowed k) ds rest

theorem split_iff (k : Kind) (cs ds rest : List Char) :
    splitTail k cs = some (ds, rest) ↔ cs = ds ++ rest ∧ Matches k ds rest := by
  by_cases bad : k = .other
  · simp [bad, splitTail, Matches]
  by_cases cr : k = .cr
  · subst k
    simp [splitTail, Matches]
    constructor
    · split <;> simp_all <;> grind
    · rintro ⟨rfl, rfl⟩; rfl
  · simpa [Matches, splitTail, cr, bad, stays_exact] using
      (longest (allowed k) cs ds rest)

def Valid : List Piece → Prop
  | [] => True
  | t :: ts => Matches (category t.first) t.more (source ts) ∧ Valid ts

def loop : Nat → List Char → Option (List Piece)
  | _, [] => some []
  | 0, _::_ => none
  | fuel + 1, c::cs => do
    let (ds, rest) ← splitTail (classify c) cs
    let xs ← loop fuel rest
    return ⟨c, ds⟩ :: xs

theorem source_cons (t : Piece) (ts : List Piece) :
    source (t :: ts) = t.first :: (t.more ++ source ts) := by
  simp [source, Piece.chars]

theorem loop_iff (fuel : Nat) (cs : List Char) (ts : List Piece) (enough : cs.length ≤ fuel) :
    loop fuel cs = some ts ↔ cs = source ts ∧ Valid ts := by
  induction fuel generalizing cs ts with
  | zero =>
    have empty : cs = [] := List.length_eq_zero_iff.mp (by omega)
    subst cs
    cases ts <;> simp [loop, Valid, source, Piece.chars]
  | succ n ih =>
    cases cs with
    | nil => cases ts <;> simp [loop, Valid, source, Piece.chars]
    | cons c cs =>
      simp only [List.length_cons] at enough
      constructor
      · intro run
        change ((splitTail (classify c) cs).bind fun p =>
          (loop n p.2).bind fun xs => some (⟨c, p.1⟩ :: xs)) = some ts at run
        simp only [Option.bind_eq_some_iff, Option.some.injEq] at run
        rcases run with ⟨⟨ds, rest⟩, split, finish⟩
        obtain ⟨ys, ok, eq⟩ := finish
        cases eq
        obtain ⟨rfl, good⟩ := (split_iff _ _ _ _).mp split
        simp only [List.length_append] at enough
        obtain ⟨rfl, valid⟩ := (ih rest ys (by omega)).mp ok
        exact ⟨(source_cons ⟨c, ds⟩ ys).symm, by simpa only [Valid, ← classify_exact] using And.intro good valid⟩
      · rintro ⟨eq, good⟩
        cases ts with
        | nil => contradiction
        | cons t ts =>
          cases t with
          | mk x ds =>
            rw [source_cons] at eq
            cases eq
            rw [Valid, ← classify_exact] at good
            simp only [List.length_append] at enough
            have tail := (ih (source ts) ts (by omega)).mpr ⟨rfl, good.2⟩
            have head := (split_iff _ _ _ _).mpr ⟨rfl, good.1⟩
            simp [loop, head, tail]

def scan (cs : List Char) := loop cs.length cs

theorem scan_iff (cs : List Char) (ts : List Piece) :
    scan cs = some ts ↔ cs = source ts ∧ Valid ts := loop_iff _ _ _ (by omega)

theorem unique (ts us : List Piece) (a : Valid ts) (b : Valid us)
    (same : source ts = source us) : ts = us :=
  Option.some.inj (((scan_iff (source ts) ts).mpr ⟨rfl, a⟩).symm.trans
    ((scan_iff _ _).mpr ⟨same, b⟩))

theorem lone_cr : scan ['\r'] = none := by decide

theorem unsupported_space : scan ['　'] = none := by decide

theorem comment_crlf (body : List Char)
    (noEnd : ∀ c ∈ body, c ≠ '\r' ∧ c ≠ '\n') :
    scan ('#' :: body ++ ['\r', '\n']) = some [⟨'#', body⟩, ⟨'\r', ['\n']⟩] := by
  apply (scan_iff _ _).mpr
  refine ⟨by simp [source, Piece.chars], ?_⟩
  change Matches .comment body ['\r', '\n'] ∧ Matches .cr ['\n'] [] ∧ True
  simp [Matches, maximal, allowed, List.all_eq_true]
  exact noEnd

def mark : Kind → LayoutRules.Token
  | .cr | .lf => .newline
  | .space | .comment => .trivia
  | .op o => .op o
  | _ => .other

def tags (ts : List Piece) := ts.map fun t => mark (classify t.first)

/-- In an argument list with no nested delimiter in the fragment,
the nearest open parenthesis forces every line break to continue. -/
theorem in_argument (ts : List Piece) (stk : List LayoutRules.Token) (p : LayoutRules.Phase) :
    Layout.scan (.round :: stk) p (tags ts) =
    List.replicate ((tags ts).count .newline) true := by
  induction ts generalizing p with
  | nil => rfl
  | cons t ts ih =>
    change Layout.scan _ _ (mark (classify t.first) :: tags ts) =
      List.replicate ((mark (classify t.first) :: tags ts).count .newline) true
    cases classify t.first <;>
      simp [Layout.scan, mark, Layout.adjust, LayoutRules.pushes, LayoutRules.inside,
        ih, List.replicate_succ]

theorem line_agreement (ts : List Piece) (stk rev : List LayoutRules.Token) :
    Layout.reference (.round :: stk) rev (tags ts) =
    List.replicate ((tags ts).count .newline) true := by
  rw [← Layout.correct, in_argument]

def bytes (ts : List Piece) :=
  (ts.map fun t => (String.ofList t.chars).utf8ByteSize).sum

theorem byte_length (ts : List Piece) :
    bytes ts = (String.ofList (source ts)).utf8ByteSize := by
  induction ts with
  | nil => rfl
  | cons t ts ih =>
    simp only [source, List.flatMap_cons, String.ofList_append, String.utf8ByteSize_append]
    exact congrArg ((String.ofList t.chars).utf8ByteSize + ·) ih

theorem byte_boundaries (s : String) (before after : List Piece)
    (ok : scan s.toList = some (before ++ after)) :
    (⟨bytes before⟩ : String.Pos.Raw).IsValid s ∧
      bytes before + bytes after = s.utf8ByteSize := by
  have eq := ((scan_iff _ _).mp ok).1
  have spell : s = String.ofList (source before) ++ String.ofList (source after) := by
    simpa [source] using congrArg String.ofList eq
  rw [spell, byte_length, byte_length, String.utf8ByteSize_append]
  exact ⟨String.Pos.Raw.isValid_iff_exists_append.mpr ⟨_, _, rfl, rfl⟩, rfl⟩

theorem extract_bytes (s : String) (before : List Piece) (t : Piece) (after : List Piece)
    (ok : scan s.toList = some (before ++ t :: after)) :
    let data := (String.ofList t.chars).toByteArray
    s.toByteArray.extract (bytes before) (bytes before + data.size) = data := by
  have eq := ((scan_iff _ _).mp ok).1
  have spell : s = String.ofList (source before) ++
      (String.ofList t.chars ++ String.ofList (source after)) := by
    simpa [source] using congrArg String.ofList eq
  rw [spell, byte_length, String.toByteArray_append, String.toByteArray_append]
  dsimp only [String.utf8ByteSize]
  conv => lhs; arg 2; rw [← Nat.add_zero (String.ofList (source before)).toByteArray.size]
  rw [ByteArray.extract_append_size_add, ByteArray.extract_append_eq_left rfl]

end Emela.Source
