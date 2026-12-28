import Emela.PositionRules

/-! Positions at scalar boundaries. LineIndex supplies a row and the bytes
between the last LF and the boundary. For UTF-16 we model the column
adjustments for complete characters on that line. ASCII visits are no-ops. -/
namespace Emela.Positions
open PositionRules

def utf16 (c : Char) : Nat := if c.toNat ≤ 65535 then 1 else 2

def units (xs : List Char) := (xs.map utf16).sum

def octets (xs : List Char) := (String.ofList xs).utf8ByteSize

def discount (c : Char) := c.utf8Size - (if c.utf8Size = 4 then 2 else 1)

theorem measure (c : Char) :
    0 < utf16 c ∧ utf16 c + discount c = c.utf8Size := by
  simp [discount, utf16, Char.utf8Size, UInt32.le_iff_toNat_le]
  (repeat' split) <;> omega

theorem bytes_cons (c : Char) (cs : List Char) :
    octets (c :: cs) = c.utf8Size + octets cs := by
  change (String.ofList ([c] ++ cs)).utf8ByteSize = _
  rw [String.ofList_append, String.utf8ByteSize_append, ← String.singleton_eq_ofList,
    String.utf8ByteSize_singleton]
  rfl

theorem units_cons (c : Char) (cs : List Char) :
    units (c :: cs) = utf16 c + units cs := rfl

theorem bounds (cs : List Char) : cs.length ≤ units cs ∧ units cs ≤ octets cs := by
  induction cs with
  | nil => decide
  | cons c cs ih =>
    rw [List.length_cons, units_cons, bytes_cons]
    have := measure c
    omega

/-- The subtraction is checked in line-index. On a scalar boundary the
characters that precede the offset each contribute a nonnegative discount. -/
def widen : List Char → Nat → Option Nat
  | [], column => some column
  | c :: cs, column =>
    if discount c ≤ column then widen cs (column - discount c) else none

theorem widen_exact (cs : List Char) (extra : Nat) :
    widen cs (octets cs + extra) = some (units cs + extra) := by
  induction cs generalizing extra with
  | nil => rfl
  | cons c cs ih =>
    have := measure c
    rw [widen, units_cons, bytes_cons, ite_eq_left (by omega)]
    rw [show c.utf8Size + octets cs + extra - discount c =
        octets cs + (utf16 c + extra) by omega,
      show utf16 c + units cs + extra = units cs + (utf16 c + extra) by omega]
    exact ih _

theorem no_fallback (cs : List Char) : widen cs (octets cs) = some (units cs) := by
  exact widen_exact cs 0

/-- The inverse starts with a UTF-16 column and increases it at each
completed character. It stops at the boundary before the suffix. -/
def narrow : List Char → Nat → Nat → Option Nat
  | [], _, column => some column
  | c :: cs, start, column =>
    if start < column then
      if column + discount c < 2 ^ 32 then
        narrow cs (start + c.utf8Size) (column + discount c)
      else none
    else some column

theorem stop (rest : List Char) (column : Nat) :
    narrow rest column column = some column := by
  cases rest <;> simp [narrow]

theorem restore (cs rest : List Char) (start : Nat) (size : start + octets cs < 2^32) :
    narrow (cs ++ rest) start (start + units cs) = some (start + octets cs) := by
  induction cs generalizing start with
  | nil => exact stop rest start
  | cons c cs ih =>
    rw [bytes_cons] at size
    have := measure c
    have := bounds cs
    rw [List.cons_append, units_cons, bytes_cons, narrow, ite_eq_left (by omega),
      ite_eq_left (by omega)]
    rw [show start + (utf16 c + units cs) + discount c = start + c.utf8Size + units cs by omega,
      ← Nat.add_assoc start _ (octets cs)]
    exact ih _ (by omega)

theorem scalar_roundtrip (cs rest : List Char) (size : octets cs < 2^32) :
    (widen cs (octets cs)).bind (narrow (cs ++ rest) 0) = some (octets cs) := by
  simpa [no_fallback] using restore cs rest 0 (by simpa)

def current (cs : List Char) := (cs.reverse.takeWhile (· != '\n')).reverse

def earlier (cs : List Char) := (cs.reverse.dropWhile (· != '\n')).reverse

theorem split_line (cs : List Char) : earlier cs ++ current cs = cs := by
  unfold earlier current
  rw [← List.reverse_append, List.takeWhile_append_dropWhile, List.reverse_reverse]

theorem line_without_lf (cs : List Char) : '\n' ∉ current cs := by
  intro member
  have inRun := List.mem_reverse.mp member
  have neg := List.all_eq_true.mp (List.all_takeWhile (p := (· != '\n')) (l := cs.reverse)) _ inRun
  simp at neg

def byteColumn (cs : List Char) := octets cs - octets (earlier cs)

theorem sum_octets (cs : List Char) :
    octets (earlier cs) + octets (current cs) = octets cs := by
  unfold octets
  rw [← String.utf8ByteSize_append, ← String.ofList_append, split_line]

theorem column_exact (cs : List Char) : byteColumn cs = octets (current cs) := by
  unfold byteColumn
  have := sum_octets cs
  omega

def cli (text : String) (row offset col : Nat) : Option (Nat × Nat) := do
  let line ← String.fromUTF8? (text.toByteArray.extract (offset - col) offset)
  return diagnostic row line

theorem decode_string (s : String) : String.fromUTF8? s.toByteArray = some s := by
  simp [String.fromUTF8?, s.isValidUTF8]

theorem slice (cs rest : List Char) :
    (String.ofList (cs ++ rest)).toByteArray.extract
      (octets cs - byteColumn cs) (octets cs) = (String.ofList (current cs)).toByteArray := by
  rw [column_exact, ← sum_octets cs, Nat.add_sub_cancel]
  conv => lhs; arg 1; rw [← split_line cs, String.ofList_append, String.toByteArray_append]
  rw [String.ofList_append, String.toByteArray_append]
  have total : octets (earlier cs) + octets (current cs) =
      ((String.ofList (earlier cs)).toByteArray ++ (String.ofList (current cs)).toByteArray).size :=
    ByteArray.size_append.symm
  rw [total, ByteArray.extract_append_size_left, ByteArray.size_append]
  exact ByteArray.extract_append_eq_right rfl rfl

theorem command_position (cs rest : List Char) :
    cli (String.ofList (cs ++ rest)) (cs.count '\n') (octets cs) (byteColumn cs) =
      some (cs.count '\n' + 1, (current cs).length + 1) := by
  rw [cli, slice, decode_string]
  simp [diagnostic]

def lsp (cs : List Char) :=
  editor (cs.count '\n') (byteColumn cs) (widen (current cs) (byteColumn cs))

theorem editor_position (cs : List Char) :
    lsp cs = (cs.count '\n', units (current cs)) := by
  simp [lsp, editor, column_exact, no_fallback]

theorem as_offset (n : Nat) (fits : n < 2^32) : storeOffset n = n := Nat.mod_eq_of_lt fits

theorem cap (cs rest : List Char) (fits : octets (cs ++ rest) < 2^32) :
    clamp (storeOffset (octets cs)) (octets (cs ++ rest)) = octets cs := by
  have larger : octets cs ≤ octets (cs ++ rest) := by simp [octets]
  rw [as_offset _ (by omega), clamp, Nat.min_eq_left larger]

theorem json_numbers (cs : List Char) (room : octets cs + 1 < 2^32) :
    cs.count '\n' + 1 < 2^32 ∧ (current cs).length + 1 < 2^32 := by
  have count : cs.count '\n' ≤ cs.length := List.count_le_length
  have := bounds cs
  have := bounds (current cs)
  have := sum_octets cs
  omega

/-- At each token boundary both the JSON and editor positions are
derived from the same byte offset. The line index is assumed to count LF
and locate the start of the line. -/
theorem token_location (s : String) (before after : List Source.Piece)
    (ok : Source.scan s.toList = some (before ++ after)) (fits : s.utf8ByteSize + 1 < 2^32) :
    let cs := Source.source before
    let byte := storeOffset (Source.bytes before)
    byte = octets cs ∧ clamp byte s.utf8ByteSize = byte ∧
      cli s (cs.count '\n') byte (byteColumn cs) =
        some (cs.count '\n' + 1, (current cs).length + 1) ∧
      lsp cs = (cs.count '\n', units (current cs)) ∧
      cs.count '\n' + 1 < 2^32 ∧ (current cs).length + 1 < 2^32 := by
  have len := (Source.byte_boundaries s before after ok).2
  have kept := as_offset (Source.bytes before) (by omega)
  have agree : Source.bytes before = octets (Source.source before) := Source.byte_length _
  have text : s = String.ofList (Source.source before ++ Source.source after) := by
    have eq := ((Source.scan_iff _ _).mp ok).1
    simpa [Source.source] using congrArg String.ofList eq
  simp only [kept]
  refine ⟨agree, Nat.min_eq_left (by omega), ?_, editor_position _, json_numbers _ (by omega)⟩
  rw [text, agree]
  exact command_position _ _

theorem offset_roundtrip (cs rest : List Char) (fits : octets cs < 2^32) :
    (narrow (current cs ++ rest) 0 (lsp cs).2).map (octets (earlier cs) + ·) =
      some (octets cs) := by
  have eq := sum_octets cs
  rw [editor_position]
  have h := restore (current cs) rest 0 (by omega)
  simpa [eq] using congrArg (Option.map (octets (earlier cs) + ·)) h

theorem example_columns :
    let cs := "# a\r\nあ🌿é".toList
    byteColumn cs = 10 ∧ lsp cs = (1, 5) ∧
      cli (String.ofList cs) 1 (octets cs) (byteColumn cs) = some (2, 5) := by
  decide

end Emela.Positions
