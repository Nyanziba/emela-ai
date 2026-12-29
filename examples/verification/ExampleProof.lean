import DataProof
import GridProof

namespace ExampleProof
open GridProof DataProof

variable {α ε : Type}

inductive Failure (ε : Type) where
  | grid (issue : GridProof.Error)
  | record (issue : Int × ε)
  | range (issue : DataProof.Problem)

def cut (a : Array α) (h w r : Int) : Except (Failure ε) (List α) :=
  match machineRow h w r with
  | .error e => .error (.grid e)
  | .ok (lo, hi) =>
    match sliceExact a lo hi with
    | .error e => .error (.range e)
    | .ok row => .ok row.toList

-- Model of read_row in examples/src/main.emel, parameterized by the per-record decoder.
def readRow (dec : Reader α ε) (text : Line) (h w r : Int) : Except (Failure ε) (List α) :=
  match machineSize h w with
  | .error e => .error (.grid e)
  | .ok n =>
    match runDecode dec text with
    | .error e => .error (.record e)
    | .ok xs =>
      let actual := narrow xs.toArray.size
      if actual ≠ n then .error (.grid (.storage n actual))
      else cut xs.toArray h w r

theorem shape_first (dec : Reader α ε) (text : Line) (h w r : Int)
    (hh : h ≤ limit) (ww : w ≤ limit) (bad : ¬ Valid h w) :
    readRow dec text h w r = .error (.grid (.shape h w)) := by
  rw [readRow, machine_size_agrees h w hh ww, size_checked, ite_eq_right bad]

theorem first_decoder_error (dec : Reader α ε) (text : Line) (h w r : Int)
    (hh : h ≤ limit) (ww : w ≤ limit) (v : Valid h w) (problem : Int × ε)
    (failed : runDecode dec text = .error problem) :
    readRow dec text h w r = .error (.record problem) := by
  rw [readRow, machine_size_agrees h w hh ww, size_checked, ite_eq_left v, failed]

theorem after_decode (dec : Reader α ε) (text : Line) (h w r : Int)
    (hh : h ≤ limit) (ww : w ≤ limit) (v : Valid h w)
    (xs : List α) (ok : runDecode dec text = .ok xs) (fit : (xs.length : Int) ≤ limit) :
    readRow dec text h w r =
      if (xs.length : Int) ≠ h * w then .error (.grid (.storage (h * w) xs.length))
      else cut xs.toArray h w r := by
  have bound : narrow xs.length = (xs.length : Int) := by
    unfold narrow
    unfold limit at fit
    exact Int.bmod_eq_of_le_mul_two (by omega) (by omega)
  simp only [readRow, machine_size_agrees h w hh ww, size_checked,
    ite_eq_left v, ok, List.size_toArray, bound]

theorem length_before_row (dec : Reader α ε) (text : Line) (h w r : Int)
    (hh : h ≤ limit) (ww : w ≤ limit) (v : Valid h w)
    (xs : List α) (ok : runDecode dec text = .ok xs) (fit : (xs.length : Int) ≤ limit)
    (bad : (xs.length : Int) ≠ h * w) :
    readRow dec text h w r = .error (.grid (.storage (h * w) xs.length)) := by
  rw [after_decode dec text h w r hh ww v xs ok fit, ite_eq_left bad]

theorem row_error (dec : Reader α ε) (text : Line) (h w r : Int)
    (hh : h ≤ limit) (ww : w ≤ limit) (v : Valid h w)
    (xs : List α) (ok : runDecode dec text = .ok xs) (len : (xs.length : Int) = h * w)
    (bad : ¬ (0 ≤ r ∧ r < h)) :
    readRow dec text h w r = .error (.grid (.row r)) := by
  have fit : (xs.length : Int) ≤ limit := len ▸ v.2.2
  simp only [after_decode dec text h w r hh ww v xs ok fit, len, ne_eq, not_true_eq_false,
    ite_false, cut, machine_row_agrees h w r hh ww, row_checked h w r v, ite_eq_right bad]

