import DataProof.Across

namespace DataProof

/-- A contiguous partition of `[start, n)` into non-empty half-open spans. -/
def Partition (n : Int) : Int → List Span → Prop
  | start, [] => start = n
  | start, (a, b) :: rest => a = start ∧ a < b ∧ b ≤ n ∧ Partition n b rest

def checkRangesLoop (ranges : List Span) (expected index n : Int) : Except Problem Unit :=
  match ranges with
  | [] =>
    if rangeTailShort expected n then .error (.rangeGap index expected n)
    else .ok ()
  | (lo, hi) :: rest =>
    if !validRange lo hi n then .error (.invalidRange lo hi n)
    else if rangeEmpty lo hi then .error (.emptyRange index lo)
    else if rangeGap expected lo then .error (.rangeGap index expected lo)
    else if rangeOverlap lo expected then .error (.rangeOverlap index expected lo)
    else checkRangesLoop rest hi (nextIndex index) n

def checkRanges (ranges : List Span) (n : Int) : Except Problem Unit :=
  if badCheckLength n then .error (.invalidLength n)
  else checkRangesLoop ranges 0 0 n

private theorem nextIndex_exact (index : Int) (lo : 0 ≤ index) (hi : index < maxInt) :
    nextIndex index = index + 1 := by
  unfold nextIndex
  apply wrap_exact <;> omega

private theorem checkRangesLoop_accepts (ranges : List Span) (expected index n : Int)
    (ge : 0 ≤ expected) (le : expected ≤ n) :
    checkRangesLoop ranges expected index n = .ok () ↔ Partition n expected ranges := by
  induction ranges generalizing expected index with
  | nil =>
    simp only [checkRangesLoop, rangeTailShort, Partition, decide_eq_true_eq]
    split <;> constructor <;> intro h
    · contradiction
    · omega
    · omega
    · rfl
  | cons ab rest ih =>
    obtain ⟨lo, hi⟩ := ab
    simp only [checkRangesLoop, validRange, rangeEmpty, rangeGap, rangeOverlap, Partition,
      Bool.not_eq_eq_eq_not, Bool.not_true, decide_eq_false_iff_not, decide_eq_true_eq]
    split
    · rename_i bad
      constructor
      · intro h; contradiction
      · rintro ⟨rfl, lt, bound, _⟩; exact False.elim (bad ⟨ge, by omega, bound⟩)
    · split
      · rename_i eq
        constructor
        · intro h; contradiction
        · rintro ⟨_, lt, _, _⟩; omega
      · split
        · rename_i gap
          constructor
          · intro h; contradiction
          · rintro ⟨rfl, _, _, _⟩; omega
        · split
          · rename_i ov
            constructor
            · intro h; contradiction
            · rintro ⟨rfl, _, _, _⟩; omega
          · rename_i okv ne ng nov
            have hok : 0 ≤ lo ∧ lo ≤ hi ∧ hi ≤ n := Classical.not_not.mp okv
            have hlo : lo = expected := by omega
            have hlt : lo < hi := by omega
            rw [ih hi (nextIndex index) (by omega) hok.2.2]
            constructor
            · intro part; exact ⟨hlo, hlt, hok.2.2, part⟩
            · rintro ⟨_, _, _, part⟩; exact part

theorem check_ranges_accepts (ranges : List Span) (n : Int) :
    checkRanges ranges n = .ok () ↔ 0 ≤ n ∧ Partition n 0 ranges := by
  simp only [checkRanges, badCheckLength, decide_eq_true_eq]
  split
  · rename_i neg
    constructor
    · intro h; contradiction
    · rintro ⟨ge, _⟩; omega
  · rename_i nonneg
    have ge : 0 ≤ n := by omega
    rw [checkRangesLoop_accepts ranges 0 0 n (by omega) ge]
    exact ⟨fun h => ⟨ge, h⟩, fun ⟨_, h⟩ => h⟩

private theorem partition_hits (n start i : Int) (xs : List Span)
    (part : Partition n start xs) :
    hits i xs = if start ≤ i ∧ i < n then 1 else 0 := by
  induction xs generalizing start with
  | nil =>
    have h : start = n := part
    simp [hits, h]
  | cons ab rest ih =>
    obtain ⟨a, b⟩ := ab
    obtain ⟨rfl, left, right, tail⟩ := part
    specialize ih b tail
    unfold hits at *
    rw [List.filter_cons]
    simp only [decide_eq_true_eq]
    split at ih <;> split <;> (try simp only [List.length_cons]) <;> split <;> omega

