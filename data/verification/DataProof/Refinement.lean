import DataProof.Operations

namespace DataProof
variable {α κ ε : Type} [DecidableEq κ]

-- Observations of absent keys use 0 or []. No map traversal order is assumed.
theorem count_run_exact (f : α → Except ε κ) (key : α → κ) (xs : List α) (k : κ)
    (ok : ∀ x ∈ xs, f x = .ok (key x))
    (fit : ((xs.filter (sameKey key k)).length : Int) ≤ maxInt) :
    runCountBy f xs k = .ok ((xs.filter (sameKey key k)).length : Int) := by
  rw [runCountBy, selector_success _ _ _ _ key ok]
  change Except.ok (xs.foldl (addCount key) (fun _ => 0) k) = _
  rw [count_fold key xs k _ (by simp) (by simpa), Int.zero_add]

theorem counts_run_exact [DecidableEq α] (xs : List α) (x : α)
    (fit : ((xs.filter (sameKey id x)).length : Int) ≤ maxInt) :
    runCounts xs x = .ok ((xs.filter (sameKey id x)).length : Int) :=
  count_run_exact (ε := Empty) (fun y => .ok y) id xs x (by intros; rfl) fit

theorem group_run_exact (f : α → Except ε κ) (key : α → κ) (xs : List α) (k : κ)
    (ok : ∀ x ∈ xs, f x = .ok (key x)) :
    runGroupBy f xs k = .ok (xs.filter (sameKey key k)) := by
  rw [runGroupBy, selector_success _ _ _ _ key ok, ← group_by_in_order]
  rfl

theorem unique_run_agrees (f : α → Except ε κ) (key : α → κ) (xs : List α)
    (ok : ∀ x ∈ xs, f x = .ok (key x)) :
    runUniqueBy f xs = .ok (uniqueBy key xs) := by
  rw [runUniqueBy, selector_success _ _ _ _ key ok]
  rfl

theorem unique_identity_agrees [DecidableEq α] (xs : List α) :
    runUnique xs = .ok (uniqueBy id xs) :=
  unique_run_agrees (ε := Empty) (fun y => .ok y) id xs (by intros; rfl)

theorem selectors_first_failure (f : α → Except ε κ) (k : κ)
    (pre post : List α) (x : α) (e : ε)
    (before : ∀ y ∈ pre, ∃ v, f y = .ok v) (bad : f x = .error e) :
    runCountBy f (pre ++ x :: post) k = .error e ∧
    runGroupBy f (pre ++ x :: post) k = .error e ∧
    runUniqueBy f (pre ++ x :: post) = .error e := by
  rw [runCountBy, runGroupBy, runUniqueBy,
    selector_stops f _ _ pre post x e before bad,
    selector_stops f _ _ pre post x e before bad,
    selector_stops f _ _ pre post x e before bad]
  exact ⟨rfl, rfl, rfl⟩

theorem read_run_agrees (dec : Reader α ε) (ss : List Line) (n : Int) (acc : List α) :
    runRead dec n acc ss = machineRead dec n acc ss := by
  induction ss generalizing n acc with
  | nil => rfl
  | cons s ss ih =>
    rw [runRead, machineRead]
    split
    · rfl
    · cases dec s with
      | error e => rfl
      | ok x => exact ih _ _

theorem parse_run_agrees (dec : Reader α ε) (text : Line)
    (fit : ((records (splitLF text)).length : Int) ≤ maxInt) :
    runParse dec text = signedLine (parseAt dec 1 (records (splitLF text))) := by
  rw [runParse, read_run_agrees, machine_lines_agree dec text fit, lines_in_order]

theorem decode_run_agrees (dec : Reader α ε) (text : Line)
    (fit : ((records (splitLF text)).length : Int) ≤ maxInt) :
    runDecode dec text = signedLine (parseAt dec 1 (records (splitLF text))) := by
  rw [runDecode, read_run_agrees, machine_lines_agree dec text fit, lines_in_order]

theorem render_run_records (enc : α → Line) (xs : List α) (clean : ∀ x ∈ xs, '\n' ∉ enc x) :
    records (splitLF (runRender enc xs)) = xs.map enc :=
  render_records enc xs clean

theorem codec_run_roundtrip (enc : α → Line) (dec : Reader α ε) (xs : List α)
    (clean : ∀ x ∈ xs, '\n' ∉ enc x) (ok : ∀ x ∈ xs, dec (enc x) = .ok x)
    (fit : (xs.length : Int) ≤ maxInt) :
    runDecode dec (runRender enc xs) = .ok xs ∧ runParse dec (runRender enc xs) = .ok xs := by
  have bound : ((records (splitLF (runRender enc xs))).length : Int) ≤ maxInt := by
    rw [render_run_records enc xs clean, List.length_map]
    exact fit
  rw [decode_run_agrees dec _ bound, parse_run_agrees dec _ bound,
    render_run_records enc xs clean, parse_encoded enc dec xs ok]
  exact ⟨rfl, rfl⟩

end DataProof