theorem row_cells (a : Array α) (h w r : Int)
    (hh : h ≤ limit) (ww : w ≤ limit) (v : Valid h w) (hr : 0 ≤ r ∧ r < h)
    (len : (a.size : Int) = h * w) :
    ∃ row : Array α, cut (ε := ε) a h w r = .ok row.toList ∧ (row.size : Int) = w ∧
      ∀ i : Nat, (atCol : i < row.size) → machineGet a h w r i = .ok row[i] := by
  have b := row_bounds h w r v hr
  obtain ⟨row, ok⟩ := (slice_accepts a (r * w) (r * w + w)).mpr (by omega)
  have length := slice_size _ _ _ _ ok
  have width : (row.size : Int) = w := by omega
  refine ⟨row, ?_, width, ?_⟩
  · simp only [cut, machine_row_agrees h w r hh ww, row_checked h w r v, ite_eq_left hr, ok]
  · intro i atCol
    have inside : Inside h w r i := ⟨hr.1, hr.2, by omega, by omega⟩
    have elt := (slice_index _ _ _ _ ok i atCol).2.2.2
    have fit : (a.size : Int) ≤ limit := by omega
    rw [machine_get_agrees a h w r i hh ww fit, GridProof.get, size_checked, ite_eq_left v]
    simp only [ne_eq, len, not_true_eq_false, ite_false, checked_cell, ite_eq_left inside,
      ← elt, Array.getElem?_eq_getElem atCol]

theorem read_row_exact (dec : Reader α ε) (text : Line) (h w r : Int)
    (hh : h ≤ limit) (ww : w ≤ limit) (v : Valid h w) (hr : 0 ≤ r ∧ r < h)
    (xs : List α) (ok : runDecode dec text = .ok xs) (len : (xs.length : Int) = h * w) :
    ∃ row : Array α, readRow dec text h w r = .ok row.toList ∧ (row.size : Int) = w ∧
      ∀ i : Nat, (atCol : i < row.size) → machineGet xs.toArray h w r i = .ok row[i] := by
  have fit : (xs.length : Int) ≤ limit := len ▸ v.2.2
  rw [after_decode dec text h w r hh ww v xs ok fit, ite_eq_right (fun (bad : (xs.length : Int) ≠ h * w) => bad len)]
  exact row_cells xs.toArray h w r hh ww v hr (by simpa)

theorem encoded_row (enc : α → Line) (dec : Reader α ε) (xs : List α)
    (clean : ∀ x ∈ xs, '\n' ∉ enc x) (inverse : ∀ x ∈ xs, dec (enc x) = .ok x)
    (h w r : Int) (hh : h ≤ limit) (ww : w ≤ limit) (v : Valid h w)
    (hr : 0 ≤ r ∧ r < h) (len : (xs.length : Int) = h * w) :
    ∃ row : Array α, readRow dec (runRender enc xs) h w r = .ok row.toList ∧
      (row.size : Int) = w ∧
      ∀ i : Nat, (atCol : i < row.size) → machineGet xs.toArray h w r i = .ok row[i] := by
  have fit : (xs.length : Int) ≤ maxInt := len ▸ v.2.2
  exact read_row_exact dec _ h w r hh ww v hr xs (codec_run_roundtrip enc dec xs clean inverse fit).1 len

theorem first_bad_line (dec : Reader α ε) (text : Line) (h w r : Int)
    (hh : h ≤ limit) (ww : w ≤ limit) (v : Valid h w)
    (pre post : List Line) (s : Line) (e : ε)
    (split : records (splitLF text) = pre ++ s :: post)
    (before : ∀ line ∈ pre, ∃ x, dec line = .ok x) (bad : dec s = .error e)
    (fit : ((records (splitLF text)).length : Int) ≤ maxInt) :
    readRow dec text h w r = .error (.record (1 + (pre.length : Int), e)) := by
  apply first_decoder_error dec text h w r hh ww v
  rw [decode_run_agrees dec text fit, ← lines_in_order,
      lines_first_error dec text pre post s e split before bad]
  simp [signedLine]

theorem encoded_batches (enc : α → Line) (dec : Reader α ε) (xs : List α)
    (clean : ∀ x ∈ xs, '\n' ∉ enc x) (inverse : ∀ x ∈ xs, dec (enc x) = .ok x)
    (h w r b : Int) (hh : h ≤ limit) (ww : w ≤ limit) (v : Valid h w)
    (hr : 0 ≤ r ∧ r < h) (len : (xs.length : Int) = h * w)
    (pos : 0 < b) (cap : b ≤ maxInt) :
    ∃ row batches frames,
      readRow dec (runRender enc xs) h w r = .ok row ∧
      chunks row b = .ok batches ∧ batches.flatten = row ∧
      windows row b = .ok frames ∧ frames.length = w.toNat + 1 - b.toNat := by
  obtain ⟨row, read, width, _⟩ := encoded_row enc dec xs clean inverse h w r hh ww v hr len
  obtain ⟨batches, run, joined⟩ := chunks_join row.toList b pos
  refine ⟨row.toList, batches, _, read, run, joined, windows_correct _ _ pos cap, ?_⟩
  simp only [List.length_map, List.length_range, Array.length_toList]
  omega

theorem axes_matter :
    machineGet #[50, 51, 52, 53] 2 2 0 1 = .ok 51 ∧
    machineGet #[50, 51, 52, 53] 2 2 1 0 = .ok 52 :=
  ⟨rfl, rfl⟩

