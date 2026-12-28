import DataProof.Bounds

namespace DataProof

variable {α ε : Type}
abbrev Line := List Char
abbrev Reader (α ε : Type) := Line → Except ε α

-- Split on LF only. A final LF leaves one empty suffix. CR remains with the JSON parser.
def splitLF : Line → List Line
  | [] => [[]]
  | c :: cs =>
    if c = '\n' then [] :: splitLF cs
    else match splitLF cs with
      | [] => [[c]]
      | l :: ls => (c :: l) :: ls

def records : List Line → List Line
  | [] => []
  | l :: ls => if l = [] ∧ ls = [] then [] else l :: records ls

-- The tail-recursive reader with a reversed accumulator, as in read_lines.
def readRev (dec : Reader α ε) (line : Nat) (acc : List α) :
    List Line → Except (Nat × ε) (List α)
  | [] => .ok acc.reverse
  | s :: ss =>
    if s = [] ∧ ss = [] then .ok acc.reverse
    else match dec s with
      | .error e => .error (line, e)
      | .ok x => readRev dec (line + 1) (x :: acc) ss

def readLines (dec : Reader α ε) (text : Line) : Except (Nat × ε) (List α) :=
  readRev dec 1 [] (splitLF text)

-- Simple forward specification. A blank physical record still reaches dec.
def parseAt (dec : Reader α ε) (line : Nat) :
    List Line → Except (Nat × ε) (List α)
  | [] => .ok []
  | s :: ss =>
    match dec s with
    | .error e => .error (line, e)
    | .ok x => match parseAt dec (line + 1) ss with
      | .error e => .error e
      | .ok ys => .ok (x :: ys)

def finish {δ : Type} (acc : List α) : Except δ (List α) → Except δ (List α)
  | .error e => .error e
  | .ok xs => .ok (acc.reverse ++ xs)

theorem lines_acc (dec : Reader α ε) (ss : List Line) (n : Nat) (acc : List α) :
    readRev dec n acc ss = finish acc (parseAt dec n (records ss)) := by
  induction ss generalizing n acc with
  | nil => simp [readRev, parseAt, finish, records]
  | cons s ss ih =>
    rw [readRev, records]
    split
    · simp [parseAt, finish]
    · rw [parseAt]
      cases res : dec s with
      | error e => rfl
      | ok x =>
        simp only [ih]
        cases parseAt dec (n + 1) (records ss) <;> simp [finish]

theorem lines_in_order (dec : Reader α ε) (text : Line) :
    readLines dec text = parseAt dec 1 (records (splitLF text)) := by
  rw [readLines, lines_acc]
  cases parseAt dec 1 (records (splitLF text)) <;> simp [finish]

theorem first_error (dec : Reader α ε) (pre post : List Line) (s : Line)
    (e : ε) (n : Nat) (before : ∀ l ∈ pre, ∃ x, dec l = .ok x) (bad : dec s = .error e) :
    parseAt dec n (pre ++ s :: post) = .error (n + pre.length, e) := by
  induction pre generalizing n with
  | nil => simp [parseAt, bad]
  | cons a as ih =>
    obtain ⟨val, ok⟩ := before a (by simp)
    have h := ih (n + 1) (fun b hb => before b (by simp [hb]))
    simp [parseAt, ok, h, Nat.add_assoc, Nat.add_comm 1]

theorem lines_first_error (dec : Reader α ε) (text : Line) (pre post : List Line)
    (s : Line) (e : ε) (cut : records (splitLF text) = pre ++ s :: post)
    (before : ∀ l ∈ pre, ∃ x, dec l = .ok x) (bad : dec s = .error e) :
    readLines dec text = .error (1 + pre.length, e) := by
  rw [lines_in_order, cut, first_error dec pre post s e 1 before bad]

theorem line_counter_fits (pre post : List Line) (s : Line)
    (fit : ((pre ++ s :: post).length : Int) ≤ maxInt) :
    wrap (1 + (pre.length : Int)) = 1 + pre.length := by
  simp only [List.length_append, List.length_cons] at fit
  apply wrap_exact <;> omega

theorem empty_file (dec : Reader α ε) : readLines dec [] = .ok [] := by
  simp [readLines, splitLF, readRev]