theorem check_ranges_cover_once (ranges : List Span) (n i : Int)
    (ok : checkRanges ranges n = .ok ()) :
    hits i ranges = if 0 ≤ i ∧ i < n then 1 else 0 := by
  obtain ⟨_, part⟩ := (check_ranges_accepts ranges n).mp ok
  exact partition_hits n 0 i ranges part

private theorem partition_read_spans {α : Type} (xs : Array α) (start : Int) (ranges : List Span)
    (first : 0 ≤ start) (part : Partition xs.size start ranges) :
    ∃ rows, readSpans xs ranges = .ok rows ∧ rows.flatten = xs.toList.drop start.toNat := by
  induction ranges generalizing start with
  | nil =>
    have endAt : start = xs.size := part
    refine ⟨[], rfl, ?_⟩
    simp [endAt]
  | cons ab tail ih =>
    obtain ⟨lo, hi⟩ := ab
    obtain ⟨rfl, step, bound, more⟩ := part
    obtain ⟨rows, run, rest⟩ := ih hi (by omega) more
    have valid : validRange lo hi xs.size = true := by
      simp only [validRange, decide_eq_true_eq]
      omega
    refine ⟨(xs.extract lo.toNat hi.toNat).toList :: rows, ?_, ?_⟩
    · rw [readSpans, run, sliceExact, ite_eq_left valid]
      rfl
    · rw [List.flatten_cons, rest, Array.toList_extract, List.extract_eq_take_drop]
      have hdrop : xs.toList.drop hi.toNat = (xs.toList.drop lo.toNat).drop (hi.toNat - lo.toNat) := by
        rw [List.drop_drop, show lo.toNat + (hi.toNat - lo.toNat) = hi.toNat by omega]
      rw [hdrop, List.take_append_drop]

theorem check_ranges_read_spans {α : Type} (xs : Array α) (ranges : List Span)
    (ok : checkRanges ranges xs.size = .ok ()) :
    ∃ rows, readSpans xs ranges = .ok rows ∧ rows.flatten = xs.toList := by
  obtain ⟨_, part⟩ := (check_ranges_accepts ranges xs.size).mp ok
  obtain ⟨rows, run, flat⟩ := partition_read_spans xs 0 ranges (by omega) part
  simpa using ⟨rows, run, flat⟩

private theorem tiling_partition (n size start : Int) (xs : List Span)
    (tiles : Tiling n size start xs) : Partition n start xs := by
  induction xs generalizing start with
  | nil => exact tiles
  | cons ab rest ih =>
    obtain ⟨a, b⟩ := ab
    obtain ⟨rfl, lt, stop, tail⟩ := tiles
    exact ⟨rfl, lt, by omega, ih b tail⟩

theorem chunk_ranges_pass_check (n size : Int) (spans : List Span)
    (lo : 0 ≤ n) (cap : n ≤ maxInt) (pos : 0 < size)
    (ok : chunkRanges n size = .ok spans) :
    checkRanges spans n = .ok () := by
  obtain ⟨spans', run, tiles⟩ := ranges_correct n size lo cap pos
  rw [ok] at run
  cases run
  exact (check_ranges_accepts spans n).mpr ⟨lo, tiling_partition n size 0 spans tiles⟩

theorem check_ranges_bad_length (ranges : List Span) (n : Int) (neg : n < 0) :
    checkRanges ranges n = .error (.invalidLength n) := by
  simp [checkRanges, badCheckLength, neg]

private theorem checkRangesLoop_invalid_range (ranges : List Span) (expected index n a b m : Int)
    (err : checkRangesLoop ranges expected index n = .error (.invalidRange a b m)) :
    m = n ∧ (a, b) ∈ ranges ∧ ¬(0 ≤ a ∧ a ≤ b ∧ b ≤ n) := by
  induction ranges generalizing expected index with
  | nil =>
    simp only [checkRangesLoop] at err
    split at err <;> cases err
  | cons ab rest ih =>
    obtain ⟨lo, hi⟩ := ab
    simp only [checkRangesLoop, validRange, rangeEmpty, rangeGap, rangeOverlap,
      Bool.not_eq_eq_eq_not, Bool.not_true, decide_eq_false_iff_not, decide_eq_true_eq] at err
    split at err
    · rename_i bad
      cases err
      exact ⟨rfl, List.mem_cons_self, bad⟩
    · split at err
      · cases err
      · split at err
        · cases err
        · split at err
          · cases err
          · obtain ⟨hm, hmem, hbad⟩ := ih hi (nextIndex index) err
            exact ⟨hm, List.mem_cons_of_mem _ hmem, hbad⟩