-- A diagonal sample cannot distinguish x from y. Off the diagonal, even
-- a swapped call which stays in bounds has a different linear index.
theorem xy_swap_iff (h w x y : Int) (hh : h ≤ limit) (ww : w ≤ limit)
    (v : Valid h w) (p : Inside h w y x) :
    machineOffset h w y x = machineOffset h w x y ↔ x = y := by
  constructor
  · intro eq
    rw [machine_offset_agrees _ _ _ _ hh ww, machine_offset_agrees _ _ _ _ hh ww,
        (position_offset _ _ _ _ v p).1] at eq
    have q := ((offset_accepts h w x y).mp ⟨_, eq.symm⟩).2
    obtain ⟨swapped, back⟩ := position_offset _ _ _ _ v q
    rw [swapped] at eq
    have same := (position_offset _ _ _ _ v p).2
    rw [Except.ok.inj eq, back] at same
    exact congrArg Prod.fst (Except.ok.inj same)
  · intro eq
    rw [eq]

-- Compare only points valid for both shapes. A zero row masks a width error.
theorem shape_swap_iff (h w x y : Int) (hh : h ≤ limit) (ww : w ≤ limit)
    (v : Valid h w) (p : Inside h w y x) (q : Inside w h y x) :
    machineOffset h w y x = machineOffset w h y x ↔ y = 0 ∨ h = w := by
  have vt : Valid w h := ⟨v.2.1, v.1, by rw [Int.mul_comm]; exact v.2.2⟩
  rw [machine_offset_agrees _ _ _ _ hh ww, machine_offset_agrees _ _ _ _ ww hh,
      (position_offset _ _ _ _ v p).1, (position_offset _ _ _ _ vt q).1]
  constructor
  · intro eq
    by_cases zy : y = 0
    · exact .inl zy
    · have lin := Except.ok.inj eq
      exact .inr (Int.eq_of_mul_eq_mul_left zy (by omega))
  · rintro (rfl | rfl) <;> simp

theorem machine_transpose_twice (h w i : Int) (hh : h ≤ limit) (ww : w ≤ limit)
    (v : Valid h w) (p : Linear h w i) :
    ∃ j, machineTranspose h w i = .ok j ∧ Linear w h j ∧ machineTranspose w h j = .ok i := by
  simp only [machine_transpose_agrees _ _ _ hh ww, machine_transpose_agrees _ _ _ ww hh]
  exact transpose_involution h w i v p

-- A correct transpose can keep a linear index unchanged even off the diagonal.
theorem transpose_fixed_iff (h w r c : Int) (hh : h ≤ limit) (ww : w ≤ limit)
    (v : Valid h w) (p : Inside h w r c) :
    machineTranspose h w (r * w + c) = .ok (r * w + c) ↔ r * (w - 1) = c * (h - 1) := by
  rw [machine_transpose_agrees _ _ _ hh ww, transposeIndex, (position_offset _ _ _ _ v p).2]
  simp only [Except.ok.injEq, Int.mul_sub, Int.mul_one]
  omega

theorem last_cell_fixed (h w : Int) (hh : h ≤ limit) (ww : w ≤ limit)
    (v : Valid h w) (ph : 0 < h) (pw : 0 < w) :
    machineTranspose h w (h * w - 1) = .ok (h * w - 1) := by
  have p : Inside h w (h - 1) (w - 1) := by unfold Inside; omega
  have e : (h - 1) * w + (w - 1) = h * w - 1 := by rw [Int.sub_mul, Int.one_mul]; omega
  rw [← e, transpose_fixed_iff h w _ _ hh ww v p, Int.mul_comm]

-- Comparing the returned coordinate pairs is a different observation.
theorem transpose_pair_iff (h w r c : Int) (hh : h ≤ limit) (ww : w ≤ limit)
    (v : Valid h w) (p : Inside h w r c) :
    ∃ j, machineTranspose h w (r * w + c) = .ok j ∧ machinePosition w h j = .ok (c, r) ∧
      (machinePosition h w (r * w + c) = machinePosition w h j ↔ r = c) := by
  have vt : Valid w h := ⟨v.2.1, v.1, by rw [Int.mul_comm]; exact v.2.2⟩
  have q : Inside w h c r := ⟨p.2.2.1, p.2.2.2, p.1, p.2.1⟩
  refine ⟨c * h + r, ?_, ?_, ?_⟩
  · simp only [machine_transpose_agrees _ _ _ hh ww, transposeIndex, (position_offset _ _ _ _ v p).2]
  · rw [machine_position_agrees _ _ _ ww hh, (position_offset _ _ _ _ vt q).2]
  · rw [machine_position_agrees _ _ _ hh ww, machine_position_agrees _ _ _ ww hh,
      (position_offset _ _ _ _ v p).2, (position_offset _ _ _ _ vt q).2]
    exact ⟨fun eq => congrArg Prod.fst (Except.ok.inj eq), fun eq => by rw [eq]⟩