theorem blank_line (dec : Reader α ε) (e : ε) (reject : dec [] = .error e) :
    readLines dec ['\n'] = .error (1, e) := by
  simp [readLines, splitLF, readRev, reject]

def renderLines (enc : α → Line) (xs : List α) : Line :=
  (xs.map (fun x => enc x ++ ['\n'])).flatten

theorem emit_split (s tail : Line) (clean : '\n' ∉ s) :
    splitLF (s ++ '\n' :: tail) = s :: splitLF tail := by
  induction s with
  | nil => simp [splitLF]
  | cons c cs ih =>
    simp only [List.mem_cons, not_or] at clean
    simp only [List.cons_append, splitLF, Ne.symm clean.1, ite_false, ih clean.2]

theorem render_split (enc : α → Line) (xs : List α) (clean : ∀ x ∈ xs, '\n' ∉ enc x) :
    splitLF (renderLines enc xs) = xs.map enc ++ [[]] := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    have row : renderLines enc (x :: xs) = enc x ++ '\n' :: renderLines enc xs := by
      simp [renderLines]
    rw [row, emit_split _ _ (clean x (by simp)), ih (fun y hy => clean y (by simp [hy]))]
    rfl

theorem records_tail (ls : List Line) : records (ls ++ [[]]) = ls := by
  induction ls with
  | nil => simp [records]
  | cons l ls ih => simp [records, ih]

theorem render_records (enc : α → Line) (xs : List α) (clean : ∀ x ∈ xs, '\n' ∉ enc x) :
    records (splitLF (renderLines enc xs)) = xs.map enc := by
  rw [render_split enc xs clean, records_tail]

theorem parse_encoded (enc : α → Line) (dec : Reader α ε) (xs : List α)
    (ok : ∀ x ∈ xs, dec (enc x) = .ok x) (n : Nat) :
    parseAt dec n (xs.map enc) = .ok xs := by
  induction xs generalizing n with
  | nil => rfl
  | cons x xs ih =>
    have head := ok x (by simp)
    have tail := ih (fun y hy => ok y (by simp [hy])) (n + 1)
    simp [parseAt, head, tail]

theorem lines_roundtrip (enc : α → Line) (dec : Reader α ε) (xs : List α)
    (clean : ∀ x ∈ xs, '\n' ∉ enc x) (ok : ∀ x ∈ xs, dec (enc x) = .ok x) :
    readLines dec (renderLines enc xs) = .ok xs := by
  rw [lines_in_order, render_records enc xs clean, parse_encoded enc dec xs ok]

def signedLine {δ : Type} : Except (Nat × ε) δ → Except (Int × ε) δ
  | .ok val => .ok val
  | .error (n, e) => .error (n, e)

def machineRead (dec : Reader α ε) (line : Int) (acc : List α) :
    List Line → Except (Int × ε) (List α)
  | [] => .ok acc.reverse
  | s :: ss =>
    if s = [] ∧ ss = [] then .ok acc.reverse
    else match dec s with
      | .error e => .error (line, e)
      | .ok x => machineRead dec (wrap (line + 1)) (x :: acc) ss

-- The unused final increment may wrap. Every reported line still fits.
theorem read_counter_agrees (dec : Reader α ε) (ss : List Line) (n : Nat) (acc : List α)
    (fit : (n : Int) + (records ss).length ≤ maxInt + 1) :
    machineRead dec (wrap n) acc ss = signedLine (readRev dec n acc ss) := by
  induction ss generalizing n acc with
  | nil => rfl
  | cons s ss ih =>
    rw [machineRead, readRev]
    split
    · rfl
    · rename_i more
      rw [records, ite_eq_right more, List.length_cons] at fit
      rw [wrap_exact _ (by omega) (by omega)]
      cases d : dec s with
      | error e => rfl
      | ok x =>
        have tail := ih (n + 1) (x :: acc) (by omega)
        simpa using tail

theorem machine_lines_agree (dec : Reader α ε) (text : Line)
    (fit : ((records (splitLF text)).length : Int) ≤ maxInt) :
    machineRead dec 1 [] (splitLF text) = signedLine (readLines dec text) := by
  have h := read_counter_agrees dec (splitLF text) 1 [] (by omega)
  rw [wrap_exact _ (by omega) (by unfold maxInt; omega)] at h
  exact h

end DataProof
