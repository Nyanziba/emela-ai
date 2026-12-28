import Emela.LayoutRules

/-! [lex.continuation]. The implementation consumes significant tokens
left-to-right and maintains four error-set states. The reference reads
the suffix of each logical line backwards. Both admit a recovery extension
after an uppercase name. Qualified well-formed type paths begin with a
type name, never with an all-uppercase name. -/
namespace Emela.Layout
open LayoutRules

def phase : List Token → Phase
  | [] => .out
  | t :: ts => advance (phase ts) t

/-- The most recent significant token is first. A bar can only extend a
sequence that already completed at least one error item. -/
def ends : List Token → Phase → Bool
  | [], _ => false
  | t :: ts, .before => t == .fails || (t == .bar && ends ts .done)
  | t :: ts, .done => (t == .typeName && (ends ts .before || ends ts .dot)) ||
                       (t == .upper && ends ts .before)
  | t :: ts, .dot => t == .dot && ends ts .done
  | _ :: _, .out => false

theorem phase_correct (ts : List Token) :
    (phase ts == .before) = ends ts .before ∧
    (phase ts == .done) = ends ts .done ∧
    (phase ts == .dot) = ends ts .dot := by
  induction ts with
  | nil => decide
  | cons t ts ih =>
    rw [phase, ends, ends, ends, ← ih.1, ← ih.2.1, ← ih.2.2]
    cases phase ts <;> cases t <;> exact ⟨rfl, rfl, rfl⟩

inductive ErrorItem : List Token → Prop
  | param : ErrorItem [.upper]
  | named : ErrorItem [.typeName]
  | qualified {xs : List Token} : ErrorItem xs → xs ≠ [.upper] →
      ErrorItem (.typeName :: .dot :: xs)

inductive Clause : List Token → Prop
  | first {item : List Token} (tail : List Token) : ErrorItem item → Clause (item ++ .fails :: tail)
  | more {item prev : List Token} : Clause prev → ErrorItem item → Clause (item ++ .bar :: prev)

theorem item_finishes (ds prev : List Token) (valid : ErrorItem ds) (start : phase prev = .before) :
    phase (ds ++ prev) = .done := by
  induction valid with
  | param | named => simp [phase, start, advance]
  | qualified item ne ih => simp only [List.cons_append, phase, ih, advance]

theorem clause_finishes (prev : List Token) (h : Clause prev) : phase prev = .done := by
  induction h with
  | first tail item => exact item_finishes _ _ item (by simp [phase, advance])
  | more before item ih => exact item_finishes _ _ item (by simp [phase, ih, advance])

/-- The automaton alone is intentionally not a grammar check. -/
theorem recovered_prefix :
    phase [.typeName, .dot, .upper, .fails] = .done ∧
    ¬ErrorItem [.typeName, .dot, .upper] := by
  refine ⟨rfl, ?_⟩
  intro h
  cases h
  contradiction

def starts : Token → Bool
  | .op op => op != .MINUS && op != .PIPE2
  | .dot | .escapeKw | .otherwise | .insteadKw | .arrow => true
  | _ => false

theorem starts_exact (t : Token) : direct t = starts t := by
  cases t with
  | op op => cases op <;> rfl
  | _ => rfl

def adjust (stk : List Token) (t : Token) :=
  if pushes t then t :: stk else if t == .close then stk.tail else stk

def nest (stk : List Token) : Token → List Token
  | .round => .round :: stk
  | .square => .square :: stk
  | .brace => .brace :: stk
  | .interp => .interp :: stk
  | .close => stk.tail
  | _ => stk

theorem adjust_eq (stk : List Token) (t : Token) : adjust stk t = nest stk t := by
  cases t <;> rfl

def forced : List Token → Bool
  | .round :: _ | .square :: _ | .interp :: _ => true
  | _ => false

theorem innermost (stk : List Token) : stk.head?.any inside = forced stk := by
  cases stk with
  | nil => rfl
  | cons t _ => cases t <;> rfl

def ignorable (t : Token) := t == .trivia || t == .newline

def nextAny (ts : List Token) := ts.find? (fun t => !ignorable t)

def nextLineToken (ts : List Token) := ts.find? (· != .trivia)

def compact (ts : List Token) := ts.filter (· != .trivia)

def leading (ts : List Token) := (compact ts).dropWhile (· == .newline)

theorem one_line (ts : List Token) : nextLineToken ts = (compact ts).head? := by
  simp [nextLineToken, compact]

theorem across_lines (ts : List Token) : nextAny ts = (leading ts).head? := by
  induction ts with
  | nil => rfl
  | cons t ts ih =>
    by_cases space : t = .trivia
    · subst t
      simpa [nextAny, leading, compact, ignorable] using ih
    by_cases nl : t = .newline
    · subst t
      simpa [nextAny, leading, compact, ignorable] using ih
    simp [nextAny, leading, compact, ignorable, space, nl]