theorem check_ranges_invalid_range (ranges : List Span) (n a b m : Int)
    (err : checkRanges ranges n = .error (.invalidRange a b m)) :
    0 ≤ n ∧ m = n ∧ (a, b) ∈ ranges ∧ ¬(0 ≤ a ∧ a ≤ b ∧ b ≤ n) := by
  simp only [checkRanges, badCheckLength, decide_eq_true_eq] at err
  split at err
  · cases err
  · rename_i nonneg
    obtain ⟨hm, hmem, hbad⟩ := checkRangesLoop_invalid_range ranges 0 0 n a b m err
    exact ⟨by omega, hm, hmem, hbad⟩

private theorem checkRangesLoop_empty_range (ranges : List Span) (expected index n idx pos : Int)
    (ge : 0 ≤ expected) (le : expected ≤ n) (cap : n ≤ maxInt)
    (idxGe : 0 ≤ index) (idxLe : index ≤ expected)
    (err : checkRangesLoop ranges expected index n = .error (.emptyRange idx pos)) :
    index ≤ idx ∧ ranges[(idx - index).toNat]? = some (pos, pos) ∧ 0 ≤ pos ∧ pos ≤ n := by
  induction ranges generalizing expected index with
  | nil =>
    simp only [checkRangesLoop] at err
    split at err <;> cases err
  | cons ab rest ih =>
    obtain ⟨lo, hi⟩ := ab
    simp only [checkRangesLoop, validRange, rangeEmpty, rangeGap, rangeOverlap,
      Bool.not_eq_eq_eq_not, Bool.not_true, decide_eq_false_iff_not, decide_eq_true_eq] at err
    split at err
    · cases err
    · split at err
      · rename_i okv eq
        cases err
        have hok : 0 ≤ pos ∧ pos ≤ hi ∧ hi ≤ n := Classical.not_not.mp okv
        refine ⟨by omega, ?_, hok.1, by omega⟩
        simp [eq]
      · split at err
        · cases err
        · split at err
          · cases err
          · rename_i okv ne ng nov
            have hok : 0 ≤ lo ∧ lo ≤ hi ∧ hi ≤ n := Classical.not_not.mp okv
            have hlt : expected < hi := by omega
            have hnext : nextIndex index = index + 1 := nextIndex_exact index idxGe (by omega)
            rw [hnext] at err
            obtain ⟨hle, hget, hlo, hhi⟩ :=
              ih hi (index + 1) (by omega) hok.2.2 (by omega) (by omega) err
            refine ⟨by omega, ?_, hlo, hhi⟩
            have hsub : (idx - index).toNat = (idx - (index + 1)).toNat + 1 := by omega
            rw [hsub]
            exact hget

theorem check_ranges_empty_range (ranges : List Span) (n idx pos : Int)
    (cap : n ≤ maxInt)
    (err : checkRanges ranges n = .error (.emptyRange idx pos)) :
    0 ≤ n ∧ 0 ≤ idx ∧ ranges[idx.toNat]? = some (pos, pos) ∧ 0 ≤ pos ∧ pos ≤ n := by
  simp only [checkRanges, badCheckLength, decide_eq_true_eq] at err
  split at err
  · cases err
  · rename_i nonneg
    have hge : 0 ≤ n := by omega
    obtain ⟨hle, hget, hlo, hhi⟩ :=
      checkRangesLoop_empty_range ranges 0 0 n idx pos (by omega) hge cap (by omega) (by omega) err
    simp only [Int.sub_zero] at hget
    exact ⟨hge, hle, hget, hlo, hhi⟩

