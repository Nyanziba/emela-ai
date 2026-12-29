import DataProof.CheckRanges

namespace DataProof

/-- Tail-recursive model of split_cuts_loop. The three branch conditions are extracted.
    The contract of List.sort on Int is modeled using Lean's mergeSort. -/
def splitCutsLoop (cuts : List Int) (start n : Int) (acc : List Span) : List Span :=
  match cuts with
  | [] => if cutTail start n then ((start,n) :: acc).reverse else acc.reverse
  | c :: cs =>
    if cutInterior start c n then splitCutsLoop cs c n ((start,c) :: acc)
    else splitCutsLoop cs start n acc

def sortedCuts (cuts : List Int) : List Int :=
  cuts.mergeSort (fun a b => decide (a ≤ b))

def splitAtCuts (n : Int) (cuts : List Int) : Except Problem (List Span) :=
  if badCutLength n then .error (.invalidLength n)
  else .ok (splitCutsLoop (sortedCuts cuts) 0 n [])

private def parts (n start : Int) (cuts : List Int) : List Span :=
  match cuts with
  | [] => if start < n then [(start,n)] else []
  | c :: cs =>
    if start < c ∧ c < n then (start,c) :: parts n c cs
    else parts n start cs

private theorem loop_spec (n start : Int) (cuts : List Int) (acc : List Span) :
    splitCutsLoop cuts start n acc = acc.reverse ++ parts n start cuts := by
  induction cuts generalizing start acc with
  | nil => simp [splitCutsLoop, cutTail, parts]; split <;> simp
  | cons c cs ih =>
    simp only [splitCutsLoop, parts, cutInterior, decide_eq_true_eq]
    split <;> simp [ih]

private theorem parts_partition (n start : Int) (cuts : List Int) (valid : start ≤ n) :
    Partition n start (parts n start cuts) := by
  induction cuts generalizing start with
  | nil =>
    rw [parts]
    split <;> simp [Partition] <;> omega
  | cons c cs ih =>
    rw [parts]
    split
    · rename_i h
      exact ⟨rfl, h.1, Int.le_of_lt h.2, ih c (Int.le_of_lt h.2)⟩
    · exact ih start valid

-- For a proper interior endpoint, sortedness rules out losing a smaller
-- cut later in the input. Partition alone would not give this property.
private theorem parts_end (n i start : Int) (cuts : List Int)
    (sorted : cuts.Pairwise (· ≤ ·)) (inside : i < n) :
    i ∈ (parts n start cuts).map Prod.snd ↔ start < i ∧ i ∈ cuts := by
  induction cuts generalizing start with
  | nil =>
    rw [parts]
    split <;> simp <;> omega
  | cons c cs ih =>
    obtain ⟨first, rest⟩ := List.pairwise_cons.mp sorted
    rw [parts]
    have lower : i ∈ cs → c ≤ i := first i
    split
    · simp only [List.map_cons, List.mem_cons, ih c rest]
      grind
    · rw [ih start rest, List.mem_cons]
      grind

private theorem success (n : Int) (cuts : List Int) (spans : List Span)
    (ok : splitAtCuts n cuts = .ok spans) :
    0 ≤ n ∧ spans = parts n 0 (sortedCuts cuts) := by
  simp only [splitAtCuts, badCutLength, decide_eq_true_eq] at ok
  split at ok
  · contradiction
  · cases ok
    exact ⟨by omega, by simp [loop_spec]⟩

theorem cuts_negative (n : Int) (cuts : List Int) (neg : n < 0) :
    splitAtCuts n cuts = .error (.invalidLength n) := by
  simp [splitAtCuts, badCutLength, neg]

theorem cuts_total (n : Int) (cuts : List Int) (nonneg : 0 ≤ n) :
    ∃ spans, splitAtCuts n cuts = .ok spans ∧ Partition n 0 spans := by
  refine ⟨parts n 0 (sortedCuts cuts), ?_, parts_partition _ _ _ nonneg⟩
  simp [splitAtCuts, badCutLength, show ¬ n < 0 by omega, loop_spec]

theorem cuts_checked (n : Int) (cuts : List Int) (spans : List Span)
    (ok : splitAtCuts n cuts = .ok spans) : checkRanges spans n = .ok () := by
  obtain ⟨ge, rfl⟩ := success n cuts spans ok
  exact (check_ranges_accepts _ _).mpr ⟨ge, parts_partition _ _ _ ge⟩

theorem cuts_cover_once (n i : Int) (cuts : List Int) (spans : List Span)
    (ok : splitAtCuts n cuts = .ok spans) :
    hits i spans = if 0 ≤ i ∧ i < n then 1 else 0 :=
  check_ranges_cover_once _ _ _ (cuts_checked _ _ _ ok)

theorem cuts_endpoints (n i : Int) (cuts : List Int) (spans : List Span)
    (ok : splitAtCuts n cuts = .ok spans) (inside : i < n) :
    i ∈ spans.map Prod.snd ↔ 0 < i ∧ i ∈ cuts := by
  obtain ⟨_, rfl⟩ := success n cuts spans ok
  have sorted : (sortedCuts cuts).Pairwise (· ≤ ·) := by
    have sort := List.pairwise_mergeSort (le := fun a b : Int => decide (a ≤ b))
      (by simp; omega) (by simp; omega) cuts
    simpa [sortedCuts] using sort
  rw [parts_end n i _ _ sorted inside]
  simp [sortedCuts]

theorem cuts_reassemble {α : Type} (xs : Array α) (cuts : List Int) (spans : List Span)
    (ok : splitAtCuts xs.size cuts = .ok spans) :
    ∃ rows, readSpans xs spans = .ok rows ∧ rows.flatten = xs.toList :=
  check_ranges_read_spans _ _ (cuts_checked _ _ _ ok)

end DataProof