-- The CLI tests these two branches on a 2 by 3 image, row 1 and column 0.
theorem probe_distinguishes :
    machineOffset 2 3 1 0 = .ok 3 ∧ machineOffset 3 2 1 0 = .ok 2 ∧
    machineTranspose 2 3 3 = .ok 1 ∧ machineTranspose 3 2 1 = .ok 3 ∧
    machinePosition 2 3 3 = .ok (1, 0) ∧ machinePosition 3 2 1 = .ok (0, 1) :=
  ⟨rfl, rfl, rfl, rfl, rfl, rfl⟩

-- Even two legal one-element lists need different partitions for any such n.
theorem cuts_need_positions (n : Int) (large : 3 ≤ n)
    (f : Nat → Except Problem (List Span)) :
    ¬ ∀ xs : List Int, splitAtCuts n xs = f xs.length := by
  intro same
  obtain ⟨spans, one, _⟩ := cuts_total n [1] (by omega)
  have two : splitAtCuts n [2] = .ok spans := by
    rw [same [2], ← one, same [1]]
    rfl
  have hit : 1 ∈ spans.map Prod.snd :=
    (cuts_endpoints n 1 [1] spans one (by omega)).mpr (by simp)
  have impossible := (cuts_endpoints n 1 [2] spans two (by omega)).mp hit
  simp at impossible

-- An example can pass for both position-based and fixed-width partitioning.
theorem cut_example_ambiguous :
    splitAtCuts 9 [6, 3, 6] = .ok [(0, 3), (3, 6), (6, 9)] ∧
    chunkRanges 9 ([6, 3, 6] : List Int).length = .ok [(0, 3), (3, 6), (6, 9)] := by
  refine ⟨?_, rfl⟩
  rw [splitAtCuts, sortedCuts, List.mergeSort]
  simp [badCutLength, splitCutsLoop, cutTail, cutInterior]

-- One small input separates three interval calls and their three count alternatives.
theorem cut_probe_distinguishes :
    splitAtCuts 3 [2] = .ok [(0, 2), (2, 3)] ∧
    chunkRanges 3 ([2] : List Int).length = .ok [(0, 1), (1, 2), (2, 3)] ∧
    chunkRanges ([2] : List Int).length 3 = .ok [(0, 1)] ∧
    chunks ([2] : List Int) 3 = .ok [[2]] ∧
    windows ([2] : List Int) 3 = .ok [] := by
  refine ⟨?_, rfl, rfl, ?_, rfl⟩
  · rw [splitAtCuts, sortedCuts, List.mergeSort_singleton]
    rfl
  · simp [chunks, chunksRev, badSize]

-- The candidate family is finite. The predicate only sees the supplied example.
def chooseUnique (candidates : List α) (passes : α → Bool) : Option α :=
  match candidates.filter passes with
  | [x] => some x
  | _ => none

theorem choose_iff (xs : List α) (passes : α → Bool) (x : α) :
    chooseUnique xs passes = some x ↔ xs.filter passes = [x] := by
  unfold chooseUnique
  cases xs.filter passes with
  | nil => simp
  | cons y ys => cases ys <;> simp

-- No examples can establish that the intended expression is in the family.
theorem choose_intended {xs : List α} {passes : α → Bool} {x wanted : α}
    (chosen : chooseUnique xs passes = some x)
    (inFamily : wanted ∈ xs) (fits : passes wanted = true) : x = wanted := by
  have kept := List.mem_filter.mpr ⟨inFamily, fits⟩
  rw [(choose_iff _ _ _).mp chosen] at kept
  exact (List.mem_singleton.mp kept).symm

theorem choose_abstains {xs : List α} {passes : α → Bool} {x y : α}
    (different : x ≠ y) (hx : x ∈ xs) (hy : y ∈ xs)
    (px : passes x = true) (py : passes y = true) : chooseUnique xs passes = none := by
  cases h : chooseUnique xs passes with
  | none => rfl
  | some z =>
    exact False.elim (different ((choose_intended h hx px).symm.trans (choose_intended h hy py)))

-- For one generation attempt per unresolved task, every unique choice saves one call.
theorem calls_saved (decisions : List (Option α)) :
    (decisions.filter Option.isNone).length + (decisions.filter Option.isSome).length =
      decisions.length := by
  induction decisions with
  | nil => rfl
  | cons x xs ih => cases x <;> simp <;> omega

end ExampleProof