private theorem checkRangesLoop_gap (ranges : List Span) (expected index n idx lo hi : Int)
    (ge : 0 ≤ expected) (le : expected ≤ n) (cap : n ≤ maxInt)
    (idxGe : 0 ≤ index) (idxLe : index ≤ expected)
    (err : checkRangesLoop ranges expected index n = .error (.rangeGap idx lo hi)) :
    index ≤ idx ∧ expected ≤ lo ∧ lo < hi ∧ hi ≤ n ∧
    ((idx - index).toNat = ranges.length → hi = n ∧ ∀ j, lo ≤ j ∧ j < hi → hits j ranges = 0) := by
  induction ranges generalizing expected index with
  | nil =>
    simp only [checkRangesLoop, rangeTailShort, decide_eq_true_eq] at err
    split at err
    · rename_i short
      cases err
      exact ⟨by omega, by omega, short, by omega, fun _ => ⟨rfl, fun _ _ => rfl⟩⟩
    · cases err
  | cons ab rest ih =>
    obtain ⟨a, b⟩ := ab
    simp only [checkRangesLoop, validRange, rangeEmpty, rangeGap, rangeOverlap,
      Bool.not_eq_eq_eq_not, Bool.not_true, decide_eq_false_iff_not, decide_eq_true_eq] at err
    split at err
    · cases err
    · split at err
      · cases err
      · split at err
        · rename_i okv _ gap
          cases err
          have hok : 0 ≤ hi ∧ hi ≤ b ∧ b ≤ n := Classical.not_not.mp okv
          refine ⟨by omega, by omega, gap, by omega, ?_⟩
          intro hlen
          simp at hlen
        · split at err
          · cases err
          · rename_i okv ne ng nov
            have hok : 0 ≤ a ∧ a ≤ b ∧ b ≤ n := Classical.not_not.mp okv
            have hlt : expected < b := by omega
            have hnext : nextIndex index = index + 1 := nextIndex_exact index idxGe (by omega)
            rw [hnext] at err
            obtain ⟨hle, hlo, hltlh, hhi, htail⟩ :=
              ih b (index + 1) (by omega) hok.2.2 (by omega) (by omega) err
            refine ⟨by omega, by omega, hltlh, hhi, ?_⟩
            intro hlen
            have hsub : (idx - (index + 1)).toNat = rest.length := by
              simp only [List.length_cons] at hlen
              omega
            obtain ⟨heqn, hzero⟩ := htail hsub
            refine ⟨heqn, fun j hj => ?_⟩
            have hjzero := hzero j hj
            unfold hits at hjzero ⊢
            rw [List.filter_cons]
            have hmiss : decide (a ≤ j ∧ j < b) = false := by
              simp only [decide_eq_false_iff_not]
              omega
            rw [hmiss]
            exact hjzero

theorem check_ranges_gap (ranges : List Span) (n idx lo hi : Int)
    (cap : n ≤ maxInt)
    (err : checkRanges ranges n = .error (.rangeGap idx lo hi)) :
    0 ≤ n ∧ 0 ≤ idx ∧ 0 ≤ lo ∧ lo < hi ∧ hi ≤ n ∧ ¬Partition n 0 ranges ∧
    (idx.toNat = ranges.length → hi = n ∧ ∀ j, lo ≤ j ∧ j < hi → hits j ranges = 0) := by
  have notPart : ¬Partition n 0 ranges := by
    intro part
    simp only [checkRanges, badCheckLength, decide_eq_true_eq] at err
    split at err
    · cases err
    · rename_i nonneg
      have hok : checkRanges ranges n = .ok () :=
        (check_ranges_accepts ranges n).mpr ⟨by omega, part⟩
      simp only [checkRanges, badCheckLength, decide_eq_true_eq, nonneg, ↓reduceIte] at hok
      rw [hok] at err
      cases err
  simp only [checkRanges, badCheckLength, decide_eq_true_eq] at err
  split at err
  · cases err
  · rename_i nonneg
    have hge : 0 ≤ n := by omega
    obtain ⟨hle, hlo, hlt, hhi, htail⟩ :=
      checkRangesLoop_gap ranges 0 0 n idx lo hi (by omega) hge cap (by omega) (by omega) err
    simp only [Int.sub_zero] at htail
    exact ⟨hge, hle, hlo, hlt, hhi, notPart, htail⟩