def look (completed : Bool) : List Token → Bool
  | [] => false
  | t :: ts =>
    if ignorable t then look completed ts else
    direct t ||
    (t == .matchKw && nextAny ts == some .brace) ||
    (t == .insteadName && nextLineToken ts == some .brace) ||
    ((t == .fails || t == .uses) && (nextLineToken ts).any setHead) ||
    (completed && t == .bar)

def clauseStart : List Token → Bool
  | .typeName :: _ | .upper :: _ | .brace :: _ => true
  | _ => false

def begins (completed : Bool) : List Token → Bool
  | [] => false
  | t :: ts =>
    starts t ||
    (t == .matchKw && (ts.dropWhile (· == .newline)).head? == some .brace) ||
    (t == .insteadName && ts.head? == some .brace) ||
    ((t == .fails || t == .uses) && clauseStart ts) ||
    (completed && t == .bar)

theorem clause_start (ts : List Token) : ts.head?.any setHead = clauseStart ts := by
  cases ts with
  | nil => rfl
  | cons t _ => cases t <;> rfl

theorem lookahead (completed : Bool) (ts : List Token) :
    look completed ts = begins completed (leading ts) := by
  induction ts with
  | nil => rfl
  | cons t ts ih =>
    by_cases space : t = .trivia
    · subst t
      simpa [look, ignorable, leading, compact] using ih
    by_cases nl : t = .newline
    · subst t
      simpa [look, ignorable, leading, compact] using ih
    have start : leading (t :: ts) = t :: compact ts := by
      simp [leading, compact, space, nl]
    have keep : ignorable t = false := by simp [ignorable, space, nl]
    rw [start]
    simp only [look, keep, Bool.false_eq_true, ite_false, begins, one_line, across_lines,
      clause_start, starts_exact, leading]

def scan (stk : List Token) (p : Phase) : List Token → List Bool
  | [] => []
  | t :: ts =>
    if t == .newline then
      let cont := stk.head?.any inside || look (p == .done) ts
      cont :: scan stk (if cont then p else .out) ts
    else if t == .trivia then scan stk p ts
    else scan (adjust stk t) (advance p t) ts

def reference (stk : List Token) (rev : List Token) : List Token → List Bool
  | [] => []
  | t :: ts =>
    if t == .newline then
      let cont := forced stk || begins (ends rev .done) (leading ts)
      cont :: reference stk (if cont then rev else []) ts
    else if t == .trivia then reference stk rev ts
    else reference (nest stk t) (t :: rev) ts

theorem correct (stk rev ts : List Token) :
    scan stk (phase rev) ts = reference stk rev ts := by
  induction ts generalizing stk rev with
  | nil => rfl
  | cons t ts ih =>
    simp only [scan, reference, (phase_correct rev).2.1, lookahead, innermost, adjust_eq]
    split
    · congr 1
      split
      · exact ih stk rev
      · exact ih stk []
    · split
      · exact ih stk rev
      · exact ih _ (t :: rev)

theorem newlines (ts : List Token) : scan [] .out ts = reference [] [] ts := correct [] [] ts

theorem continue_error_list (stk rev rest : List Token) (valid : Clause rev) :
    scan stk (phase rev) (.newline :: .bar :: rest) =
      true :: scan stk .done (.bar :: rest) := by
  rw [clause_finishes rev valid]
  simp [scan, look, ignorable, direct]

theorem bracket_priority (rev rest : List Token) :
    (scan [.brace, .round] (phase rev) (.newline :: .op .MINUS :: rest)).head? = some false ∧
    (scan [.round, .brace] (phase rev) (.newline :: .op .MINUS :: rest)).head? = some true := by
  simp [scan, look, ignorable, inside, direct]

theorem leading_trivia (ts : List Token) :
    leading (ts.filter (· != .trivia)) = leading ts := by
  simp [leading, compact, List.filter_filter]

theorem comments (stk : List Token) (p : Phase) (ts : List Token) :
    scan stk p (compact ts) = scan stk p ts := by
  induction ts generalizing stk p with
  | nil => rfl
  | cons t ts ih =>
    by_cases space : t = .trivia
    · subst t
      simpa [compact, scan] using ih stk p
    have keep : compact (t :: ts) = t :: compact ts := by simp [compact, space]
    have same (b : Bool) : look b (compact ts) = look b ts := by
      rw [lookahead, lookahead]
      exact congrArg (begins b) (leading_trivia ts)
    simp only [keep, scan, same, ih]

theorem count_breaks (stk : List Token) (p : Phase) (ts : List Token) :
    (scan stk p ts).length = ts.count .newline := by
  induction ts generalizing p stk with
  | nil => rfl
  | cons t ts ih =>
    by_cases nl : t = .newline
    · subst t
      simp [scan, ih]
    simp [scan, nl]
    split <;> exact ih _ _

end Emela.Layout