private theorem checkRangesLoop_overlap (ranges : List Span) (expected index n idx exp lo : Int)
    (ge : 0 ≤ expected) (le : expected ≤ n) (cap : n ≤ maxInt)
    (idxGe : 0 ≤ index) (idxLe : index ≤ expected)
    (err : checkRangesLoop ranges expected index n = .error (.rangeOverlap idx exp lo)) :
    index ≤ idx ∧ 0 ≤ lo ∧ lo < exp ∧ exp ≤ n ∧
    ((lo < expected ∧ 1 ≤ hits lo ranges) ∨ 2 ≤ hits lo ranges) := by
  induction ranges generalizing expected index with
  | nil =>
    simp only [checkRangesLoop] at err
    split at err <;> cases err
  | cons ab rest ih =>
    obtain ⟨a, b⟩ := ab
    simp only [checkRangesLoop, validRange, rangeEmpty, rangeGap, rangeOverlap,
      Bool.not_eq_eq_eq_not, Bool.not_true, decide_eq_false_iff_not, decide_eq_true_eq] at err
    split at err
    · cases err
    · split at err
      · cases err
      · split at err
        · cases err
        · split at err
          · rename_i okv ne _ ov
            cases err
            have hok : 0 ≤ lo ∧ lo ≤ b ∧ b ≤ n := Classical.not_not.mp okv
            refine ⟨by omega, hok.1, ov, le, Or.inl ⟨ov, ?_⟩⟩
            unfold hits
            rw [List.filter_cons]
            have hhit : decide (lo ≤ lo ∧ lo < b) = true := by
              simp only [decide_eq_true_eq]
              omega
            simp only [hhit, ↓reduceIte, List.length_cons]
            omega
          · rename_i okv ne ng nov
            have hok : 0 ≤ a ∧ a ≤ b ∧ b ≤ n := Classical.not_not.mp okv
            have ha : a = expected := by omega
            have hlt : expected < b := by omega
            have hnext : nextIndex index = index + 1 := nextIndex_exact index idxGe (by omega)
            rw [hnext] at err
            obtain ⟨hle, hlo, hltle, hhi, hdisj⟩ :=
              ih b (index + 1) (by omega) hok.2.2 (by omega) (by omega) err
            refine ⟨by omega, hlo, hltle, hhi, ?_⟩
            unfold hits at hdisj ⊢
            rw [List.filter_cons]
            rcases hdisj with ⟨hlo_lt_b, hone⟩ | htwo
            · by_cases hcase : expected ≤ lo
              · right
                have hhit : decide (a ≤ lo ∧ lo < b) = true := by
                  simp only [decide_eq_true_eq]
                  omega
                simp only [hhit, ↓reduceIte, List.length_cons]
                omega
              · left
                refine ⟨by omega, ?_⟩
                split <;> simp_all <;> omega
            · right
              split <;> simp_all <;> omega

theorem check_ranges_overlap (ranges : List Span) (n idx exp lo : Int)
    (cap : n ≤ maxInt)
    (err : checkRanges ranges n = .error (.rangeOverlap idx exp lo)) :
    0 ≤ n ∧ 0 ≤ idx ∧ 0 ≤ lo ∧ lo < exp ∧ exp ≤ n ∧ 2 ≤ hits lo ranges := by
  simp only [checkRanges, badCheckLength, decide_eq_true_eq] at err
  split at err
  · cases err
  · rename_i nonneg
    have hge : 0 ≤ n := by omega
    obtain ⟨hle, hlo, hlt, hhi, hdisj⟩ :=
      checkRangesLoop_overlap ranges 0 0 n idx exp lo (by omega) hge cap (by omega) (by omega) err
    have htwo : 2 ≤ hits lo ranges := by
      rcases hdisj with ⟨hneg, _⟩ | htwo
      · omega
      · exact htwo
    exact ⟨hge, hle, hlo, hlt, hhi, htwo⟩

def Chain : Int → List Span → Int → Prop
  | s, [], e => s = e
  | s, (a, b) :: r, e => a = s ∧ a < b ∧ Chain b r e

def Fault (n i stop : Int) (post : List Span) : Problem → Prop
  | .invalidRange a b m => m = n ∧ ∃ r, post = (a, b) :: r ∧ ¬(0 ≤ a ∧ a ≤ b ∧ b ≤ n)
  | .emptyRange k p => k = i ∧ ∃ r, post = (p, p) :: r ∧ 0 ≤ p ∧ p ≤ n
  | .rangeGap k lo hi => k = i ∧ lo = stop ∧ lo < hi ∧
      ((post = [] ∧ hi = n) ∨ ∃ b r, post = (hi, b) :: r ∧ hi < b ∧ b ≤ n)
  | .rangeOverlap k exp lo => k = i ∧ exp = stop ∧ lo < exp ∧
      ∃ b r, post = (lo, b) :: r ∧ 0 ≤ lo ∧ lo < b ∧ b ≤ n
  | _ => False

private theorem checkRangesLoop_first_fault (ranges : List Span) (expected index n : Int) (e : Problem)
    (ge : 0 ≤ expected) (le : expected ≤ n) (cap : n ≤ maxInt)
    (idxGe : 0 ≤ index) (idxLe : index ≤ expected)
    (err : checkRangesLoop ranges expected index n = .error e) :
    ∃ pre post stop, ranges = pre ++ post ∧ Chain expected pre stop ∧ stop ≤ n ∧
      Fault n (index + pre.length) stop post e := by
  induction ranges generalizing expected index with
  | nil =>
    simp only [checkRangesLoop, rangeTailShort, decide_eq_true_eq] at err
    split at err
    · rename_i short
      cases err
      exact ⟨[], [], expected, rfl, rfl, le, by simp [Fault, short]⟩
    · cases err
  | cons ab rest ih =>
    obtain ⟨lo, hi⟩ := ab
    simp only [checkRangesLoop, validRange, rangeEmpty, rangeGap, rangeOverlap,
      Bool.not_eq_eq_eq_not, Bool.not_true, decide_eq_false_iff_not, decide_eq_true_eq] at err
    split at err
    · rename_i bad
      cases err
      exact ⟨[], (lo, hi) :: rest, expected, rfl, rfl, le, rfl, rest, rfl, bad⟩
    · split at err
      · rename_i okv eq
        cases err
        have hok : 0 ≤ lo ∧ lo ≤ hi ∧ hi ≤ n := Classical.not_not.mp okv
        exact ⟨[], (lo, hi) :: rest, expected, rfl, rfl, le, by simp, rest, by simp [eq], hok.1, by omega⟩
      · split at err
        · rename_i okv ne gap
          cases err
          have hok : 0 ≤ lo ∧ lo ≤ hi ∧ hi ≤ n := Classical.not_not.mp okv
          exact ⟨[], (lo, hi) :: rest, expected, rfl, rfl, le, by simp, rfl, gap,
            Or.inr ⟨hi, rest, rfl, by omega, hok.2.2⟩⟩
        · split at err
          · rename_i okv ne _ ov
            cases err
            have hok : 0 ≤ lo ∧ lo ≤ hi ∧ hi ≤ n := Classical.not_not.mp okv
            exact ⟨[], (lo, hi) :: rest, expected, rfl, rfl, le, by simp, rfl, ov,
              hi, rest, rfl, hok.1, by omega, hok.2.2⟩
          · rename_i okv ne ng nov
            have hok : 0 ≤ lo ∧ lo ≤ hi ∧ hi ≤ n := Classical.not_not.mp okv
            have hlo : lo = expected := by omega
            have hlt : lo < hi := by omega
            have hnext : nextIndex index = index + 1 := nextIndex_exact index idxGe (by omega)
            rw [hnext] at err
            obtain ⟨pre, post, stop, hsplit, hchain, hstop, hfault⟩ :=
              ih hi (index + 1) (by omega) hok.2.2 (by omega) (by omega) err
            refine ⟨(lo, hi) :: pre, post, stop, by simp [hsplit], ⟨hlo, hlt, hchain⟩, hstop, ?_⟩
            have hlen : index + (((lo, hi) :: pre).length : Int) = (index + 1) + (pre.length : Int) := by
              simp only [List.length_cons]
              omega
            rw [hlen]
            exact hfault

theorem check_ranges_first_fault (ranges : List Span) (n : Int) (e : Problem)
    (lo : 0 ≤ n) (cap : n ≤ maxInt) (err : checkRanges ranges n = .error e) :
    ∃ pre post stop, ranges = pre ++ post ∧ Chain 0 pre stop ∧ stop ≤ n ∧
      Fault n pre.length stop post e := by
  simp only [checkRanges, badCheckLength, decide_eq_true_eq] at err
  split at err
  · omega
  · obtain ⟨pre, post, stop, hsplit, hchain, hstop, hfault⟩ :=
      checkRangesLoop_first_fault ranges 0 0 n e (by omega) lo cap (by omega) (by omega) err
    simp only [Int.zero_add] at hfault
    exact ⟨pre, post, stop, hsplit, hchain, hstop, hfault⟩

end DataProof
